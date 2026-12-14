import { OrdersListView } from "@/components/portal/orders-view";
import { frappeMethod, getSessionSid } from "@/lib/frappe";
import type { OrderSummaryRow } from "@/types/portal";

export const dynamic = "force-dynamic";

export default async function DealerOrdersPage({
  searchParams,
}: {
  searchParams: Promise<{ status?: string; page?: string }>;
}) {
  const sid = await getSessionSid();
  const sp = await searchParams;
  const statusFilter = sp.status || "all";
  const page = Number(sp.page || "1") || 1;
  const data = await frappeMethod<{
    orders: OrderSummaryRow[];
    total: number;
    page: number;
    total_pages: number;
  }>(
    "furniture360.api.portal_orders.list_orders",
    { status_filter: statusFilter, page, page_size: 10 },
    { httpMethod: "GET", sid }
  );

  return (
    <div className="space-y-6">
      <h1 className="font-editorial text-3xl font-semibold text-forest">Wholesale Orders</h1>
      <OrdersListView
        data={data}
        statusFilter={statusFilter}
        basePath="/dealer/orders"
        cartHref="/dealer/cart"
      />
    </div>
  );
}
