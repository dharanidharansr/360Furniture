# Furniture360 — End-to-End ERPNext, Telegram AI & Web Commerce Platform

**Furniture360** is a Chennai-based retail and wholesale solid wood furniture trading platform built on **Frappe v16 / ERPNext v16**, integrating:

1. **ERPNext Core & Customisations (`furniture360/`)** — Master data, procurement-to-invoice accounting, Real-Time Backorder Tracking, Scheduled Daily Sales Overview via Telegram, Pre-Delivery Packing Checklist (`Dispatch Evidence`), and Desk-governed registration approvals (`Portal Registration Approval` Workflow).
2. **AI-Powered Telegram Commerce Storefront (`furniture360/api/telegram_bot/`)** — Native Inline/Reply keyboard storefront, multilingual NLU (English, தமிழ், Tanglish), and PDF Purchase Order extraction powered by Google Gemini (`google-genai`).
3. **Multi-Role Next.js Web Portal (`frontend/`)** — Public website, Retail Customer Portal, Wholesale Dealer Portal, and operational Admin Portal sharing ERPNext as the single source of truth.

> **Intentionally Excluded Features**
> - Voice processing, Multi-Warehouse Stock Finder, and Record POD (Proof of Delivery) are excluded and must not be restored.
> - Customer/dealer orders are always inserted as **draft** `Sales Order` records (`docstatus = 0`) until reviewed and submitted by authorised staff.

---

## Business Lifecycle

```text
Supplier Purchase Order → Purchase Receipt (Stock Receipt)
  → Real-Time Backorder Alert (Socket.IO to authorised staff)
  → Customer / Dealer Enquiry (Web Portal or Telegram Bot)
  → Cart / Bulk Entry / Gemini PDF Purchase Order Review
  → Draft Sales Order (docstatus = 0) → Staff Review & Submit
  → Draft Delivery Note → Dispatch Evidence (5 Packing Checks + Stock Manager Approval)
  → Delivery Note Submit → Sales Invoice → Payment Entry
  → Admin Operational Dashboard & Daily Sales Overview (Telegram 20:00 IST)
```

---

## Customisations Overview

### 1. Real-Time Backorder Tracking
- **Hooks (`hooks.py` & `api/backorder.py`)**: Triggers `check_backorders` asynchronously (`enqueue_after_commit=True`) for positive stock movements (`Stock Entry`, `Purchase Receipt`, `Stock Reconciliation`, `Purchase Invoice` with `update_stock`, and Sales Return `Delivery Note` / `Sales Invoice`) within the Furniture360 company.
- **Query & Deduplication (`utils/check_backorders.py`, `utils/get_pending_orders.py`)**: Excludes Closed/Completed/Cancelled/On Hold `Sales Order`s, handles Stock UOM ↔ Transaction UOM conversion factors, subtracts reserved stock conservatively from `Bin`, and deduplicates per voucher in Redis cache.
- **Real-Time Alerting (`utils/send_alert.py`, `public/js/backorder.js`)**: Emits `f360_backorder_alert` only to enabled `System User`s holding `Sales Manager`, `Sales User`, `Stock Manager`, `Stock User`, or `System Manager` roles. `backorder.js` guards against duplicate Socket.IO bindings and displays Item Code, Item Name, Warehouse, Received Qty, Available/Free Stock, and pending Sales Order rows with Delivery Dates and direct links.

### 2. Scheduled Daily Sales Overview (`api/telegram.py`)
- Scheduled via `hooks.py` (`cron: "0 20 * * *"`) respecting site timezone (`Asia/Kolkata`).
- Queries submitted, non-cancelled documents (`docstatus = 1`) for Furniture360 and formats INR values with `format_inr()`.
- Reports **Sales Orders** (excluding Closed orders) separately from **Sales Invoices** (regular invoices + credit note returns net total), alongside **Operational Summary** (Pending Deliveries, Draft Orders Awaiting Review, and Backorder Shortage Lines).
- Enforces per-day deduplication in cache (`f360:daily_report_sent:<company>:<date>`) and logs sanitized HTTP/network errors without exposing bot tokens.

### 3. Pre-Delivery Packing Checklist (`Dispatch Evidence`)
- **One-to-One Control**: `delivery_note` on `Dispatch Evidence` is unique (`set_only_once`).
- **Auto-Generated 5-Point Checklist**: Initial save populates the 5 mandatory checks (`Correct item and quantity.`, `No scratches or damages.`, `All fittings and accessories included.`, `Protective wrapping verified.`, `Ready for transportation.`) with `outcome = "Pending"`.
- **Approval Controls (`doctype/dispatch_evidence/dispatch_evidence.py`)**:
  - Only `Stock Manager` or `System Manager` can set `packing_approved = 1`, and only when all 5 checks are `"Yes"` or `"Not Applicable"`.
  - `approved_by`, `approved_on`, and `dn_snapshot` (SHA-256 signature of customer, items, quantities, UOMs, warehouses) are maintained strictly server-side (`before_validate` + `validate`).
- **Delivery Note Guard (`api/dispatch_evidence.py`)**:
  - `before_submit` blocks non-return Furniture360 `Delivery Note` submission without valid packing approval and matching `dn_snapshot`.
  - `validate` automatically invalidates `packing_approved` if material details on a draft `Delivery Note` change after packing approval.
  - `on_trash` and `validate` prevent deleting or silently modifying `Dispatch Evidence` tied to approved packing or submitted Delivery Notes.

### 4. ERPNext-Based Registration Approval (`Portal Registration`)
- Web registrations (`/register`) create a disabled `Website User` (`enabled = 0`) and a `Portal Registration` (`REG-YYYY-#####`) in **`Pending Approval`** without creating duplicate `Customer`s or granting wholesale access prematurely.
- Governed by the **`Portal Registration Approval`** Frappe Workflow (`Sales Manager` and `System Manager` only; self-approval blocked).
- Approving provisions/links `Customer`, `Address`, `Customer Group`, assigned selling `Price List`, portal role (`Customer` or `Furniture360 Dealer`), enables login, and records `approved_by` / `approved_on`. Rejecting requires `rejection_reason` and preserves the audit record.

---

## Web & Telegram Unified Architecture

Both channels share `api/erp_queries.py` for pricing (`quote`, `price_list`), stock availability (`stock`, `_stock_map_for_codes`), catalogue search (`search_catalog`, `category_products`), `Sales Order` preview/snapshot/PO-deduplication (`preview`, `snapshot`, `po_key`), order tracking (`order_tracking`), invoice PDFs (`invoice_pdf`), receivables (`outstanding_summary`), and support records (`support_record`), as well as `api/ai_order.py` for Gemini extraction.

Channel carts (`web:<customer>` vs Telegram `<sender>/<chat>`) intentionally stay isolated so Telegram navigation state never conflicts with web browsing, while sharing `custom_commerce_po_key` checks and `Customer.custom_preferred_language` preference sync across channels.

### Portal Route & Role Matrix

| Role / Experience | Allowed Frappe Access | Portal Routes | Key Restrictions |
|---|---|---|---|
| Public / Guest | Published `Item`s (`custom_website_published = 1`), `Standard Retail Selling` | `/`, `/about`, `/collections`, `/products`, `/wholesale`, `/contact`, `/login`, `/register` | Cannot access wholesale prices or private customer records |
| Retail Customer | `Website User` (`Customer` role, Approved `Portal Registration`) | `/customer/*` | Restricted to own orders, invoices, support issues, and retail pricing |
| Wholesale Dealer | `Website User` (`Furniture360 Dealer` role, Approved `Portal Registration`) | `/dealer/*` | Restricted to own company records, assigned wholesale Price List, bulk order & PO upload; cannot self-edit billing addresses directly |
| Admin / Staff | Enabled `System User` (`System Manager`, `Sales Manager`, `Sales User`) | `/admin/*` + ERPNext Desk | Enforces Frappe document permissions; registration approvals occur exclusively in ERPNext Desk |

---

## Repository Structure

```text
furniture360/
├── README.md
├── pyproject.toml
├── license.txt
├── frontend/                          # Next.js 16 App Router storefront & portals
│   ├── public/logo.png                # Official Furniture360 logo (1448x1086)
│   └── src/
│       ├── app/(public)/              # Public website routes
│       ├── app/customer/              # Retail customer portal
│       ├── app/dealer/                # Wholesale dealer portal
│       ├── app/admin/                 # Staff operations portal
│       ├── app/api/                   # Server-side Frappe session bridge & upload handlers
│       └── components/                # UI, auth, catalogue, dealer, portal & admin components
└── furniture360/                      # Frappe / ERPNext app
    ├── hooks.py
    ├── api/                           # Shared ERP queries, portal APIs, backorder, dispatch & Telegram report
    ├── api/telegram_bot/              # Independent Telegram polling listener, callbacks, keyboards & messages
    ├── public/js/backorder.js         # Socket.IO real-time backorder alert modal
    ├── tests/test_lifecycle.py        # End-to-end automated lifecycle & negative QA test suite
    ├── utils/                         # Backorder checker, pending order SQL query & alert publisher
    └── furniture360/
        ├── doctype/
        │   ├── portal_registration/
        │   ├── dispatch_evidence/
        │   ├── dispatch_evidence_checklist_item/
        │   ├── ai_smart_order_entry/
        │   ├── ai_smart_order_item/
        │   └── commerce_telegram_update/
        └── workspace/furniture360/
```

---

## Configuration

### Frappe Site Configuration (`site_config.json` or `F360_*` env vars)

| Key (`site_config.json`) | Env Var | Purpose |
|---|---|---|
| `commerce_user` | `F360_USER` | Dedicated enabled `System User` (`furniture360-commerce@example.com`) holding only `Furniture360 Commerce` role |
| `commerce_company` | `F360_COMPANY` | Company boundary (`Furniture360`) |
| `commerce_public_price_list` | `F360_PUBLIC_PRICE_LIST` | Public retail Price List (`Standard Retail Selling`) |
| `commerce_warehouses` | `F360_WAREHOUSES` | Approved saleable warehouses (`["Finished Goods - F360", "Stores - F360"]`) |
| `commerce_telegram_bot_token` | `F360_TELEGRAM_BOT_TOKEN` | Telegram Bot API token (fallback: `BOT_ID`) |
| `commerce_report_chat_id` | `F360_REPORT_CHAT_ID` | Telegram chat ID for daily sales report (fallback: `CHAT_ID`) |
| `commerce_gemini_api_key` | `F360_GEMINI_API_KEY` | Gemini API key for NLU & PDF PO extraction |

### Frontend Environment (`frontend/.env.local`)
Copy `frontend/.env.example` to `frontend/.env.local`:

```env
FRAPPE_BASE_URL=http://127.0.0.1:8002
NEXT_PUBLIC_TELEGRAM_BOT_URL=https://t.me/intelevobot
NEXT_PUBLIC_SITE_NAME=Furniture360
```

---

## Service Management & Running

### Bench & Database Site
The inspected site directory is `furniture360.localhost` (`sites/common_site_config.json` sets `"default_site": "furniture360.localhost"`, web port `8002`, Socket.IO port `9002`, Redis cache `13002`, Redis queue `11002`).

```bash
# 1. Start ERPNext web, Socket.IO, Redis, scheduler & worker processes
cd /home/sr/eval
bench start

# 2. Apply migrations & clear cache after updates
bench --site furniture360.localhost migrate
bench --site furniture360.localhost clear-cache

# 3. Check scheduler & worker health
bench --site furniture360.localhost doctor
```

### Telegram Commerce Listener (`systemd`)
Managed via `/etc/systemd/system/furniture360-commerce.service` (runs as user `sr` from `/home/sr/eval/sites`):

```bash
sudo systemctl status furniture360-commerce.service
sudo systemctl restart furniture360-commerce.service
journalctl -u furniture360-commerce.service -n 50 --no-pager
```

> Never start a second polling process for the same `commerce_telegram_bot_token`.

### Next.js Web Portal (`frontend/`)

```bash
cd /home/sr/eval/apps/furniture360/frontend
npm install
npx next typegen && npx tsc --noEmit && npm run lint && npm run build
npm run start -- -H 127.0.0.1 -p 3000
```

---

## Testing

Run the savepoint-isolated end-to-end backend lifecycle suite (covers master data, Supplier PO → Purchase Receipt → Backorder alerts, `Dispatch Evidence` checklist & DN submission block, Daily Sales Overview, `Portal Registration` Workflow, and Web/Telegram commerce):

```bash
cd /home/sr/eval
bench --site furniture360.localhost execute furniture360.tests.test_lifecycle.run
```

Frontend verification:

```bash
cd /home/sr/eval/apps/furniture360/frontend
npx next typegen && npx tsc --noEmit && npm run lint && npm run build
```

---

## Known Limitations & Operational Notes

- **Tax Templates**: `Sales Taxes and Charges Template` is currently unconfigured (`0` templates on `furniture360.localhost`), so ERPNext order totals compute ₹0.00 taxes until GST templates are configured in ERPNext Desk.
- **Company Default Bank Account**: `Company.default_bank_account` is currently unset on `Furniture360`, which triggers a standard ERPNext Desk chart prompt on the Accounting Bank Balance chart until assigned.
- **Service Boot Configuration**: `furniture360-commerce.service` and `mariadb.service` start automatically, whereas Frappe web/Socket.IO/Redis/worker processes (`Procfile` via `bench start`) and the Next.js server (`frontend/`) are started manually (or should be wired into Supervisor/systemd for unattended production boot).
- **Daily Report Delivery Testing**: Live outbound delivery of `telegram.py` to Telegram depends on external network reachability to `api.telegram.org` and is unit-tested using a mocked HTTP client in `test_lifecycle.py`.

---

## Troubleshooting

- **`Service redis_cache is not running` during `bench migrate`**: Start `bench start` in `/home/sr/eval` first so Redis (`13002` / `11002`), web (`8002`), and Socket.IO (`9002`) are listening.
- **Next.js login says `Pending Approval` or `Rejected`**: Open ERPNext Desk → **Furniture360 → Portal Registrations** and approve/review the `Portal Registration` with a `Sales Manager` or `System Manager` user.
- **Delivery Note submission blocked**: Create/open the linked **Dispatch Evidence**, complete all 5 packing checks (`Yes` or `Not Applicable`), and save `Packing Approved` as a `Stock Manager` or `System Manager`. If items or quantities on the draft Delivery Note were edited afterward, re-approve packing.

---

## License

MIT — see [license.txt](license.txt).
