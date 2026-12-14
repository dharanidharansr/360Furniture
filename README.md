# Furniture360 — Conversational & Multi-Role Furniture Commerce Platform

**Furniture360** is a retail and wholesale solid wood furniture trading platform based in Chennai, India, built on **Frappe / ERPNext v16** with:

1. **ERPNext Backend (`furniture360/`)** — Shared business queries, pricing, draft `Sales Order` provisioning, idempotency controls, invoice PDFs, and approval workflows.
2. **AI-Powered Telegram Commerce Storefront (`furniture360/api/telegram_bot/`)** — Button-driven inline/reply keyboard storefront with natural-language understanding and PDF Purchase Order extraction powered by **Google Gemini** (`google-genai`).
3. **Multi-Role Next.js Web Portal (`frontend/`)** — Public brand website, Retail Customer portal, Wholesale Dealer portal, and operational Admin portal connected directly to live ERPNext records over authenticated Frappe sessions.

> **Scope Notes**
> - Voice processing and Multi-Warehouse Stock Finder are intentionally excluded.
> - Customer-submitted orders always create **draft** `Sales Order` records (`docstatus = 0`) and are never auto-submitted.
> - Customer and dealer account approvals are governed exclusively in **ERPNext Desk** using the `Portal Registration Approval` Workflow.

---

## Repository Structure

```text
furniture360/
├── README.md
├── pyproject.toml
├── license.txt
├── frontend/                          # Next.js App Router storefront & multi-role portals
│   ├── public/logo.png                # Official Furniture360 brand logo
│   └── src/
│       ├── app/(public)/              # /, /about, /collections, /products, /wholesale, /contact, /login, /register
│       ├── app/customer/              # Retail customer portal (/customer/*)
│       ├── app/dealer/                # Wholesale dealer portal (/dealer/*)
│       ├── app/admin/                 # Staff operations portal (/admin/*)
│       └── app/api/                   # Server-side auth, file proxy, invoice PDF & portal API bridge
└── furniture360/                      # Frappe / ERPNext custom app
    ├── hooks.py                       # App hooks (after_migrate setup, doc_events, 20:00 Telegram scheduler)
    ├── api/
    │   ├── commerce_config.py         # Configuration helper (env F360_* or site_config commerce_*)
    │   ├── commerce_diagnostics.py    # Health checks & diagnostics helpers
    │   ├── commerce_schema.py         # Pydantic schemas for structured Gemini extraction
    │   ├── commerce_setup.py          # Custom fields, roles, Workflow, Workspace shortcuts & backfill
    │   ├── ai_order.py                # Gemini NLU & PDF Purchase Order extraction
    │   ├── erp_queries.py             # Shared ERPNext queries, cart state, pricing & draft Sales Order creation
    │   ├── portal_auth.py             # Portal auth context resolution, registration & password flows
    │   ├── portal_products.py         # Public & authenticated customer/dealer catalogue APIs
    │   ├── portal_orders.py           # Cart, checkout, bulk order, PO upload, orders & invoice PDFs
    │   ├── portal_accounts.py         # Profile, addresses, language preference & customer support APIs
    │   ├── portal_admin.py            # Operational dashboard, order submission, customer/dealer/product views
    │   ├── backorder.py               # Backorder notifications on stock/billing events
    │   ├── dispatch_evidence.py       # Delivery Note dispatch validation & audit protection
    │   ├── telegram.py                # Existing scheduled daily order summary (cron 0 20 * * *)
    │   └── telegram_bot/              # Independent long-polling Telegram commerce bot
    │       ├── listener.py            # Polling loop & durable inbox/outbox worker
    │       ├── order.py               # Interactive flow controller & callback routing
    │       ├── keyboards.py           # Native Telegram Inline & Reply Keyboards
    │       └── messages.py            # Multilingual (English / தமிழ் / Tanglish) HTML formatters
    └── furniture360/
        ├── doctype/
        │   ├── portal_registration/           # Desk approval DocType (REG-YYYY-#####)
        │   ├── ai_smart_order_entry/          # AI order audit log & idempotency records
        │   ├── ai_smart_order_item/           # Child table for extracted order items
        │   ├── commerce_telegram_update/      # Durable Telegram update inbox/outbox queue
        │   └── dispatch_evidence/             # Delivery Note dispatch verification records
        └── workspace/furniture360/            # Furniture360 Desk workspace with Portal Registration shortcuts
```

---

## Key Capabilities

### 1. Public Storefront & Multi-Role Web Portal (`frontend/`)
- **Public Website**: Editorial landing page, company overview, product collections, published product catalogue (`/products`, `/products/[item-code]`), wholesale overview, contact information, and Telegram assistant link.
- **Retail Customer Portal (`/customer/*`)**: Dashboard, retail catalogue, persistent shopping cart, guided checkout, draft order placement, order tracking, standard ERPNext invoice PDF downloads, customer support requests (`Issue`), and profile/language management.
- **Wholesale Dealer Portal (`/dealer/*`)**: Dashboard with credit limit and receivables summary, customer-specific wholesale `Price List` pricing, multi-item bulk order entry grid, shared Gemini AI PDF Purchase Order upload & review, order history, outstanding invoices, and PDF downloads.
- **Admin Portal (`/admin/*`)**: Multi-channel management dashboard, order management (including standard ERPNext `Sales Order` submission), customer & Telegram mapping, dealer commercial `Price List` management, website product visibility & image management, Telegram/AI activity monitoring, and support management.

### 2. Customer & Dealer Registration Workflow (ERPNext Desk)
- New registrations via `/register` (Retail or Dealer) create a disabled `Website User` (`enabled = 0`) and a `Portal Registration` record in **`Pending Approval`** without pre-creating `Customer` duplicates or assigning `Furniture360 Dealer` privileges.
- Only users with **`Sales Manager`** or **`System Manager`** roles can transition `Portal Registration` via the **`Portal Registration Approval`** Frappe Workflow (`Approve` / `Reject`). Self-approval is blocked.
- **On Approve**: Enables the `Website User`, creates or links the `Customer` without duplicates, assigns the Customer Group (`Retail Customer` or `Wholesale Dealer`), Price List, and role (`Customer` or `Furniture360 Dealer`), creates any submitted `Address`, and records `approved_by` and `approved_on`.
- **On Reject**: Requires a mandatory `rejection_reason`, disables portal access, records `rejected_by` and `rejected_on`, and preserves the `Portal Registration` document for audit (delete disabled).
- Accessible in ERPNext Desk under **Furniture360 → Portal Registrations** (`/app/portal-registration`) or **Selling → Portal Registrations**.

### 3. Telegram AI Commerce Bot (`furniture360/api/telegram_bot/`)
- Independent long-polling listener (`listener.py`) backed by durable `Commerce Telegram Update` records.
- Full button-driven shopping experience: category browsing, paginated product lists, search & filters, quantity controls, persistent shopping cart, guided checkout with address/date validation, order summary & confirmation with durable idempotency, order tracking, invoice PDFs, and support requests.
- Natural-language shopping requests and PDF Purchase Order extraction via `ai_order.py` using structured Pydantic schemas (`commerce_schema.py`), always grounded in live ERPNext master and pricing data.
- Supports **English**, **தமிழ்**, and **Tanglish** preferences per customer.

---

## Configuration

### Backend (`site_config.json` or environment variables)
Configuration is read via `commerce_config.setting(key)` from `F360_<KEY>` environment variables or `commerce_<key>` entries in your Frappe site's `site_config.json`:

| Config Key (`site_config.json`) | Environment Variable | Purpose |
|---|---|---|
| `commerce_user` | `F360_USER` | Dedicated enabled integration `User` holding only the `Furniture360 Commerce` role (`commerce_setup.SERVICE_USER`) |
| `commerce_company` | `F360_COMPANY` | Company name (defaults to `Furniture360`) |
| `commerce_public_price_list` | `F360_PUBLIC_PRICE_LIST` | Retail selling price list (defaults to `Standard Retail Selling`) |
| `commerce_telegram_bot_token` | `F360_TELEGRAM_BOT_TOKEN` | Telegram Bot API token for the commerce listener |
| `commerce_gemini_api_key` | `F360_GEMINI_API_KEY` | Google Gemini API key for NLU & PDF PO extraction |

### Frontend (`frontend/.env.local`)
Copy `frontend/.env.example` to `frontend/.env.local`:

```bash
cp frontend/.env.example frontend/.env.local
```

```env
FRAPPE_BASE_URL=http://127.0.0.1:8002
NEXT_PUBLIC_TELEGRAM_BOT_URL=https://t.me/intelevobot
NEXT_PUBLIC_SITE_NAME=Furniture360
```

---

## Installation & Running

### 1. Frappe / ERPNext App Setup & Migration
From your Frappe bench root:

```bash
bench get-app furniture360 <repo-url> --branch version-16
bench --site <your-site> install-app furniture360
bench --site <your-site> migrate
```

Running `bench migrate` triggers `furniture360.api.commerce_setup.setup`, which idempotently provisions custom fields on `Customer`/`Item`/`Sales Order`/`Issue`, portal/commerce roles, the `Portal Registration Approval` Workflow, workspace shortcuts, and backfill records.

### 2. Telegram Commerce Listener
Run the Telegram bot worker independently from the bench `sites/` directory:

```bash
../env/bin/python -m furniture360.api.telegram_bot.listener --site <your-site>
```

### 3. Next.js Web Frontend (`frontend/`)

```bash
cd frontend
npm install
npm run dev          # Development server on http://localhost:3000
```

Production check & start:

```bash
cd frontend
npx next typegen
npx tsc --noEmit
npm run lint
npm run build
npm run start -- -p 3000
```

---

## Security & Operational Guardrails

- **No Shared Admin API Keys in Browser**: Next.js forwards only the authenticated caller's `HttpOnly` Frappe session cookie (`f360_sid`).
- **Role Isolation**: Retail customers cannot access wholesale dealer price lists or B2B bulk/PO tools; dealers and customers are scoped strictly to their own ERPNext `Customer` records; admin portal endpoints require an enabled `System User` with `System Manager`, `Sales Manager`, or `Sales User`.
- **Safe AI Integration**: Gemini extracts structured search parameters and Purchase Order items via Pydantic schemas; it never executes arbitrary SQL/Python or sets transactional prices/totals independently.
- **No Unapproved Wholesale Access**: Dealers receive wholesale pricing and `Furniture360 Dealer` access only after authorised `Sales Manager` or `System Manager` approval in ERPNext Desk.

---

## License

MIT — see [license.txt](license.txt).
