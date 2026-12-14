import { InvoicesView } from "@/components/portal/invoices-view";
import { frappeMethod, getSessionSid } from "@/lib/frappe";
import type { InvoiceRow } from "@/types/portal";

export const dynamic = "force-dynamic";

export default async function DealerInvoicesPage({
  searchParams,
}: {
  searchParams: Promise<{ page?: string }>;
}) {
  const sid = await getSessionSid();
  const sp = await searchParams;
  const page = Number(sp.page || "1") || 1;
  const data = await frappeMethod<{
    invoices: InvoiceRow[];
    total: number;
    page: number;
    total_pages: number;
  }>("furniture360.api.portal_orders.list_invoices", { page, page_size: 10 }, { httpMethod: "GET", sid });

  return (
    <div className="space-y-6">
      <h1 className="font-editorial text-3xl font-semibold text-forest">Dealer Invoices</h1>
      <InvoicesView data={data} basePath="/dealer/invoices" />
    </div>
  );
}
