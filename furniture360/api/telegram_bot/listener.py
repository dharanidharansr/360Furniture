"""Independent long-polling service with a durable inbox/outbox.

Run from bench/sites: ../env/bin/python -m furniture360.api.telegram_bot.listener --site SITE
No web endpoint is exposed; existing outbound notification code is untouched.
"""

import argparse
import hashlib
import json
import os
import tempfile
import time

import frappe
import requests
from frappe.utils import add_to_date, get_datetime, now_datetime

from furniture360.api import ai_order, erp_queries
from furniture360.api.commerce_config import integration_user, required, setting
from furniture360.api.telegram_bot.messages import safe_html_chunks, t, text_only


class TelegramError(Exception):
	def __init__(self, code=0, retry_after=5, description=""):
		self.code = code
		self.retry_after = min(max(int(retry_after), 1), 300)
		self.description = description
		super().__init__(f"Telegram API unavailable ({code})")


def telegram(method, data=None, files=None):
	token = required("telegram_bot_token")
	try:
		result = requests.post(
			f"https://api.telegram.org/bot{token}/{method}",
			data=data,
			files=files,
			timeout=(10, 45),
			allow_redirects=False,
		)
		payload = result.json()
	except requests.RequestException, ValueError:
		raise TelegramError() from None
	if not payload.get("ok"):
		raise TelegramError(
			payload.get("error_code", result.status_code),
			payload.get("parameters", {}).get("retry_after", 5),
			str(payload.get("description", "")),
		)
	return payload["result"]


def _strip_button_styles(reply_markup_raw):
	if not reply_markup_raw:
		return reply_markup_raw
	markup = json.loads(reply_markup_raw) if isinstance(reply_markup_raw, str) else reply_markup_raw
	for key in ("inline_keyboard", "keyboard"):
		if key in markup and isinstance(markup[key], list):
			for row in markup[key]:
				if isinstance(row, list):
					for button in row:
						if isinstance(button, dict):
							button.pop("style", None)
	return json.dumps(markup)


def telegram_send(method, data, files=None):
	"""Send/edit Telegram message with graceful fallback if button style property is unsupported."""
	try:
		return telegram(method, data, files)
	except TelegramError as error:
		if error.code == 400 and data and "style" in str(data.get("reply_markup") or ""):
			fallback_data = dict(data)
			fallback_data["reply_markup"] = _strip_button_styles(data["reply_markup"])
			return telegram(method, fallback_data, files)
		raise


def download_telegram_file(file_id, max_bytes=ai_order.MAX_PDF_BYTES):
	info = telegram("getFile", {"file_id": file_id})
	file_path = str(info.get("file_path") or "")
	if not file_path or ".." in file_path or "://" in file_path or file_path.startswith("/"):
		raise ValueError("Invalid Telegram file path.")
	token = required("telegram_bot_token")
	url = f"https://api.telegram.org/file/bot{token}/{file_path}"
	try:
		with requests.get(url, stream=True, timeout=(10, 45), allow_redirects=False) as resp:
			if resp.status_code != 200:
				raise TelegramError(resp.status_code)
			chunks_buf = []
			total = 0
			for chunk in resp.iter_content(chunk_size=65536):
				if chunk:
					total += len(chunk)
					if total > max_bytes:
						raise ValueError("Uploaded file exceeds the 10 MB size limit.")
					chunks_buf.append(chunk)
			return b"".join(chunks_buf)
	except requests.RequestException:
		raise TelegramError() from None


def check_connections():
	"""Explicit operator check; no messages sent and no customer data uploaded."""
	from google import genai
	from google.genai import types

	integration_user()
	if required("telegram_bot_token") == frappe.conf.get("BOT_ID"):
		raise RuntimeError("Use a separate customer bot token")
	telegram("getMe")
	if telegram("getWebhookInfo").get("url"):
		raise RuntimeError("Remove the customer bot webhook without dropping pending updates")
	try:
		with genai.Client(
			api_key=required("gemini_api_key"), http_options=types.HttpOptions(timeout=30000)
		) as client:
			client.models.get(model=setting("gemini_model", "gemini-3.5-flash-lite"))
	except Exception:
		raise RuntimeError("Gemini model lookup failed; check the key, model access and network") from None
	print("Telegram credentials and Gemini model lookup succeeded. No customer messages were sent.")


def record(bot_id, update):
	update_id = update["update_id"]
	name = f"{bot_id}-{update_id}"
	if frappe.db.exists("Commerce Telegram Update", name):
		return
	callback = update.get("callback_query", {})
	message = callback.get("message") or update.get("message", {})
	sender = (callback or message).get("from", {})
	chat = message.get("chat", {})
	ignored = (
		not sender.get("id")
		or sender.get("is_bot")
		or chat.get("type") != "private"
		or sender.get("id") != chat.get("id")
	)
	# Store only fields needed to process this update, not Telegram profile names/photos.
	clean_message = {k: v for k, v in message.items() if k in ("message_id", "date", "text", "caption")}
	clean_message["chat"] = {"id": chat.get("id"), "type": chat.get("type")}
	clean_message["from"] = {"id": sender.get("id")}
	if message.get("photo"):
		clean_message["has_photo"] = True
	if message.get("voice") or message.get("audio"):
		clean_message["has_voice"] = True
	if message.get("document"):
		doc = message["document"]
		clean_message["document"] = {
			k: doc.get(k) for k in ("file_id", "file_unique_id", "file_name", "mime_type", "file_size")
		}
	payload = {"update_id": update_id}
	if callback:
		payload["callback_query"] = {
			"id": callback["id"],
			"from": {"id": sender.get("id")},
			"data": callback.get("data", ""),
			"message": clean_message,
		}
	else:
		payload["message"] = clean_message
	frappe.get_doc(
		{
			"doctype": "Commerce Telegram Update",
			"bot_id": str(bot_id),
			"update_id": update_id,
			"telegram_user_id": str(sender.get("id") or ""),
			"telegram_chat_id": str(chat.get("id") or ""),
			"payload": json.dumps(payload),
			"status": "Ignored" if ignored else "Received",
		}
	).insert(set_name=name)


def next_offset(bot_id):
	# Telegram may randomise the next update ID after a week of inactivity. A stale
	# MAX(id)+1 could acknowledge a new, lower ID without ever recording it.
	rows = frappe.get_list(
		"Commerce Telegram Update",
		filters={"bot_id": str(bot_id)},
		fields=["update_id", "creation"],
		order_by="creation desc",
		limit_page_length=1,
	)
	if not rows or get_datetime(rows[0].creation) < add_to_date(now_datetime(), days=-6):
		return None
	return rows[0].update_id + 1


def _customer_lang(sender, chat_id, customer):
	if not customer:
		return "en"
	from furniture360.api.telegram_bot.order import lang_of

	rows = frappe.get_list(
		"AI Smart Order Entry",
		filters={"telegram_user_id": str(sender), "telegram_chat_id": str(chat_id), "customer": customer},
		pluck="name",
		order_by="creation desc",
		limit_page_length=1,
	)
	if not rows:
		return "en"
	return lang_of(frappe.get_doc("AI Smart Order Entry", rows[0]))


def _save_private_pdf(entry_name, file_name, pdf_bytes):
	safe_name = os.path.basename(file_name or "purchase_order.pdf")
	if not safe_name.lower().endswith(".pdf"):
		safe_name += ".pdf"
	file_doc = frappe.get_doc(
		{
			"doctype": "File",
			"file_name": safe_name[:120],
			"attached_to_doctype": "AI Smart Order Entry",
			"attached_to_name": entry_name,
			"content": pdf_bytes,
			"is_private": 1,
		}
	)
	file_doc.insert()
	return file_doc.file_url


def process(event, replace_message_id=None):
	from furniture360.api.telegram_bot import order as telegram_order

	update = json.loads(event.payload)
	recent = frappe.db.count(
		"Commerce Telegram Update",
		{
			"telegram_user_id": event.telegram_user_id,
			"creation": [">", add_to_date(now_datetime(), minutes=-1)],
		},
	)
	daily = frappe.db.count(
		"Commerce Telegram Update",
		{"bot_id": event.bot_id, "creation": [">", add_to_date(now_datetime(), days=-1)]},
	)
	if recent > int(setting("messages_per_minute", 15)) or daily > int(setting("messages_per_day", 2000)):
		event.response = json.dumps(
			telegram_order.reply("Message limit reached. Please try again later or contact sales.")
		)
		event.status = "Ready"
		event.save()
		return

	message = update.get("message", {})
	customer = erp_queries.verified_customer(event.telegram_user_id)
	lang = _customer_lang(event.telegram_user_id, event.telegram_chat_id, customer)

	if message.get("has_voice") or message.get("voice") or message.get("audio"):
		event.response = json.dumps(telegram_order.reply(text_only(lang)), ensure_ascii=False)
		event.status = "Ready"
		event.save()
		return

	pdf_payload = None
	doc_meta = message.get("document")
	if doc_meta:
		if not customer:
			event.response = json.dumps(telegram_order.reply(t("auth_required", lang)), ensure_ascii=False)
			event.status = "Ready"
			event.save()
			return
		file_name = str(doc_meta.get("file_name") or "")
		mime_type = str(doc_meta.get("mime_type") or "")
		file_size = int(doc_meta.get("file_size") or 0)
		is_pdf = mime_type == "application/pdf" or file_name.casefold().endswith(".pdf")
		if not is_pdf:
			event.response = json.dumps(telegram_order.reply(t("pdf_only", lang)), ensure_ascii=False)
			event.status = "Ready"
			event.save()
			return
		if file_size > ai_order.MAX_PDF_BYTES:
			event.response = json.dumps(
				telegram_order.reply("PDF file is too large (maximum 10 MB)."), ensure_ascii=False
			)
			event.status = "Ready"
			event.save()
			return
		pdf_bytes = download_telegram_file(doc_meta["file_id"])
		ai_order.validate_pdf(pdf_bytes)
		entry = telegram_order.current_entry(event.telegram_user_id, event.telegram_chat_id, customer)
		entry = telegram_order._ensure_open_entry(
			entry, event.telegram_user_id, event.telegram_chat_id, customer
		)
		file_url = _save_private_pdf(entry.name, file_name, pdf_bytes)
		pdf_payload = {"bytes": pdf_bytes, "file_url": file_url}

	result = telegram_order.handle(event, pdf_payload=pdf_payload)
	if replace_message_id:
		result["replace_message_id"] = replace_message_id
		result["edit"] = True
	event.response = json.dumps(result, ensure_ascii=False)
	event.status = "Ready"
	event.save()


def chunks(text, size=3500):
	return safe_html_chunks(text, size=size)


def _resolve_local_image(image_path):
	"""Return safe local filesystem path for an authorised ERPNext Item.image, or None."""
	if not image_path or not isinstance(image_path, str):
		return None
	if not image_path.startswith(("/files/", "/private/files/")):
		return None
	rel = image_path.lstrip("/")
	site_root = os.path.realpath(frappe.get_site_path())
	sub_root = os.path.realpath(os.path.join(site_root, "public" if image_path.startswith("/files/") else ""))
	candidate = os.path.realpath(os.path.join(sub_root, rel))
	if not candidate.startswith(site_root + os.sep):
		return None
	return candidate if os.path.isfile(candidate) else None


def deliver(event, callback_answered=False):
	result = json.loads(event.response or "{}")
	event.sent_parts = int(event.sent_parts or 0)
	customer = erp_queries.verified_customer(event.telegram_user_id)
	if event.entry:
		entry = frappe.get_doc("AI Smart Order Entry", event.entry)
		if entry.customer != customer:
			result = {"text": "Your registration changed. Please send /start to begin a new conversation."}

	payload = json.loads(event.payload or "{}")
	callback = payload.get("callback_query")

	# 1. Invoice PDF delivery
	doc_pdf = result.get("document_pdf")
	if doc_pdf and event.sent_parts == 0:
		inv_name = doc_pdf["name"]
		pdf_bytes = erp_queries.invoice_pdf(customer, inv_name)
		data = {
			"chat_id": event.telegram_chat_id,
			"caption": doc_pdf.get("caption") or f"Furniture360 Invoice {inv_name}",
			"parse_mode": "HTML",
			"protect_content": True,
		}
		if result.get("keyboard"):
			data["reply_markup"] = json.dumps({"inline_keyboard": result["keyboard"]})
		telegram_send(
			"sendDocument",
			data,
			files={"document": (f"{inv_name}.pdf", pdf_bytes, "application/pdf")},
		)
		event.sent_parts = 1
		event.save()
		frappe.db.commit()
	else:
		parts = list(chunks(result.get("text", "Please try again.")))
		photo_local = _resolve_local_image(result.get("photo"))
		target_msg_id = result.get("replace_message_id") or (
			(callback or {}).get("message", {}).get("message_id")
		)
		callback_has_photo = bool((callback or {}).get("message", {}).get("has_photo"))

		# Optional persistent bottom reply keyboard on /start, /menu, /help, or language switch
		if result.get("reply_keyboard") and result.get("keyboard") and event.sent_parts == 0 and not result.get("edit"):
			telegram_send(
				"sendMessage",
				{
					"chat_id": event.telegram_chat_id,
					"text": "<b>Furniture360</b>",
					"parse_mode": "HTML",
					"reply_markup": json.dumps(result["reply_keyboard"]),
				},
			)

		edited = False
		if (
			result.get("edit")
			and target_msg_id
			and len(parts) == 1
			and event.sent_parts == 0
			and not (photo_local and not callback_has_photo)
		):
			edit_data = {
				"chat_id": event.telegram_chat_id,
				"message_id": target_msg_id,
				"parse_mode": "HTML",
			}
			if result.get("keyboard"):
				edit_data["reply_markup"] = json.dumps({"inline_keyboard": result["keyboard"]})
			try:
				if callback_has_photo and len(parts[0]) <= 1024:
					edit_data["caption"] = parts[0]
					sent = telegram_send("editMessageCaption", edit_data)
				elif not callback_has_photo:
					edit_data["text"] = parts[0]
					sent = telegram_send("editMessageText", edit_data)
				else:
					sent = None
				if sent is not None:
					edited = True
					_record_summary_sent_at(event, result, sent)
					event.sent_parts = 1
					event.save()
					frappe.db.commit()
			except TelegramError as err:
				desc = err.description.lower()
				if err.code == 400 and "message is not modified" in desc:
					edited = True
					event.sent_parts = 1
					event.save()
					frappe.db.commit()
				elif err.code == 400:
					edited = False  # Message cannot be edited (e.g. too old); fall back to sendMessage.
				else:
					raise

		if not edited:
			if photo_local and len(parts) == 1 and len(parts[0]) <= 1024 and event.sent_parts == 0:
				data = {
					"chat_id": event.telegram_chat_id,
					"caption": parts[0],
					"parse_mode": "HTML",
					"protect_content": True,
				}
				if result.get("keyboard"):
					data["reply_markup"] = json.dumps({"inline_keyboard": result["keyboard"]})
				with open(photo_local, "rb") as fh:
					telegram_send("sendPhoto", data, files={"photo": (os.path.basename(photo_local), fh)})
				event.sent_parts = 1
				event.save()
				frappe.db.commit()
			else:
				for index, text in enumerate(parts):
					if index < event.sent_parts:
						continue
					data = {
						"chat_id": event.telegram_chat_id,
						"text": text,
						"parse_mode": "HTML",
						"protect_content": True,
					}
					if index == len(parts) - 1:
						if result.get("keyboard"):
							data["reply_markup"] = json.dumps({"inline_keyboard": result["keyboard"]})
						elif result.get("reply_keyboard"):
							data["reply_markup"] = json.dumps(result["reply_keyboard"])
					sent = telegram_send("sendMessage", data)
					if index == len(parts) - 1:
						_record_summary_sent_at(event, result, sent)
					event.sent_parts = index + 1
					event.save()
					frappe.db.commit()

		if result.get("reply_keyboard") and result.get("edit"):
			telegram_send(
				"sendMessage",
				{
					"chat_id": event.telegram_chat_id,
					"text": "<b>Furniture360</b>",
					"parse_mode": "HTML",
					"reply_markup": json.dumps(result["reply_keyboard"]),
				},
			)

	if callback and not callback_answered:
		try:
			telegram("answerCallbackQuery", {"callback_query_id": callback["id"]})
		except TelegramError:
			pass  # Expired UI acknowledgements do not affect the durable business response.
	event.status = "Sent"
	event.next_attempt = None
	event.save()
	frappe.db.commit()


def _record_summary_sent_at(event, result, sent):
	if result.get("keyboard") and event.entry and isinstance(sent, dict) and "date" in sent:
		from furniture360.api.telegram_bot.order import save_state, state_of

		entry = frappe.get_doc("AI Smart Order Entry", event.entry)
		token = result["keyboard"][0][0].get("callback_data", "").split(":")[-1]
		if entry.confirmation_reference == token:
			state = state_of(entry)
			state["summary_sent_at"] = sent["date"]
			save_state(entry, state)
			entry.save()


def drain(bot_id):
	pending = frappe.get_list(
		"Commerce Telegram Update",
		filters={"bot_id": str(bot_id), "status": ["in", ["Received", "Ready"]]},
		fields=["name", "telegram_user_id", "next_attempt"],
		order_by="update_id asc",
		limit_page_length=100,
	)
	blocked = set()
	for row in pending:
		if row.telegram_user_id in blocked:
			continue
		if row.next_attempt and get_datetime(row.next_attempt) > now_datetime():
			blocked.add(row.telegram_user_id)
			continue
		event = frappe.get_doc("Commerce Telegram Update", row.name)
		callback_answered = False
		try:
			# A listener has no HTTP request boundary to clear Frappe's per-request caches.
			frappe.local.request_cache.clear()
			frappe.db.value_cache.clear()
			frappe.set_user(frappe.session.user)
			payload = json.loads(event.payload or "{}")
			callback = payload.get("callback_query")
			if callback:
				try:
					telegram("answerCallbackQuery", {"callback_query_id": callback["id"]})
					callback_answered = True
				except TelegramError:
					callback_answered = True

			if event.status == "Received":
				# Persist attempt start so even a killed process or a malformed file
				# that exhausts its resource limit cannot loop forever after restart.
				event.attempts = int(event.attempts or 0) + 1
				event.save()
				frappe.db.commit()
				if event.attempts > 3:
					event.response = json.dumps(
						{
							"text": "This request could not be processed after retries. Please resend a simpler request or contact sales."
						}
					)
					event.status = "Ready"
					event.save()
				else:
					replace_msg_id = None
					msg_obj = payload.get("message", {})
					if msg_obj.get("document") and erp_queries.verified_customer(event.telegram_user_id):
						customer = erp_queries.verified_customer(event.telegram_user_id)
						lang = _customer_lang(event.telegram_user_id, event.telegram_chat_id, customer)
						try:
							sent_wait = telegram(
								"sendMessage",
								{
									"chat_id": event.telegram_chat_id,
									"text": t("po_processing", lang),
									"parse_mode": "HTML",
								},
							)
							replace_msg_id = sent_wait.get("message_id")
						except TelegramError:
							replace_msg_id = None
					process(event, replace_message_id=replace_msg_id)
				# Commit SO + conversation + outbox atomically before any Telegram reply.
				frappe.db.commit()
			deliver(event, callback_answered=callback_answered)
		except Exception as error:
			frappe.db.rollback()
			event.reload()
			if event.status != "Received":
				event.attempts = int(event.attempts or 0) + 1
			event.error_code = type(error).__name__[:100]
			delay = (
				error.retry_after
				if isinstance(error, TelegramError)
				else min(300, 2 ** min(event.attempts, 8))
			)
			event.next_attempt = add_to_date(now_datetime(), seconds=delay)
			if isinstance(error, TelegramError) and error.code == 403:
				event.status = "Ignored"  # Customer blocked the bot; cannot deliver.
			elif event.status == "Received" and (
				event.attempts >= 3 or isinstance(error, (ValueError, frappe.ValidationError))
			):
				text = (
					str(error)
					if isinstance(error, ValueError)
					else "We are currently unable to process your request. Please check your details and try again or contact sales."
				)
				event.response = json.dumps({"text": text})
				event.status = "Ready"
			event.save()
			frappe.db.commit()
			blocked.add(row.telegram_user_id)
			# Only record type and opaque event ID; no request body, URL, token or exception text.
			print(f"Commerce retry {event.name}: {event.error_code}", flush=True)


def purge_private_content():
	"""Keep small idempotency tombstones; purge message bodies and private files after retention."""
	cutoff = add_to_date(now_datetime(), days=-max(1, int(setting("retention_days", 30))))
	for row in frappe.get_all(
		"Commerce Telegram Update",
		filters={"modified": ["<", cutoff], "status": ["in", ["Sent", "Ignored"]], "payload": ["is", "set"]},
		pluck="name",
		limit_page_length=500,
	):
		frappe.db.set_value(
			"Commerce Telegram Update", row, {"payload": None, "response": None}, update_modified=False
		)
	for name in frappe.get_all(
		"AI Smart Order Entry",
		filters={"modified": ["<", cutoff]},
		or_filters={
			"original_message": ["is", "set"],
			"attachment": ["is", "set"],
			"conversation_state": ["is", "set"],
			"extracted_information": ["is", "set"],
		},
		pluck="name",
		limit_page_length=500,
	):
		# Pending conversations expire as well; Sales Orders remain in ERPNext.
		entry = frappe.get_doc("AI Smart Order Entry", name)
		for file in frappe.get_all(
			"File",
			filters={"attached_to_doctype": entry.doctype, "attached_to_name": name, "is_private": 1},
			pluck="name",
		):
			# Narrow maintenance privilege: only attachments owned by this integration.
			frappe.delete_doc("File", file, ignore_permissions=True)
		frappe.db.set_value(
			entry.doctype,
			name,
			{
				"original_message": None,
				"attachment": None,
				"extracted_information": None,
				"conversation_state": None,
				"summary_snapshot": None,
				"confirmation_reference": None,
				"confirmation_expires": None,
				"processing_status": "Ordered" if entry.sales_order else "Cancelled",
			},
			update_modified=False,
		)
	frappe.db.commit()


def run(site):
	import fcntl

	frappe.init(site=site)
	frappe.connect()
	try:
		integration_user()
		token = required("telegram_bot_token")
		if token == frappe.conf.get("BOT_ID"):
			raise RuntimeError("Customer bot must use a separate token from outbound notifications")
		# OS lock survives DB reconnect boundaries. DB lock also prevents another host polling this bot.
		digest = hashlib.sha256(token.encode()).hexdigest()
		with open(os.path.join(tempfile.gettempdir(), "f360-commerce-" + digest + ".lock"), "w") as lock:
			os.chmod(lock.name, 0o600)
			fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
			bot_id = str(telegram("getMe")["id"])
			lock_name = "f360-commerce-" + bot_id
			if not frappe.db.sql("SELECT GET_LOCK(%s, 0)", (lock_name,))[0][0]:
				raise RuntimeError("Another listener is active for this bot")
			if telegram("getWebhookInfo").get("url"):
				raise RuntimeError("Remove this customer bot's webhook before starting long polling")
			last_purge = 0
			while True:
				try:
					frappe.local.request_cache.clear()
					frappe.db.value_cache.clear()
					integration_user()
					# Losing the DB connection/lock terminates the process; supervisor restarts it.
					if not frappe.db.sql("SELECT IS_USED_LOCK(%s) = CONNECTION_ID()", (lock_name,))[0][0]:
						raise RuntimeError("Listener database lock lost")
					drain(bot_id)
					offset = next_offset(bot_id)
					updates = telegram(
						"getUpdates",
						{
							"offset": offset,
							"timeout": 25,
							"limit": 50,
							"allowed_updates": json.dumps(["message", "callback_query"]),
						},
					)
					for update in updates:
						record(bot_id, update)
					frappe.db.commit()  # Only next getUpdates acknowledges this durable batch.
					if time.monotonic() - last_purge > 3600:
						purge_private_content()
						last_purge = time.monotonic()
				except TelegramError as error:
					frappe.db.rollback()
					if error.code in (401, 409):
						raise RuntimeError(
							"Invalid bot token or another polling listener/webhook is active"
						) from None
					time.sleep(error.retry_after)
	finally:
		frappe.destroy()


if __name__ == "__main__":
	parser = argparse.ArgumentParser(description="Furniture360 customer Telegram bot")
	parser.add_argument("--site", required=True)
	args = parser.parse_args()
	run(args.site)
