# Furniture360 Web Portal & Administration Frontend

Next.js App Router frontend for **Furniture360** (Chennai-based solid wood furniture retail & wholesale trading), integrated with ERPNext (`furniture360` app) and the AI-powered Telegram commerce assistant.

## Architecture

- **Public Website (`/`, `/about`, `/collections`, `/products`, `/products/[item-code]`, `/wholesale`, `/contact`, `/login`, `/register`)** — Public editorial storefront displaying published ERPNext items and standard retail INR pricing.
- **Customer Portal (`/customer/*`)** — Retail dashboard, catalogue, persistent cart, checkout, draft order confirmation, order tracking, invoice PDF downloads, support tickets, and account/language preferences.
- **Dealer Portal (`/dealer/*`)** — Wholesale dashboard, assigned wholesale Price List catalogue, editable bulk order entry grid, Gemini AI Purchase Order PDF extraction & review, outstanding receivables & credit limit summary, and invoice PDFs.
- **Admin Portal (`/admin/*`)** — Live KPIs and Recharts operational dashboards, unified multi-channel order management (Customer Portal, Dealer Portal, Telegram, ERPNext) with standard `Sales Order` submission, customer/Telegram ID management, dealer commercial Price List assignment, website product publication management, Telegram & AI activity monitoring, and support management. Registration approvals and rejections are performed directly in ERPNext Desk under **Portal Registration**.

All browser requests pass through Next.js server-side Route Handlers and React Server Components (`src/lib/frappe.ts`), forwarding only the caller's `HttpOnly` Frappe `sid` session cookie (`f360_sid`)—never a shared Administrator API token.

## Environment Configuration

Copy `.env.example` to `.env.local`:

```bash
cp .env.example .env.local
```

Variables:
- `FRAPPE_BASE_URL` (server-only, e.g. `http://127.0.0.1:8002`)
- `NEXT_PUBLIC_TELEGRAM_BOT_URL` (public Telegram assistant URL, e.g. `https://t.me/intelevobot`)
- `NEXT_PUBLIC_SITE_NAME` (`Furniture360`)

## Installation & Execution

```bash
cd /home/sr/eval/apps/furniture360/frontend
npm install
npm run dev      # Development server (default port 3000)
```

Production build and start:

```bash
npx tsc --noEmit
npm run lint
npm run build
npm run start -- -p 3000
```

## ERPNext Backend Prerequisites

From the bench root (`/home/sr/eval`):

```bash
bench --site furniture360.localhost migrate
bench --site furniture360.localhost execute furniture360.tests.test_portal.run
bench --site furniture360.localhost execute furniture360.tests.test_commerce.run
```
