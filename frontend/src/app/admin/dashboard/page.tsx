import Link from "next/link";
import { AdminDashboardCharts } from "@/components/admin/dashboard-charts";
import { Badge, statusTone } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { formatDate, formatINR } from "@/lib/format";
import { frappeMethod, getSessionSid } from "@/lib/frappe";

export const dynamic = "force-dynamic";

interface AdminDashData {
  date_from: string;
  date_to: string;
  metrics: {
    sales_value: number;
    awaiting_approval: number;
    confirmed_orders: number;
    pending_deliveries: number;
    active_customers: number;
    active_dealers: number;
    pending_dealers: number;
    pending_registrations?: number;
    website_orders: number;
    telegram_orders: number;
    ai_processed_orders: number;
    outstanding_receivables: number;
    open_support_requests: number;
  };
  channel_breakdown: { channel: string; count: number }[];
  sales_trend: { date: string; value: number; orders: number }[];
  recent_orders: {
    name: string;
    customer_name: string;
    transaction_date: string;
    grand_total: number;
    docstatus: number;
    status: string;
    channel: string;
  }[];
}

export default async function AdminDashboardPage({
  searchParams,
}: {
  searchParams: Promise<{ from?: string; to?: string }>;
}) {
  const sid = await getSessionSid();
  const sp = await searchParams;
  const data = await frappeMethod<AdminDashData>(
    "furniture360.api.portal_admin.admin_dashboard",
    { date_from: sp.from, date_to: sp.to },
    { httpMethod: "GET", sid }
  );
  const m = data.metrics;

  const cards = [
    { label: "Confirmed Sales Value", value: formatINR(m.sales_value), sub: `${m.confirmed_orders} confirmed orders` },
    { label: "Awaiting Approval", value: String(m.awaiting_approval), sub: "Draft Sales Orders" },
    { label: "Pending Deliveries", value: String(m.pending_deliveries), sub: "Submitted, awaiting delivery" },
    { label: "Outstanding Receivables", value: formatINR(m.outstanding_receivables), sub: "Unpaid submitted invoices" },
    {
      label: "Active Customers / Dealers",
      value: `${m.active_customers} / ${m.active_dealers}`,
      sub: `${m.pending_registrations ?? m.pending_dealers} pending Desk registration(s)`,
    },
    { label: "Website / Telegram Orders", value: `${m.website_orders} / ${m.telegram_orders}`, sub: `${m.ai_processed_orders} AI-processed total` },
    { label: "Open Support Requests", value: String(m.open_support_requests), sub: "ERPNext Issues" },
  ];

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="font-editorial text-3xl font-semibold text-forest">
            Operations Dashboard
          </h1>
          <p className="mt-1 text-sm text-charcoal/70">
            Live metrics across ERPNext, Customer Portal, Dealer Portal, and Telegram Commerce.
          </p>
        </div>

        <form method="GET" action="/admin/dashboard" className="flex flex-wrap items-end gap-2">
          <div>
            <label className="mb-1 block text-[11px] font-semibold text-charcoal/65">From</label>
            <Input type="date" name="from" defaultValue={data.date_from} className="h-9 w-36" />
          </div>
          <div>
            <label className="mb-1 block text-[11px] font-semibold text-charcoal/65">To</label>
            <Input type="date" name="to" defaultValue={data.date_to} className="h-9 w-36" />
          </div>
          <Button type="submit" size="sm">
            Filter Dates
          </Button>
        </form>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {cards.map((c) => (
          <Card key={c.label}>
            <CardContent className="p-5">
              <p className="text-xs font-medium text-charcoal/65">{c.label}</p>
              <p className="mt-2 text-2xl font-bold text-forest">{c.value}</p>
              <p className="mt-1 text-xs text-charcoal/60">{c.sub}</p>
            </CardContent>
          </Card>
        ))}
      </div>

      <AdminDashboardCharts
        salesTrend={data.sales_trend}
        channelBreakdown={data.channel_breakdown}
      />

      <Card>
        <CardHeader className="flex-row items-center justify-between">
          <CardTitle>Recent Sales Orders</CardTitle>
          <Link href="/admin/orders" className="text-xs font-semibold text-forest hover:underline">
            Manage All Orders
          </Link>
        </CardHeader>
        <CardContent className="divide-y divide-charcoal/8">
          {data.recent_orders.map((o) => (
            <div key={o.name} className="flex flex-wrap items-center justify-between gap-3 py-3 text-sm">
              <div>
                <p className="font-mono text-xs font-semibold text-forest">{o.name}</p>
                <p className="text-xs text-charcoal/70">
                  {o.customer_name} · {formatDate(o.transaction_date)}
                </p>
              </div>
              <div className="flex items-center gap-3">
                <Badge tone="wood">{o.channel}</Badge>
                <Badge tone={statusTone(o.docstatus === 0 ? "draft" : o.status)}>
                  {o.docstatus === 0 ? "Draft" : o.status}
                </Badge>
                <span className="font-semibold">{formatINR(o.grand_total)}</span>
              </div>
            </div>
          ))}
        </CardContent>
      </Card>
    </div>
  );
}
