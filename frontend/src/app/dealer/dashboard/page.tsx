import Link from "next/link";
import { FileSpreadsheet, Package, TableProperties, Truck } from "lucide-react";
import { Badge, statusTone } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { formatDate, formatINR, stageLabel } from "@/lib/format";
import { frappeMethod, getSessionSid } from "@/lib/frappe";
import type { InvoiceRow, OrderSummaryRow } from "@/types/portal";

export const dynamic = "force-dynamic";

interface DealerDashboardData {
  profile: { customer_name: string };
  total_order_value: number;
  total_orders: number;
  recent_orders: OrderSummaryRow[];
  pending_delivery_count: number;
  recent_invoices: InvoiceRow[];
  outstanding: { balances: { currency: string; outstanding: number }[] };
  credit_limit: { credit_limit: number } | null;
}

export default async function DealerDashboardPage() {
  const sid = await getSessionSid();
  const data = await frappeMethod<DealerDashboardData>(
    "furniture360.api.portal_accounts.get_dashboard",
    undefined,
    { httpMethod: "GET", sid }
  );
  const outstandingAmt = data.outstanding.balances.reduce((acc, b) => acc + b.outstanding, 0);

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-editorial text-3xl font-semibold text-forest">
            {data.profile.customer_name}
          </h1>
          <p className="mt-1 text-sm text-charcoal/70">
            B2B Wholesale Ordering, PDF Purchase Order Extraction &amp; Account Ledger Summary
          </p>
        </div>
        <div className="flex flex-wrap gap-2.5">
          <Link href="/dealer/bulk-order">
            <Button>
              <TableProperties className="h-4 w-4" />
              Bulk Order Grid
            </Button>
          </Link>
          <Link href="/dealer/upload-po">
            <Button variant="wood">
              <FileSpreadsheet className="h-4 w-4" />
              Upload PO PDF
            </Button>
          </Link>
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardContent className="p-5">
            <div className="flex items-center justify-between text-xs text-charcoal/65">
              <span>Total Order Value</span>
              <Package className="h-4 w-4 text-forest" />
            </div>
            <p className="mt-2 text-2xl font-bold text-forest">{formatINR(data.total_order_value)}</p>
            <p className="mt-1 text-xs text-charcoal/65">{data.total_orders} active orders</p>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-5">
            <div className="flex items-center justify-between text-xs text-charcoal/65">
              <span>Pending Deliveries</span>
              <Truck className="h-4 w-4 text-wood" />
            </div>
            <p className="mt-2 text-2xl font-bold text-charcoal">{data.pending_delivery_count}</p>
            <Link href="/dealer/orders?status=pending_delivery" className="mt-1 inline-block text-xs font-medium text-forest hover:underline">
              Track shipments
            </Link>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-5">
            <span className="text-xs text-charcoal/65">Outstanding Receivables</span>
            <p className="mt-2 text-2xl font-bold text-charcoal">{formatINR(outstandingAmt)}</p>
            <Link href="/dealer/outstanding" className="mt-1 inline-block text-xs font-medium text-forest hover:underline">
              View statement
            </Link>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-5">
            <span className="text-xs text-charcoal/65">Approved Credit Limit</span>
            <p className="mt-2 text-2xl font-bold text-charcoal">
              {data.credit_limit ? formatINR(data.credit_limit.credit_limit) : "Not configured"}
            </p>
            <p className="mt-1 text-xs text-charcoal/60">
              {data.credit_limit ? "ERPNext Customer Credit Limit" : "Contact accounts team"}
            </p>
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader className="flex-row items-center justify-between">
            <CardTitle>Recent Purchase Activity</CardTitle>
            <Link href="/dealer/orders" className="text-xs font-semibold text-forest hover:underline">
              All Orders
            </Link>
          </CardHeader>
          <CardContent>
            {data.recent_orders.length === 0 ? (
              <p className="text-sm text-charcoal/65">No orders recorded yet.</p>
            ) : (
              <div className="divide-y divide-charcoal/8">
                {data.recent_orders.map((ord) => (
                  <Link
                    key={ord.name}
                    href={`/dealer/orders/${encodeURIComponent(ord.name)}`}
                    className="flex items-center justify-between py-3 hover:bg-ivory/60"
                  >
                    <div>
                      <p className="font-mono text-xs font-semibold text-forest">{ord.name}</p>
                      <p className="text-xs text-charcoal/65">
                        {formatDate(ord.transaction_date)}
                        {ord.po_no ? ` · PO: ${ord.po_no}` : ""}
                      </p>
                    </div>
                    <div className="text-right">
                      <p className="text-sm font-semibold">{formatINR(ord.display_total, ord.currency)}</p>
                      <Badge tone={statusTone(ord.stage)}>{stageLabel(ord.stage)}</Badge>
                    </div>
                  </Link>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex-row items-center justify-between">
            <CardTitle>Recent Invoices</CardTitle>
            <Link href="/dealer/invoices" className="text-xs font-semibold text-forest hover:underline">
              All Invoices
            </Link>
          </CardHeader>
          <CardContent>
            {data.recent_invoices.length === 0 ? (
              <p className="text-sm text-charcoal/65">No submitted invoices found.</p>
            ) : (
              <div className="divide-y divide-charcoal/8">
                {data.recent_invoices.map((inv) => (
                  <div key={inv.name} className="flex items-center justify-between py-3">
                    <div>
                      <p className="font-mono text-xs font-semibold text-forest">{inv.name}</p>
                      <p className="text-xs text-charcoal/65">Due {formatDate(inv.due_date)}</p>
                    </div>
                    <div className="flex items-center gap-3">
                      <span className="text-sm font-semibold">
                        {formatINR(inv.display_total, inv.currency)}
                      </span>
                      <a
                        href={`/api/invoices/${encodeURIComponent(inv.name)}/pdf`}
                        className="text-xs font-semibold text-forest underline"
                      >
                        PDF
                      </a>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
