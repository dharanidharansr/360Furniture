"""Reusable, HTML-escaped, multilingual customer-facing Telegram messages for Furniture360."""

import re
from datetime import date, datetime
from html import escape

SUPPORTED_LANGUAGES = ("en", "ta", "tanglish")

TRANSLATIONS = {
	"en": {
		"brand": "Furniture360",
		"tagline": "Premium Solid Wood Furniture | Retail & Wholesale",
		"welcome_title": "Welcome to Furniture360",
		"welcome_body": (
			"Discover our collection of premium solid wood furniture. "
			"Browse products, place orders and manage your purchases directly through Telegram."
		),
		"welcome_ask": "How may we assist you today?",
		"dear": "Dear {name},",
		"unverified_notice": (
			"Your account is not verified yet. Please contact Furniture360 staff and share your Telegram User ID above."
		),
		"unverified_browsing": "You may browse our catalogue and standard retail prices in the meantime.",
		"auth_required": "Please verify your Furniture360 account to access this service.",
		"private_chat_only": "Please open a private chat with the Furniture360 bot.",
		"voice_unsupported": "Voice and audio messages are not supported. Please type your request or upload a PDF Purchase Order.",
		"pdf_only": "Only PDF Purchase Orders are accepted. Please upload a valid PDF file or type your request.",
		"product_unavailable": "This product is currently unavailable. You may continue browsing our collection or contact our sales team.",
		"missing_info": "Please select your preferred product and enter the required quantity to continue.",
		"expired_button": "This selection is no longer active. Please open your cart to continue with your latest order.",
		"temp_issue": "We are currently unable to process your request. Please try again shortly.",
		"categories_title": "Furniture360 | Product Categories",
		"categories_prompt": "Select a category to explore our solid wood collection:",
		"no_categories": "No product categories are currently available.",
		"products_title": "Furniture360 | {category}",
		"page_of": "Page {page} of {total_pages}",
		"no_products": "No matching products were found.",
		"alternatives_note": "No exact match was found. Here are similar items from our collection:",
		"search_title": "Furniture360 | Search Products",
		"search_prompt": (
			"Type a product name, item code, wood type or requirement.\n\n"
			"Examples:\n"
			"• Show dining chairs below ₹5,000\n"
			"• Teak wood king size cot\n"
			"• Office furniture for a small office"
		),
		"search_results_title": "Furniture360 | Search Results",
		"product_details_title": "Furniture360 | Product Details",
		"product_code": "Product Code",
		"description": "Description",
		"price": "Price",
		"price_unavailable": "Price unavailable; please contact sales",
		"availability": "Availability",
		"in_stock": "In Stock",
		"out_of_stock": "Out of Stock",
		"stock_unknown": "Availability to be Confirmed",
		"selected_qty": "Selected Quantity",
		"estimated_amount": "Estimated Amount",
		"enter_qty_prompt": "Enter the quantity for <b>{name}</b> (<code>{code}</code>, UOM: {uom}, 1 to 10,000):",
		"invalid_qty": "Please enter a valid positive quantity between 1 and 10,000.",
		"added_to_cart": "Added <b>{qty} {uom}</b> of <b>{name}</b> to your cart.",
		"cart_title": "Furniture360 | My Cart",
		"cart_empty": "Your cart is currently empty. Browse categories or search products to add items.",
		"subtotal": "Subtotal",
		"clear_cart_confirm": "Are you sure you want to remove all items from your cart?",
		"cart_cleared": "Your cart has been cleared.",
		"filters_title": "Furniture360 | Filter & Sort",
		"checkout_addr_title": "Furniture360 | Delivery Address",
		"checkout_addr_prompt": "Select a delivery address for your order:",
		"checkout_new_addr_prompt": (
			"Enter the delivery address details in one message:\n"
			"Address Line, City, State, 6-digit Pincode, Contact Phone\n\n"
			"Note: A new address will be forwarded to our sales team for verification."
		),
		"invalid_address": "Please enter complete address details including street, city, and a valid 6-digit pincode.",
		"checkout_date_title": "Furniture360 | Requested Delivery Date",
		"checkout_date_prompt": (
			"Choose a requested delivery date or enter one in <code>YYYY-MM-DD</code> format.\n\n"
			"Requested delivery dates are subject to sales team confirmation."
		),
		"past_date": "Please select today or a future delivery date.",
		"invalid_date": "Please enter a valid date in YYYY-MM-DD format (today or later).",
		"checkout_opts_title": "Furniture360 | Order Options",
		"checkout_opts_prompt": "Add an optional PO reference or delivery instructions, or proceed to review your order.",
		"enter_po_prompt": "Enter your Customer Purchase Order (PO) reference:",
		"enter_instr_prompt": "Enter any delivery instructions for our sales team:",
		"summary_heading": "FURNITURE360\n<b>Order Summary</b>",
		"order_items_heading": "Order Items",
		"payment_summary_heading": "Payment Summary",
		"stock_shortage_warn": "Stock shortage ({available} {uom} available); sales team review required.",
		"stock_unknown_warn": "Availability to be confirmed by our sales team.",
		"no_tax_note": "Applicable taxes will be confirmed by our sales team.",
		"summary_footer": (
			"Confirm within 30 minutes to submit your order request. "
			"This creates a draft Sales Order subject to sales team approval."
		),
		"price_changed_note": "Pricing, stock or order details have updated. Please review and confirm the revised summary.",
		"order_ack_title": "Order Request Received",
		"order_ack_body": "Thank you for placing your order with Furniture360.",
		"order_ref": "Order Reference",
		"order_val": "Order Value",
		"req_delivery": "Requested Delivery",
		"status_label": "Status",
		"awaiting_approval": "Awaiting Sales Team Approval",
		"order_ack_footer": "Our sales team will review your order and confirm the delivery arrangements.",
		"pending_cancelled": "Your current interaction has been cancelled. Existing confirmed orders are unaffected.",
		"orders_title": "Furniture360 | My Orders",
		"no_orders": "No matching orders were found for your account.",
		"order_detail_title": "Furniture360 | Order Details",
		"tracking_title": "Furniture360 | Order Tracking",
		"tracking_note": "Delivery milestones reflect verified ERPNext records. A Delivery Note indicates ERP dispatch documentation; physical delivery confirmation is recorded separately.",
		"invoices_title": "Furniture360 | My Invoices",
		"no_invoices": "No submitted invoices were found for your account.",
		"invoice_detail_title": "Furniture360 | Invoice Details",
		"outstanding_title": "Furniture360 | Outstanding Payments",
		"no_outstanding": "There is no outstanding receivable balance on your account.",
		"po_upload_title": "Furniture360 | Upload Purchase Order",
		"po_upload_prompt": (
			"Please attach your Purchase Order in PDF format using Telegram's attachment option. "
			"We will extract the order details and prepare them for your review."
		),
		"po_processing": "Your Purchase Order is being reviewed. Please wait while we extract the order details.",
		"po_review_title": "Furniture360 | Purchase Order Review",
		"support_title": "Furniture360 | Customer Support",
		"support_prompt": "Select the type of enquiry below:",
		"support_ref_prompt": "Select a related order or invoice if applicable, or skip:",
		"support_details_prompt": "Please type the details of your <b>{category}</b>:",
		"support_created": "Your support request <b>{issue}</b> has been registered for our team's review.",
		"account_title": "Furniture360 | My Account",
		"settings_title": "Furniture360 | Language Settings",
		"settings_prompt": "Choose your preferred language:",
		"language_saved": "Language preference updated to <b>{lang_name}</b>.",
		"help_title": "Furniture360 | Help",
		"help_body": (
			"Use the menu buttons to browse solid wood furniture, search products, manage your cart, "
			"track orders, download invoices or upload a PDF Purchase Order.\n\n"
			"You can also type naturally in English, Tamil or Tanglish at any time.\n"
			"Commands: /start, /menu, /help, /cancel"
		),
		"place_order_title": "Furniture360 | Place an Order",
		"place_order_body": (
			"Choose how you would like to build your order:\n"
			"• Browse categories or search products\n"
			"• Upload a PDF Purchase Order\n"
			"• Or simply type what you need (e.g., \"Add 6 teak dining chairs\")"
		),
		"btn_browse": "Browse Products",
		"btn_search": "Search Products",
		"btn_place_order": "Place an Order",
		"btn_cart": "My Cart",
		"btn_orders": "My Orders",
		"btn_track": "Track Order",
		"btn_invoices": "My Invoices",
		"btn_outstanding": "Outstanding Payments",
		"btn_upload_po": "Upload Purchase Order",
		"btn_support": "Customer Support",
		"btn_account": "My Account",
		"btn_settings": "Settings",
		"btn_back": "Back",
		"btn_main_menu": "Main Menu",
		"btn_cancel": "Cancel",
		"btn_continue": "Continue Shopping",
		"btn_prev": "Previous Page",
		"btn_next": "Next Page",
		"btn_refresh": "Refresh",
		"btn_confirm": "Confirm",
		"btn_help": "Help",
		"btn_filters": "Filters & Sort",
		"btn_clear_filters": "Clear Filters",
		"btn_enter_qty": "Enter Quantity",
		"btn_add_cart": "Add to Cart",
		"btn_view_cart": "View Cart",
		"btn_checkout": "Proceed to Checkout",
		"btn_clear_cart": "Clear Cart",
		"btn_confirm_clear": "Yes, Clear Cart",
		"btn_keep_cart": "Keep Cart",
		"btn_confirm_order": "Confirm Order",
		"btn_modify_order": "Modify Order",
		"btn_cancel_order": "Cancel Order",
		"btn_back_cart": "Back to Cart",
		"btn_view_order": "View Order",
		"btn_track_order": "Track Order",
		"btn_view_items": "View Order Items",
		"btn_track_delivery": "Track Delivery",
		"btn_repeat_order": "Repeat Order",
		"btn_req_cancel": "Request Cancellation",
		"btn_download_pdf": "Download Invoice PDF",
		"btn_view_outstanding": "View Outstanding Payments",
		"btn_new_search": "New Search",
		"btn_new_address": "Request New Address",
		"btn_custom_date": "Enter Custom Date",
		"btn_add_po_ref": "Add PO Reference",
		"btn_add_instr": "Add Instructions",
		"btn_review_order": "Review Order",
		"btn_add_to_cart_po": "Add to Cart",
		"btn_mod_date": "Modify Delivery Date",
		"btn_skip": "Skip / General",
	},
	"ta": {
		"brand": "Furniture360",
		"tagline": "உயர்தர மர தளவாடங்கள் | சில்லறை & மொத்த விற்பனை",
		"welcome_title": "Furniture360-க்கு வரவேற்கிறோம்",
		"welcome_body": (
			"எங்கள் உயர்தர திட மர தளவாடங்களின் தொகுப்பைக் காணுங்கள். "
			"தயாரிப்புகளைப் பார்க்க, ஆர்டர் செய்ய மற்றும் உங்கள் கொள்முதல்களை நேரடியாக Telegram மூலம் நிர்வகிக்கலாம்."
		),
		"welcome_ask": "இன்று நாங்கள் உங்களுக்கு எவ்வாறு உதவலாம்?",
		"dear": "அன்புள்ள {name},",
		"unverified_notice": (
			"உங்கள் கணக்கு இன்னும் சரிபார்க்கப்படவில்லை. மேலே உள்ள உங்கள் Telegram பயனர் ஐடியை Furniture360 பணியாளர்களிடம் பகிரவும்."
		),
		"unverified_browsing": "அதுவரை நீங்கள் எங்கள் தயாரிப்புகளையும் சில்லறை விலைகளையும் பார்வையிடலாம்.",
		"auth_required": "இந்த சேவையைப் பயன்படுத்த உங்கள் Furniture360 கணக்கைச் சரிபார்க்கவும்.",
		"private_chat_only": "Furniture360 போட்டுடன் தனிப்பட்ட உரையாடலைத் (Private Chat) திறக்கவும்.",
		"voice_unsupported": "குரல் பதிவுகள் ஏற்கப்படாது. தயவுசெய்து உங்கள் கோரிக்கையைத் தட்டச்சு செய்யவும் அல்லது PDF Purchase Order பதிவேற்றவும்.",
		"pdf_only": "PDF Purchase Order கோப்புகள் மட்டுமே ஏற்கப்படும். சரியான PDF கோப்பைப் பதிவேற்றவும் அல்லது செய்தியாக அனுப்பவும்.",
		"product_unavailable": "இந்தத் தயாரிப்பு தற்போது கிடைக்கவில்லை. தொடர்ந்து பிற தயாரிப்புகளைப் பார்க்கவும் அல்லது எங்கள் விற்பனைக் குழுவைத் தொடர்பு கொள்ளவும்.",
		"missing_info": "தொடர, உங்கள் தயாரிப்பைத் தேர்ந்தெடுத்து தேவையான எண்ணிக்கையை உள்ளிடவும்.",
		"expired_button": "இந்தத் தேர்வு இப்போது செயலில் இல்லை. சமீபத்திய ஆர்டரைத் தொடர உங்கள் Cart-ஐத் திறக்கவும்.",
		"temp_issue": "தற்போது உங்கள் கோரிக்கையைச் செயல்படுத்த முடியவில்லை. சிறிது நேரத்தில் மீண்டும் முயற்சிக்கவும்.",
		"categories_title": "Furniture360 | தயாரிப்பு வகைகள்",
		"categories_prompt": "மர தளவாடங்களைப் பார்க்க ஒரு வகையைத் தேர்ந்தெடுக்கவும்:",
		"no_categories": "தற்போது தயாரிப்பு வகைகள் எதுவும் இல்லை.",
		"products_title": "Furniture360 | {category}",
		"page_of": "பக்கம் {page} / {total_pages}",
		"no_products": "பொருந்தும் தயாரிப்புகள் எதுவும் கிடைக்கவில்லை.",
		"alternatives_note": "நேரடி பொருத்தம் கிடைக்கவில்லை. இதற்கு இணையான தயாரிப்புகள்:",
		"search_title": "Furniture360 | தயாரிப்பு தேடல்",
		"search_prompt": (
			"தயாரிப்பு பெயர், Item Code, மர வகை அல்லது தேவையைத் தட்டச்சு செய்யவும்.\n\n"
			"உதாரணங்கள்:\n"
			"• ₹5,000-க்கு கீழ் உள்ள டைனிங் நாற்காலிகள்\n"
			"• தேக்கு மர கிங் சைஸ் கட்டில்\n"
			"• சிறிய அலுவலகத்திற்கான தளவாடங்கள்"
		),
		"search_results_title": "Furniture360 | தேடல் முடிவுகள்",
		"product_details_title": "Furniture360 | தயாரிப்பு விவரங்கள்",
		"product_code": "தயாரிப்பு குறியீடு",
		"description": "விவரம்",
		"price": "விலை",
		"price_unavailable": "விலை விவரத்திற்கு விற்பனைக் குழுவைத் தொடர்பு கொள்ளவும்",
		"availability": "இருப்பு நிலை",
		"in_stock": "கையிருப்பில் உள்ளது",
		"out_of_stock": "கையிருப்பு இல்லை",
		"stock_unknown": "இருப்பு உறுதிப்படுத்தப்பட வேண்டும்",
		"selected_qty": "தேர்ந்தெடுத்த எண்ணிக்கை",
		"estimated_amount": "மதிப்பீட்டுத் தொகை",
		"enter_qty_prompt": "<b>{name}</b> (<code>{code}</code>, அலகு: {uom}) தயாரிப்பிற்கான எண்ணிக்கையை (1 - 10,000) உள்ளிடவும்:",
		"invalid_qty": "1 முதல் 10,000 வரை உள்ள சரியான எண்ணிக்கையை உள்ளிடவும்.",
		"added_to_cart": "<b>{name}</b> ({qty} {uom}) உங்கள் Cart-ல் சேர்க்கப்பட்டது.",
		"cart_title": "Furniture360 | என் Cart",
		"cart_empty": "உங்கள் Cart தற்போது காலியாக உள்ளது. பொருட்களைச் சேர்க்க தயாரிப்புகளைப் பார்க்கவும்.",
		"subtotal": "மொத்த தொகை",
		"clear_cart_confirm": "உங்கள் Cart-ல் உள்ள அனைத்து பொருட்களையும் நீக்க விரும்புகிறீர்களா?",
		"cart_cleared": "உங்கள் Cart காலி செய்யப்பட்டது.",
		"filters_title": "Furniture360 | வடிகட்டி & வரிசை",
		"checkout_addr_title": "Furniture360 | டெலிவரி முகவரி",
		"checkout_addr_prompt": "உங்கள் ஆர்டருக்கான டெலிவரி முகவரியைத் தேர்ந்தெடுக்கவும்:",
		"checkout_new_addr_prompt": (
			"புதிய டெலிவரி முகவரியை ஒரு செய்தியாக உள்ளிடவும்:\n"
			"முகவரி, நகரம், மாநிலம், 6 இலக்க அஞ்சல் குறியீடு, தொலைபேசி எண்\n\n"
			"குறிப்பு: புதிய முகவரி விற்பனைக் குழுவின் சரிபார்ப்புக்கு அனுப்பப்படும்."
		),
		"invalid_address": "தெரு முகவரி, நகரம் மற்றும் சரியான 6 இலக்க அஞ்சல் குறியீட்டுடன் முழு விவரத்தை உள்ளிடவும்.",
		"checkout_date_title": "Furniture360 | டெலிவரி தேதி",
		"checkout_date_prompt": (
			"தேவையான டெலிவரி தேதியைத் தேர்ந்தெடுக்கவும் அல்லது <code>YYYY-MM-DD</code> வடிவத்தில் உள்ளிடவும்.\n\n"
			"டெலிவரி தேதி விற்பனைக் குழுவின் உறுதிப்படுத்தலுக்கு உட்பட்டது."
		),
		"past_date": "இன்றைய தேதி அல்லது எதிர்கால தேதியைத் தேர்ந்தெடுக்கவும்.",
		"invalid_date": "YYYY-MM-DD வடிவத்தில் சரியான தேதியை உள்ளிடவும்.",
		"checkout_opts_title": "Furniture360 | ஆர்டர் விவரங்கள்",
		"checkout_opts_prompt": "PO எண் அல்லது டெலிவரி குறிப்புகளைச் சேர்க்கவும், அல்லது ஆர்டர் சுருக்கத்தைச் சரிபார்க்கவும்.",
		"enter_po_prompt": "உங்கள் Customer PO எண்ணை உள்ளிடவும்:",
		"enter_instr_prompt": "விற்பனைக் குழுவிற்கான டெலிவரி குறிப்புகளை உள்ளிடவும்:",
		"summary_heading": "FURNITURE360\n<b>ஆர்டர் சுருக்கம்</b>",
		"order_items_heading": "ஆர்டர் பொருட்கள்",
		"payment_summary_heading": "கட்டணச் சுருக்கம்",
		"stock_shortage_warn": "கையிருப்பு குறைவு ({available} {uom} உள்ளது); விற்பனைக் குழு ஆய்வு தேவை.",
		"stock_unknown_warn": "கையிருப்பு விவரம் விற்பனைக் குழுவால் உறுதிப்படுத்தப்படும்.",
		"no_tax_note": "பொருந்தும் வரிகள் விற்பனைக் குழுவால் உறுதிப்படுத்தப்படும்.",
		"summary_footer": "உங்கள் ஆர்டர் கோரிக்கையைச் சமர்ப்பிக்க 30 நிமிடங்களுக்குள் உறுதிப்படுத்தவும்.",
		"price_changed_note": "விலை அல்லது கையிருப்பு விவரம் மாறியுள்ளது. புதிய சுருக்கத்தைச் சரிபார்த்து உறுதிப்படுத்தவும்.",
		"order_ack_title": "ஆர்டர் கோரிக்கை பெறப்பட்டது",
		"order_ack_body": "Furniture360-ல் ஆர்டர் செய்தமைக்கு நன்றி.",
		"order_ref": "ஆர்டர் எண்",
		"order_val": "ஆர்டர் மதிப்பு",
		"req_delivery": "கோரிய டெலிவரி தேதி",
		"status_label": "நிலை",
		"awaiting_approval": "விற்பனைக் குழு ஒப்புதலுக்காகக் காத்திருக்கிறது",
		"order_ack_footer": "எங்கள் விற்பனைக் குழு உங்கள் ஆர்டரை மதிப்பாய்வு செய்து டெலிவரி விவரங்களை உறுதிப்படுத்தும்.",
		"pending_cancelled": "தற்போதைய செயல்பாடு ரத்து செய்யப்பட்டது. ஏற்கனவே உள்ள ஆர்டர்கள் பாதிக்கப்படாது.",
		"orders_title": "Furniture360 | என் ஆர்டர்கள்",
		"no_orders": "உங்கள் கணக்கில் பொருந்தும் ஆர்டர்கள் எதுவும் இல்லை.",
		"order_detail_title": "Furniture360 | ஆர்டர் விவரம்",
		"tracking_title": "Furniture360 | ஆர்டர் நிலை",
		"tracking_note": "இந்த நிலைகள் ERPNext பதிவுகளின் அடிப்படையில் காட்டப்படுகின்றன.",
		"invoices_title": "Furniture360 | என் பில்கள் (Invoices)",
		"no_invoices": "சமர்ப்பிக்கப்பட்ட பில்கள் எதுவும் இல்லை.",
		"invoice_detail_title": "Furniture360 | பில் விவரம்",
		"outstanding_title": "Furniture360 | நிலுவைத் தொகை",
		"no_outstanding": "உங்கள் கணக்கில் நிலுவைத் தொகை எதுவும் இல்லை.",
		"po_upload_title": "Furniture360 | Purchase Order பதிவேற்றம்",
		"po_upload_prompt": (
			"Telegram-ன் Attachment விருப்பத்தைப் பயன்படுத்தி உங்கள் Purchase Order-ஐ PDF வடிவத்தில் அனுப்பவும். "
			"விவரங்களைப் பிரித்தெடுத்து உங்கள் சரிபார்ப்புக்காகத் தயார் செய்வோம்."
		),
		"po_processing": "உங்கள் Purchase Order ஆய்வு செய்யப்படுகிறது. விவரங்கள் பிரித்தெடுக்கப்படும் வரை காத்திருக்கவும்.",
		"po_review_title": "Furniture360 | Purchase Order சரிபார்ப்பு",
		"support_title": "Furniture360 | வாடிக்கையாளர் உதவி",
		"support_prompt": "உங்கள் கேள்வியின் வகையைத் தேர்ந்தெடுக்கவும்:",
		"support_ref_prompt": "தொடர்புடைய ஆர்டர் அல்லது பில்லைத் தேர்ந்தெடுக்கவும், அல்லது தவிர்க்கவும்:",
		"support_details_prompt": "<b>{category}</b> பற்றிய முழு விவரத்தை உள்ளிடவும்:",
		"support_created": "உங்கள் உதவி கோரிக்கை <b>{issue}</b> பதிவு செய்யப்பட்டது.",
		"account_title": "Furniture360 | என் கணக்கு",
		"settings_title": "Furniture360 | மொழி அமைப்புகள்",
		"settings_prompt": "உங்கள் விருப்ப மொழியைத் தேர்ந்தெடுக்கவும்:",
		"language_saved": "மொழி விருப்பம் <b>{lang_name}</b> ஆக மாற்றப்பட்டது.",
		"help_title": "Furniture360 | உதவி",
		"help_body": (
			"பொத்தான்களைப் பயன்படுத்தி தயாரிப்புகளைப் பார்க்க, ஆர்டர் செய்ய, Cart-ஐ மாற்ற, "
			"ஆர்டர்களைக் கண்காணிக்க மற்றும் பில் PDF பதிவிறக்க முடியும்.\n\n"
			"தமிழ், English அல்லது Tanglish-ல் நேரடியாகவும் தட்டச்சு செய்யலாம்."
		),
		"place_order_title": "Furniture360 | ஆர்டர் செய்யவும்",
		"place_order_body": "வகைகளைப் பார்க்கவும், தேடவும், PDF PO அனுப்பவும் அல்லது நேரடியாகத் தட்டச்சு செய்யவும்.",
		"btn_browse": "தயாரிப்புகள்",
		"btn_search": "தேடல்",
		"btn_place_order": "ஆர்டர் செய்",
		"btn_cart": "என் Cart",
		"btn_orders": "என் ஆர்டர்கள்",
		"btn_track": "ஆர்டர் நிலை",
		"btn_invoices": "என் பில்கள்",
		"btn_outstanding": "நிலுவைத் தொகை",
		"btn_upload_po": "PO பதிவேற்று",
		"btn_support": "வாடிக்கையாளர் உதவி",
		"btn_account": "என் கணக்கு",
		"btn_settings": "அமைப்புகள்",
		"btn_back": "பின்செல்",
		"btn_main_menu": "முகப்பு",
		"btn_cancel": "ரத்து செய்",
		"btn_continue": "தொடர்ந்து பார்",
		"btn_prev": "முந்தைய பக்கம்",
		"btn_next": "அடுத்த பக்கம்",
		"btn_refresh": "புதுப்பி",
		"btn_confirm": "உறுதி செய்",
		"btn_help": "உதவி",
		"btn_filters": "வடிகட்டி",
		"btn_clear_filters": "வடிகட்டியை நீக்கு",
		"btn_enter_qty": "எண்ணிக்கை உள்ளிடு",
		"btn_add_cart": "Cart-ல் சேர்",
		"btn_view_cart": "Cart பார்",
		"btn_checkout": "Checkout செல்",
		"btn_clear_cart": "Cart காலி செய்",
		"btn_confirm_clear": "ஆம், காலி செய்",
		"btn_keep_cart": "வைத்திரு",
		"btn_confirm_order": "ஆர்டரை உறுதி செய்",
		"btn_modify_order": "ஆர்டரை மாற்று",
		"btn_cancel_order": "ஆர்டரை ரத்து செய்",
		"btn_back_cart": "Cart-க்கு திரும்பு",
		"btn_view_order": "ஆர்டர் பார்",
		"btn_track_order": "ஆர்டர் நிலை",
		"btn_view_items": "பொருட்கள் பார்",
		"btn_track_delivery": "டெலிவரி நிலை",
		"btn_repeat_order": "மீண்டும் ஆர்டர் செய்",
		"btn_req_cancel": "ரத்து கோரிக்கை",
		"btn_download_pdf": "பில் PDF பதிவிறக்கு",
		"btn_view_outstanding": "நிலுவை பார்",
		"btn_new_search": "புதிய தேடல்",
		"btn_new_address": "புதிய முகவரி கோரு",
		"btn_custom_date": "தேதி உள்ளிடு",
		"btn_add_po_ref": "PO எண் சேர்",
		"btn_add_instr": "குறிப்பு சேர்",
		"btn_review_order": "ஆர்டர் சரிபார்",
		"btn_add_to_cart_po": "Cart-ல் சேர்",
		"btn_mod_date": "டெலிவரி தேதி மாற்று",
		"btn_skip": "தவிர்க்கவும்",
	},
	"tanglish": {
		"brand": "Furniture360",
		"tagline": "Premium Solid Wood Furniture | Retail & Wholesale",
		"welcome_title": "Furniture360-ku Vanakkam",
		"welcome_body": (
			"Enga premium solid wood furniture collection-a paarunga. "
			"Products browse panna, order poda, appuram unga orders & invoices-a Telegram-laye manage pannalam."
		),
		"welcome_ask": "Inniku ungaluku epdi help pannalam?",
		"dear": "Anbulla {name},",
		"unverified_notice": (
			"Unga account innum verify aagala. Mela irukura Telegram User ID-a Furniture360 staff kitta kudunga."
		),
		"unverified_browsing": "Adhuvaraikum neenga enga catalogue-um retail rates-um paarkalam.",
		"auth_required": "Indha service use panna unga Furniture360 account-a verify pannunga.",
		"private_chat_only": "Furniture360 bot kooda private chat open pannunga.",
		"voice_unsupported": "Voice/audio messages support illa. Text type pannunga alladhu PDF Purchase Order upload pannunga.",
		"pdf_only": "PDF Purchase Order mattum dhaan accept pannuvom. Valid PDF anuppunga alladhu text type pannunga.",
		"product_unavailable": "Indha product ippo available illa. Vera products paarunga alladhu enga sales team-a contact pannunga.",
		"missing_info": "Continue panna product select panni correct quantity enter pannunga.",
		"expired_button": "Indha selection ippo active illa. Unga latest order-a continue panna Cart open pannunga.",
		"temp_issue": "Ippo unga request process panna mudiyala. Konjam neram kazhichu try pannunga.",
		"categories_title": "Furniture360 | Product Categories",
		"categories_prompt": "Collection paarka oru category select pannunga:",
		"no_categories": "Ippo endha product category-um illa.",
		"products_title": "Furniture360 | {category}",
		"page_of": "Page {page} / {total_pages}",
		"no_products": "Match aagura products edhuvum kidaikala.",
		"alternatives_note": "Exact match kidaikala. Idhuku similar-a irukura products:",
		"search_title": "Furniture360 | Search Products",
		"search_prompt": (
			"Product name, Item Code, wood type alladhu requirement type pannunga.\n\n"
			"Examples:\n"
			"• ₹5,000-ku keela dining chairs kaatunga\n"
			"• Teak wood king size cot\n"
			"• Chinna office-ku furniture venum"
		),
		"search_results_title": "Furniture360 | Search Results",
		"product_details_title": "Furniture360 | Product Details",
		"product_code": "Product Code",
		"description": "Description",
		"price": "Price",
		"price_unavailable": "Price theriyala; sales team-a contact pannunga",
		"availability": "Availability",
		"in_stock": "In Stock",
		"out_of_stock": "Out of Stock",
		"stock_unknown": "Availability Confirm Pannanum",
		"selected_qty": "Selected Quantity",
		"estimated_amount": "Estimated Amount",
		"enter_qty_prompt": "<b>{name}</b> (<code>{code}</code>, UOM: {uom}) ku evlo quantity (1 - 10,000) venum nu enter pannunga:",
		"invalid_qty": "1 to 10,000 kulla correct quantity enter pannunga.",
		"added_to_cart": "<b>{name}</b> ({qty} {uom}) unga Cart-la add aayiduchu.",
		"cart_title": "Furniture360 | My Cart",
		"cart_empty": "Unga Cart ippo empty-a iruku. Products browse panni add pannunga.",
		"subtotal": "Subtotal",
		"clear_cart_confirm": "Unga Cart-la irukura ellam remove pannalama?",
		"cart_cleared": "Unga Cart clear aayiduchu.",
		"filters_title": "Furniture360 | Filter & Sort",
		"checkout_addr_title": "Furniture360 | Delivery Address",
		"checkout_addr_prompt": "Order-ku delivery address select pannunga:",
		"checkout_new_addr_prompt": (
			"Pudhu delivery address details-a ore message-la anuppunga:\n"
			"Address Line, City, State, 6-digit Pincode, Phone\n\n"
			"Note: Pudhu address staff verification-ku anuppa padum."
		),
		"invalid_address": "Street address, city matrum 6-digit pincode-oda complete details enter pannunga.",
		"checkout_date_title": "Furniture360 | Requested Delivery Date",
		"checkout_date_prompt": (
			"Delivery date select pannunga alladhu <code>YYYY-MM-DD</code> format-la enter pannunga.\n\n"
			"Delivery date sales team confirmation-ku subject-a irukum."
		),
		"past_date": "Inniku alladhu future date select pannunga.",
		"invalid_date": "YYYY-MM-DD format-la valid date enter pannunga.",
		"checkout_opts_title": "Furniture360 | Order Options",
		"checkout_opts_prompt": "PO reference alladhu delivery instructions add pannunga, illana Order Summary paarunga.",
		"enter_po_prompt": "Unga Customer PO reference number enter pannunga:",
		"enter_instr_prompt": "Sales team-ku delivery instructions irundha enter pannunga:",
		"summary_heading": "FURNITURE360\n<b>Order Summary</b>",
		"order_items_heading": "Order Items",
		"payment_summary_heading": "Payment Summary",
		"stock_shortage_warn": "Stock kammiya iruku ({available} {uom} iruku); sales team review venum.",
		"stock_unknown_warn": "Stock availability sales team confirm pannuvanga.",
		"no_tax_note": "Applicable taxes sales team confirm pannuvanga.",
		"summary_footer": "30 nimishathukulla Confirm Order press pannunga. Idhu draft order dhaan, sales team approve pannuvanga.",
		"price_changed_note": "Price illa stock maariruku. Pudhu summary check panni confirm pannunga.",
		"order_ack_title": "Order Request Received",
		"order_ack_body": "Furniture360-la order pannadhuku romba nandri.",
		"order_ref": "Order Reference",
		"order_val": "Order Value",
		"req_delivery": "Requested Delivery",
		"status_label": "Status",
		"awaiting_approval": "Awaiting Sales Team Approval",
		"order_ack_footer": "Enga sales team unga order-a check panni delivery details confirm pannuvanga.",
		"pending_cancelled": "Indha action cancel aayiduchu. Existing orders edhuvum change aagala.",
		"orders_title": "Furniture360 | My Orders",
		"no_orders": "Unga account-la matching orders edhuvum illa.",
		"order_detail_title": "Furniture360 | Order Details",
		"tracking_title": "Furniture360 | Order Tracking",
		"tracking_note": "Indha milestones ERPNext records padi kaatapadudhu.",
		"invoices_title": "Furniture360 | My Invoices",
		"no_invoices": "Submitted invoices edhuvum kidaikala.",
		"invoice_detail_title": "Furniture360 | Invoice Details",
		"outstanding_title": "Furniture360 | Outstanding Payments",
		"no_outstanding": "Unga account-la pending balance edhuvum illa.",
		"po_upload_title": "Furniture360 | Upload Purchase Order",
		"po_upload_prompt": (
			"Telegram attachment option use panni unga Purchase Order-a PDF format-la anuppunga. "
			"Details extract panni review-ku ready pannuvom."
		),
		"po_processing": "Unga Purchase Order check panrom. Details extract aagura varaikum konjam wait pannunga.",
		"po_review_title": "Furniture360 | Purchase Order Review",
		"support_title": "Furniture360 | Customer Support",
		"support_prompt": "Enna madhiri help venum nu select pannunga:",
		"support_ref_prompt": "Related order illa invoice select pannunga, illana Skip pannunga:",
		"support_details_prompt": "<b>{category}</b> pathi full details type pannunga:",
		"support_created": "Unga support request <b>{issue}</b> register aayiduchu. Staff review pannuvanga.",
		"account_title": "Furniture360 | My Account",
		"settings_title": "Furniture360 | Language Settings",
		"settings_prompt": "Unga preferred language select pannunga:",
		"language_saved": "Language preference <b>{lang_name}</b>-ku update aayiduchu.",
		"help_title": "Furniture360 | Help",
		"help_body": (
			"Buttons use panni products paarkalam, cart manage pannalam, order podalam, track pannalam & invoice PDF download pannalam.\n\n"
			"English, Tamil alladhu Tanglish-la eppo venumnaalum type pannalam."
		),
		"place_order_title": "Furniture360 | Place an Order",
		"place_order_body": "Categories browse pannunga, search pannunga, PDF PO upload pannunga alladhu type pannunga.",
		"btn_browse": "Browse Products",
		"btn_search": "Search Products",
		"btn_place_order": "Place an Order",
		"btn_cart": "My Cart",
		"btn_orders": "My Orders",
		"btn_track": "Track Order",
		"btn_invoices": "My Invoices",
		"btn_outstanding": "Outstanding Payments",
		"btn_upload_po": "Upload Purchase Order",
		"btn_support": "Customer Support",
		"btn_account": "My Account",
		"btn_settings": "Settings",
		"btn_back": "Back",
		"btn_main_menu": "Main Menu",
		"btn_cancel": "Cancel",
		"btn_continue": "Continue Shopping",
		"btn_prev": "Previous Page",
		"btn_next": "Next Page",
		"btn_refresh": "Refresh",
		"btn_confirm": "Confirm",
		"btn_help": "Help",
		"btn_filters": "Filters & Sort",
		"btn_clear_filters": "Clear Filters",
		"btn_enter_qty": "Enter Quantity",
		"btn_add_cart": "Add to Cart",
		"btn_view_cart": "View Cart",
		"btn_checkout": "Proceed to Checkout",
		"btn_clear_cart": "Clear Cart",
		"btn_confirm_clear": "Yes, Clear Cart",
		"btn_keep_cart": "Keep Cart",
		"btn_confirm_order": "Confirm Order",
		"btn_modify_order": "Modify Order",
		"btn_cancel_order": "Cancel Order",
		"btn_back_cart": "Back to Cart",
		"btn_view_order": "View Order",
		"btn_track_order": "Track Order",
		"btn_view_items": "View Order Items",
		"btn_track_delivery": "Track Delivery",
		"btn_repeat_order": "Repeat Order",
		"btn_req_cancel": "Request Cancellation",
		"btn_download_pdf": "Download Invoice PDF",
		"btn_view_outstanding": "View Outstanding Payments",
		"btn_new_search": "New Search",
		"btn_new_address": "Request New Address",
		"btn_custom_date": "Enter Custom Date",
		"btn_add_po_ref": "Add PO Reference",
		"btn_add_instr": "Add Instructions",
		"btn_review_order": "Review Order",
		"btn_add_to_cart_po": "Add to Cart",
		"btn_mod_date": "Modify Delivery Date",
		"btn_skip": "Skip / General",
	},
}

LANGUAGE_NAMES = {
	"en": "English",
	"ta": "தமிழ்",
	"tanglish": "Tanglish",
}

ORDER_STAGE_LABELS = {
	"en": {
		"awaiting_approval": "Awaiting Approval",
		"confirmed": "Confirmed",
		"pending_delivery": "Pending Delivery",
		"partially_delivered": "Partially Delivered",
		"completed": "Completed",
		"cancelled": "Cancelled",
		"closed": "Closed",
		"on_hold": "On Hold",
	},
	"ta": {
		"awaiting_approval": "ஒப்புதலுக்கு காத்திருக்கிறது",
		"confirmed": "உறுதி செய்யப்பட்டது",
		"pending_delivery": "டெலிவரி நிலுவையில் உள்ளது",
		"partially_delivered": "பகுதி டெலிவரி செய்யப்பட்டது",
		"completed": "நிறைவடைந்தது",
		"cancelled": "ரத்து செய்யப்பட்டது",
		"closed": "முடிக்கப்பட்டது",
		"on_hold": "நிறுத்தி வைக்கப்பட்டுள்ளது",
	},
	"tanglish": {
		"awaiting_approval": "Awaiting Approval",
		"confirmed": "Confirmed",
		"pending_delivery": "Pending Delivery",
		"partially_delivered": "Partially Delivered",
		"completed": "Completed",
		"cancelled": "Cancelled",
		"closed": "Closed",
		"on_hold": "On Hold",
	},
}


def t(key, lang="en", **kwargs):
	code = lang if lang in TRANSLATIONS else "en"
	template = TRANSLATIONS[code].get(key) or TRANSLATIONS["en"].get(key) or key
	return template.format(**kwargs) if kwargs else template


def format_inr(value):
	"""Format number with Indian numbering grouping (e.g. 1,25,000.00)."""
	num = float(value or 0)
	sign = "-" if num < 0 else ""
	num = abs(num)
	whole, frac = f"{num:.2f}".split(".")
	if len(whole) > 3:
		last_three = whole[-3:]
		rest = whole[:-3]
		parts = []
		while len(rest) > 2:
			parts.append(rest[-2:])
			rest = rest[:-2]
		if rest:
			parts.append(rest)
		whole = ",".join(reversed(parts)) + "," + last_three
	return f"{sign}₹{whole}.{frac}"


def money(value, currency="INR"):
	if currency == "INR":
		return format_inr(value)
	return f"{escape(str(currency))} {float(value or 0):,.2f}"


def readable_date(value):
	if not value:
		return "Not provided"
	if isinstance(value, str):
		try:
			value = datetime.fromisoformat(value).date()
		except ValueError:
			return escape(value)
	elif isinstance(value, datetime):
		value = value.date()
	return value.strftime("%-d %b %Y") if isinstance(value, date) else escape(str(value))


def qty_str(value):
	val = float(value or 0)
	return str(int(val)) if val == int(val) else f"{val:g}"


def availability_label(status, qty=None, lang="en"):
	if status == "in_stock":
		base = t("in_stock", lang)
		return f"{base} ({qty_str(qty)})" if qty is not None else base
	if status == "out_of_stock":
		return t("out_of_stock", lang)
	return t("stock_unknown", lang)


def safe_html_chunks(text, size=3500):
	"""Split long Telegram HTML messages cleanly while balancing open HTML tags."""
	text = text or ""
	if len(text) <= size:
		return [text]

	tag_re = re.compile(r"<(/?)(b|i|u|s|code|pre|a)(?:\s+[^>]*)?>", re.IGNORECASE)
	chunks_out = []
	remaining = text
	while remaining:
		if len(remaining) <= size:
			chunks_out.append(remaining)
			break
		cut = remaining.rfind("\n\n", 0, size)
		if cut <= 0:
			cut = remaining.rfind("\n", 0, size)
		if cut <= 0:
			cut = size
		# Avoid cutting inside a tag <...> or entity &...;
		last_lt = remaining.rfind("<", 0, cut)
		last_gt = remaining.rfind(">", 0, cut)
		if last_lt > last_gt:
			cut = last_lt if last_lt > 0 else size
		part = remaining[:cut]
		stack = []
		for m in tag_re.finditer(part):
			closing, tag = m.group(1), m.group(2).lower()
			if not closing:
				stack.append((tag, m.group(0)))
			elif stack and stack[-1][0] == tag:
				stack.pop()
		closing_suffix = "".join(f"</{tag}>" for tag, _ in reversed(stack))
		reopen_prefix = "".join(full for _, full in stack)
		chunks_out.append(part + closing_suffix)
		remaining = reopen_prefix + remaining[cut:].lstrip("\n")
	return chunks_out


def welcome(sender, customer=None, customer_name=None, lang="en"):
	if customer:
		greeting = f"{t('dear', lang, name=escape(customer_name or customer))}\n\n" if customer_name else ""
		return (
			f"<b>{t('welcome_title', lang)}</b>\n"
			f"<i>{t('tagline', lang)}</i>\n\n"
			f"{greeting}"
			f"{t('welcome_body', lang)}\n\n"
			f"{t('welcome_ask', lang)}"
		)
	return (
		f"<b>{t('welcome_title', lang)}</b>\n"
		f"<i>{t('tagline', lang)}</i>\n\n"
		f"Telegram User ID: <code>{escape(str(sender))}</code>\n"
		f"{t('unverified_notice', lang)}\n\n"
		f"{t('unverified_browsing', lang)}"
	)


def product_list(products, title="Matching products"):
	lines = [f"<b>{escape(title)}</b>", ""]
	for index, product in enumerate(products, 1):
		name = escape(str(product.get("item_name") or product.get("name") or "Product"))
		code = escape(str(product.get("item_code") or product.get("name") or ""))
		lines.append(f"<b>{index}.</b> {name} <code>{code}</code>")
	lines.append("\nSelect a product below to view details.")
	return "\n".join(lines)


def text_only(lang="en"):
	return f"<b>{t('brand', lang)}</b>\n{t('voice_unsupported', lang)}"


def categories_message(cats, lang="en"):
	lines = [f"<b>{t('categories_title', lang)}</b>", ""]
	if not cats:
		lines.append(t("no_categories", lang))
	else:
		lines.append(t("categories_prompt", lang))
	return "\n".join(lines)


def products_page_message(
	title,
	page_data,
	lang="en",
	filters=None,
	exact_match=True,
):
	lines = [f"<b>{escape(title)}</b>"]
	active_filter_parts = _describe_filters(filters)
	if active_filter_parts:
		lines.append(f"<i>Filters: {escape(' | '.join(active_filter_parts))}</i>")
	if not exact_match and page_data["items"]:
		lines.append(f"\n<i>{t('alternatives_note', lang)}</i>")
	lines.append("")
	if not page_data["items"]:
		lines.append(t("no_products", lang))
	else:
		start_idx = (page_data["page"] - 1) * 5 + 1
		for idx, item_row in enumerate(page_data["items"], start_idx):
			name = escape(str(item_row.get("item_name") or item_row.get("name")))
			code = escape(str(item_row.get("item_code") or item_row.get("name")))
			price_txt = (
				f"{money(item_row['rate'], item_row.get('currency', 'INR'))} / {escape(item_row.get('uom', 'Nos'))}"
				if item_row.get("price_available")
				else t("price_unavailable", lang)
			)
			avail_txt = availability_label(
				item_row.get("availability", "unknown"), item_row.get("available_qty"), lang
			)
			lines.append(
				f"<b>{idx}. {name}</b>\n"
				f"   Code: <code>{code}</code> | {price_txt}\n"
				f"   {t('availability', lang)}: {escape(avail_txt)}"
			)
		lines.append(f"\n{t('page_of', lang, page=page_data['page'], total_pages=page_data['total_pages'])}")
	return "\n".join(lines)


def _describe_filters(filters):
	if not filters:
		return []
	parts = []
	if filters.get("wood_type"):
		parts.append(f"Wood: {filters['wood_type']}")
	if filters.get("min_price") is not None or filters.get("max_price") is not None:
		lo = format_inr(filters["min_price"]) if filters.get("min_price") is not None else "₹0"
		hi = format_inr(filters["max_price"]) if filters.get("max_price") is not None else "Any"
		parts.append(f"Price: {lo} - {hi}")
	if filters.get("in_stock"):
		parts.append("In Stock")
	if filters.get("sort_by") == "price_asc":
		parts.append("Price: Low to High")
	elif filters.get("sort_by") == "price_desc":
		parts.append("Price: High to Low")
	return parts


def product_detail_message(detail, lang="en"):
	desc = escape((detail.get("description") or "")[:500]) or "Solid wood furniture item."
	price_txt = (
		f"{money(detail['rate'], detail.get('currency', 'INR'))} per {escape(detail['uom'])}"
		if detail.get("price_available")
		else t("price_unavailable", lang)
	)
	amt_txt = (
		money(detail["amount"], detail.get("currency", "INR"))
		if detail.get("price_available")
		else t("price_unavailable", lang)
	)
	avail_txt = availability_label(detail["availability"], detail.get("available_qty"), lang)
	return (
		f"<b>{t('product_details_title', lang)}</b>\n\n"
		f"<b>{escape(detail['item_name'])}</b>\n"
		f"{t('product_code', lang)}: <code>{escape(detail['item_code'])}</code>\n"
		f"{t('description', lang)}: {desc}\n\n"
		f"{t('price', lang)}: <b>{price_txt}</b>\n"
		f"{t('availability', lang)}: {escape(avail_txt)}\n\n"
		f"{t('selected_qty', lang)}: <b>{qty_str(detail['quantity'])} {escape(detail['uom'])}</b>\n"
		f"{t('estimated_amount', lang)}: <b>{amt_txt}</b>"
	)


def filters_message(filters, lang="en"):
	parts = _describe_filters(filters)
	active = escape(", ".join(parts)) if parts else "None"
	return (
		f"<b>{t('filters_title', lang)}</b>\n\n"
		f"Active filters: {active}\n\n"
		"Select filters backed by our catalogue below:"
	)


def cart_message(cart_lines, subtotal, currency="INR", lang="en"):
	lines = [f"<b>{t('cart_title', lang)}</b>", ""]
	if not cart_lines:
		lines.append(t("cart_empty", lang))
		return "\n".join(lines)
	for idx, row in enumerate(cart_lines, 1):
		name = escape(row["item_name"])
		code = escape(row["item_code"])
		uom = escape(row["uom"])
		lines.append(
			f"<b>{idx}. {name}</b> (<code>{code}</code>)\n"
			f"   Quantity: {qty_str(row['quantity'])} {uom}\n"
			f"   Unit Price: {money(row['rate'], currency)}\n"
			f"   Amount: <b>{money(row['amount'], currency)}</b>"
		)
	lines.append(f"\n<b>{t('subtotal', lang)}: {money(subtotal, currency)}</b>")
	return "\n".join(lines)


def checkout_address_message(addresses, selected_name=None, new_addr=None, lang="en"):
	lines = [f"<b>{t('checkout_addr_title', lang)}</b>", "", t("checkout_addr_prompt", lang), ""]
	if not addresses:
		lines.append("No saved addresses were found on your customer profile.")
	else:
		for idx, addr in enumerate(addresses, 1):
			mark = " ✓" if addr["name"] == selected_name else ""
			lines.append(f"<b>{idx}. {escape(addr.get('address_title') or addr['name'])}{mark}</b>\n   {escape(addr['display'])}")
	if new_addr:
		lines.append(f"\nNew Address Request: {escape(new_addr)}")
	return "\n".join(lines)


def checkout_date_message(current_date=None, lang="en"):
	lines = [f"<b>{t('checkout_date_title', lang)}</b>", "", t("checkout_date_prompt", lang)]
	if current_date:
		lines.append(f"\nSelected Date: <b>{readable_date(current_date)}</b>")
	return "\n".join(lines)


def checkout_options_message(checkout, lang="en"):
	po = escape(checkout.get("po_reference") or "Not provided")
	instr = escape(checkout.get("instructions") or "None")
	addr = escape(checkout.get("shipping_address_display") or checkout.get("new_address_text") or "Default / To be confirmed")
	deliv = readable_date(checkout.get("delivery_date"))
	return (
		f"<b>{t('checkout_opts_title', lang)}</b>\n\n"
		f"Delivery Address: {addr}\n"
		f"{t('req_delivery', lang)}: {deliv}\n"
		f"PO Reference: {po}\n"
		f"Instructions: {instr}\n\n"
		f"{t('checkout_opts_prompt', lang)}"
	)


def order_summary_message(doc, snapshot_data, entry_items, lang="en"):
	currency = doc.currency or "INR"
	addr_text = escape(re.sub(r"<[^>]*>", " ", doc.shipping_address or "").strip()) or "To be confirmed"
	lines = [
		t("summary_heading", lang),
		"",
		f"Customer: <b>{escape(doc.customer_name or doc.customer)}</b>",
		f"{t('req_delivery', lang)}: <b>{readable_date(doc.delivery_date)}</b>",
		f"Delivery Address: {addr_text}",
	]
	if doc.po_no:
		lines.append(f"PO Reference: <code>{escape(doc.po_no)}</code>")
	lines.extend(["", f"<b>{t('order_items_heading', lang)}</b>"])
	stock_map = snapshot_data.get("stock") or {}
	for idx, row in enumerate(doc.items, 1):
		lines.append(
			f"\n<b>{idx}. {escape(row.item_name)}</b> (<code>{escape(row.item_code)}</code>)\n"
			f"   Quantity: {qty_str(row.qty)} {escape(row.uom)}\n"
			f"   Rate: {money(row.rate, currency)}\n"
			f"   Amount: <b>{money(row.amount, currency)}</b>"
		)
		available = stock_map.get(row.item_code)
		if available is None:
			lines.append(f"   <i>{t('stock_unknown_warn', lang)}</i>")
		elif available < float(row.qty) * float(row.conversion_factor or 1):
			lines.append(
				f"   <i>{t('stock_shortage_warn', lang, available=qty_str(available), uom=escape(row.stock_uom))}</i>"
			)
		src = next((r for r in entry_items if r.item_code == row.item_code and r.uom == row.uom), None)
		if src and src.has_requested_rate and abs(float(src.requested_rate) - float(row.rate)) > 0.005:
			lines.append(
				f"   <i>PO Price Discrepancy: PO rate {money(src.requested_rate, currency)}; "
				f"Authorised rate {money(row.rate, currency)} applies.</i>"
			)

	lines.extend(["", f"<b>{t('payment_summary_heading', lang)}</b>"])
	lines.append(f"{t('subtotal', lang)}: {money(doc.net_total, currency)}")
	if doc.discount_amount:
		lines.append(f"Discount: -{money(doc.discount_amount, currency)}")
	for tax in doc.taxes:
		lines.append(f"{escape(re.sub(r'<[^>]*>', '', tax.description or 'Tax'))}: {money(tax.tax_amount, currency)}")
	if doc.taxes:
		lines.append(f"Taxes Total: {money(doc.total_taxes_and_charges, currency)}")
	else:
		lines.append(f"Taxes: <i>{t('no_tax_note', lang)}</i>")
	lines.append(f"<b>Grand Total: {money(doc.rounded_total or doc.grand_total, currency)}</b>")
	if doc.terms:
		lines.append(f"\nInstructions: {escape(re.sub(r'<[^>]*>', ' ', doc.terms).strip())}")
	lines.append(f"\n<i>{t('summary_footer', lang)}</i>")
	return "\n".join(lines)


def order_acknowledgement_message(order_name, grand_total, currency, delivery_date, customer_name=None, lang="en"):
	lines = [
		f"<b>{t('order_ack_title', lang)}</b>",
		"",
		t("dear", lang, name=escape(customer_name or "Customer")),
		"",
		t("order_ack_body", lang),
		"",
		f"{t('order_ref', lang)}: <code>{escape(order_name)}</code>",
		f"{t('order_val', lang)}: <b>{money(grand_total, currency)}</b>",
		f"{t('req_delivery', lang)}: {readable_date(delivery_date)}",
		f"{t('status_label', lang)}: <b>{t('awaiting_approval', lang)}</b>",
		"",
		t("order_ack_footer", lang),
	]
	return "\n".join(lines)


def stage_label(stage, lang="en"):
	table = ORDER_STAGE_LABELS.get(lang) or ORDER_STAGE_LABELS["en"]
	return table.get(stage) or stage.replace("_", " ").title()


def orders_list_message(data, status_filter="all", lang="en"):
	lines = [f"<b>{t('orders_title', lang)}</b>"]
	if status_filter != "all":
		lines.append(f"<i>Filter: {escape(stage_label(status_filter, lang))}</i>")
	lines.append("")
	if not data["orders"]:
		lines.append(t("no_orders", lang))
	else:
		for idx, row in enumerate(data["orders"], (data["page"] - 1) * 5 + 1):
			lines.append(
				f"<b>{idx}.</b> <code>{escape(row.name)}</code> · {escape(stage_label(row['stage'], lang))}\n"
				f"   Date: {readable_date(row.transaction_date)} | Total: <b>{money(row['display_total'], row.currency)}</b>"
			)
		lines.append(f"\n{t('page_of', lang, page=data['page'], total_pages=data['total_pages'])}")
	return "\n".join(lines)


def order_detail_message(detail, show_items=False, lang="en"):
	lines = [
		f"<b>{t('order_detail_title', lang)}</b>",
		"",
		f"Order Reference: <code>{escape(detail['name'])}</code>",
		f"Order Date: {readable_date(detail['transaction_date'])}",
		f"Requested Delivery: {readable_date(detail['delivery_date'])}",
		f"Status: <b>{escape(stage_label(detail['stage'], lang))}</b>",
		f"Billing Status: {escape(detail['billing_status'])} ({detail['per_billed']:.0f}%)",
		f"Delivery Status: {escape(detail['delivery_status'])} ({detail['per_delivered']:.0f}%)",
		f"Order Amount: <b>{money(detail['grand_total'], detail['currency'])}</b>",
	]
	if detail.get("po_no"):
		lines.append(f"PO Reference: <code>{escape(detail['po_no'])}</code>")
	if show_items:
		lines.append("\n<b>Items</b>")
		for idx, row in enumerate(detail["items"], 1):
			lines.append(
				f"{idx}. {escape(row['item_name'])} (<code>{escape(row['item_code'])}</code>) — "
				f"{qty_str(row['qty'])} {escape(row['uom'])} × {money(row['rate'], detail['currency'])} = "
				f"<b>{money(row['amount'], detail['currency'])}</b>"
			)
	return "\n".join(lines)


def order_tracking_message(track, lang="en"):
	milestone_names = {
		"received": "Order Request Received",
		"approved": "Order Approved",
		"pending_fulfilment": "Pending Fulfilment",
		"partially_delivered": "Partially Delivered (Delivery Note Issued)",
		"delivery_notes_completed": "Delivery Notes Completed (Physical Delivery Confirmation Pending)",
		"cancelled": "Cancelled",
	}
	lines = [
		f"<b>{t('tracking_title', lang)}</b>",
		"",
		f"Order Reference: <code>{escape(track['name'])}</code>",
		f"Requested Delivery: {readable_date(track['delivery_date'])}",
		f"Current Status: <b>{escape(stage_label(track['stage'], lang))}</b>",
		"",
		"<b>Verified Milestones</b>",
	]
	for m in track["milestones"]:
		prefix = "✓" if m["done"] else "○"
		label = milestone_names.get(m["key"], m["key"])
		date_part = f" ({readable_date(m['date'])})" if m.get("date") else ""
		lines.append(f"{prefix} {escape(label)}{escape(date_part)}")

	if track["delivery_notes"]:
		lines.append("\n<b>Delivery Notes</b>")
		for dn in track["delivery_notes"]:
			pack = ""
			if dn["packing_approved"] is True:
				pack = " · Packing Approved"
			elif dn["packing_approved"] is False:
				pack = " · Packing Pending"
			lines.append(
				f"• <code>{escape(dn['name'])}</code> — Posted {readable_date(dn['posting_date'])} ({escape(dn['status'])}{pack})"
			)
	lines.append(f"\n<i>{t('tracking_note', lang)}</i>")
	return "\n".join(lines)


def invoices_list_message(data, lang="en"):
	lines = [f"<b>{t('invoices_title', lang)}</b>", ""]
	if not data["invoices"]:
		lines.append(t("no_invoices", lang))
	else:
		for idx, inv in enumerate(data["invoices"], (data["page"] - 1) * 5 + 1):
			lines.append(
				f"<b>{idx}.</b> <code>{escape(inv.name)}</code> · {escape(inv.status or 'Submitted')}\n"
				f"   Date: {readable_date(inv.posting_date)} | Amount: <b>{money(inv['display_total'], inv.currency)}</b>\n"
				f"   Outstanding: {money(inv.outstanding_amount, inv.currency)}"
			)
		lines.append(f"\n{t('page_of', lang, page=data['page'], total_pages=data['total_pages'])}")
	return "\n".join(lines)


def invoice_detail_message(inv, lang="en"):
	return (
		f"<b>{t('invoice_detail_title', lang)}</b>\n\n"
		f"Invoice Reference: <code>{escape(inv['name'])}</code>\n"
		f"Invoice Date: {readable_date(inv['posting_date'])}\n"
		f"Due Date: {readable_date(inv['due_date'])}\n"
		f"Invoice Amount: <b>{money(inv['grand_total'], inv['currency'])}</b>\n"
		f"Paid Amount: {money(inv['paid_amount'], inv['currency'])}\n"
		f"Outstanding Amount: <b>{money(inv['outstanding_amount'], inv['currency'])}</b>\n"
		f"Payment Status: <b>{escape(inv['status'] or 'Submitted')}</b>"
	)


def outstanding_message(summary, lang="en"):
	lines = [f"<b>{t('outstanding_title', lang)}</b>", ""]
	if not summary["balances"] and not summary["invoices"]:
		lines.append(t("no_outstanding", lang))
		return "\n".join(lines)
	for b in summary["balances"]:
		lines.append(f"Total Outstanding ({escape(b['currency'])}): <b>{money(b['outstanding'], b['currency'])}</b>")
	if summary["invoices"]:
		lines.append("\n<b>Unpaid Invoices</b>")
		for inv in summary["invoices"][:15]:
			lines.append(
				f"• <code>{escape(inv.name)}</code> — {money(inv.outstanding_amount, inv.currency)} "
				f"(Due: {readable_date(inv.due_date)})"
			)
	return "\n".join(lines)


def pdf_review_message(entry, pdf_meta, quote_map, lang="en"):
	lines = [
		f"<b>{t('po_review_title', lang)}</b>",
		"",
		f"Customer PO Number: <code>{escape(entry.customer_po_reference or 'Not found')}</code>",
		f"PO Date: {readable_date(pdf_meta.get('po_date'))}",
		f"Requested Delivery Date: {readable_date(entry.requested_delivery_date)}",
	]
	if pdf_meta.get("customer_mismatch"):
		lines.append(
			f"\n<i>Note: PO lists customer '{escape(pdf_meta.get('document_customer') or '')}', "
			"which differs from your verified account. Sales team review is required.</i>"
		)
	lines.append("\n<b>Extracted Items</b>")
	if not entry.items:
		lines.append("No products were extracted from the PDF.")
	for idx, row in enumerate(entry.items, 1):
		if row.matching_status == "Matched" and row.item_code:
			q = quote_map.get(row.item_code)
			auth_rate = money(q["rate"], q["currency"]) if q else t("price_unavailable", lang)
			lines.append(
				f"\n<b>{idx}. {escape(row.item_name)}</b> (<code>{escape(row.item_code)}</code>)\n"
				f"   Quantity: {qty_str(row.quantity)} {escape(row.uom or 'Nos')}\n"
				f"   Authorised Price: {auth_rate}"
			)
			if row.has_requested_rate:
				lines.append(f"   PO Requested Rate: {money(row.requested_rate)}")
				if q and abs(float(row.requested_rate) - float(q["rate"])) > 0.005:
					lines.append("   <i>Price Discrepancy: Authorised price will apply.</i>")
		else:
			lines.append(
				f"\n<b>{idx}. Unmatched Product:</b> {escape(row.original_product_description or 'Unknown')}\n"
				f"   Quantity: {qty_str(row.quantity or 1)}"
			)
			if row.has_requested_rate:
				lines.append(f"   PO Requested Rate: {money(row.requested_rate)}")
	return "\n".join(lines)


def account_message(profile, lang="en"):
	lines = [
		f"<b>{t('account_title', lang)}</b>",
		"",
		f"Customer Name: <b>{escape(profile['customer_name'])}</b>",
		f"Customer Type: {escape(profile.get('customer_type') or 'Customer')}",
		f"Phone: {escape(profile.get('mobile_no') or 'Not registered')}",
		f"Email: {escape(profile.get('email_id') or 'Not registered')}",
		f"Preferred Language: <b>{escape(LANGUAGE_NAMES.get(lang, 'English'))}</b>",
		"",
		"<b>Delivery Addresses</b>",
	]
	if not profile["addresses"]:
		lines.append("No saved delivery addresses.")
	else:
		for idx, addr in enumerate(profile["addresses"], 1):
			lines.append(f"{idx}. {escape(addr['display'])}")
	return "\n".join(lines)
