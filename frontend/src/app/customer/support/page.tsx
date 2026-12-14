import { SupportView } from "@/components/portal/support-view";
import { frappeMethod, getSessionSid } from "@/lib/frappe";
import type { InvoiceRow, OrderSummaryRow, SupportIssue } from "@/types/portal";

export const dynamic = "force-dynamic";

export default async function CustomerSupportPage() {
  const sid = await getSessionSid();
  const [issues, ordersData, invoicesData] = await Promise.all([
    frappeMethod<SupportIssue[]>("furniture360.api.portal_orders.list_support_requests", undefined, {
      httpMethod: "GET",
      sid,
    }),
    frappeMethod<{ orders: OrderSummaryRow[] }>(
      "furniture360.api.portal_orders.list_orders",
      { page: 1, page_size: 10 },
      { httpMethod: "GET", sid }
    ),
    frappeMethod<{ invoices: InvoiceRow[] }>(
      "furniture360.api.portal_orders.list_invoices",
      { page: 1, page_size: 10 },
      { httpMethod: "GET", sid }
    ),
  ]);

  return (
    <div className="space-y-6">
      <h1 className="font-editorial text-3xl font-semibold text-forest">Customer Support</h1>
      <SupportView
        initialIssues={issues}
        orderRefs={ordersData.orders.map((o) => o.name)}
        invoiceRefs={invoicesData.invoices.map((i) => i.name)}
      />
    </div>
  );
}
