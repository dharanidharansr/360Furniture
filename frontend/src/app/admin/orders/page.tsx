import { AdminOrdersView, type AdminOrderRow } from "@/components/admin/admin-orders-view";
import { frappeMethod, getSessionSid } from "@/lib/frappe";

export const dynamic = "force-dynamic";

export default async function AdminOrdersPage({
  searchParams,
}: {
  searchParams: Promise<{ channel?: string; status?: string; search?: string; page?: string }>;
}) {
  const sid = await getSessionSid();
  const sp = await searchParams;
  const page = Number(sp.page || "1") || 1;
  const data = await frappeMethod<{
    orders: AdminOrderRow[];
    total: number;
    page: number;
    total_pages: number;
  }>(
    "furniture360.api.portal_admin.list_orders",
    { channel: sp.channel, status: sp.status, search: sp.search, page, page_size: 15 },
    { httpMethod: "GET", sid }
  );

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-editorial text-3xl font-semibold text-forest">Unified Order Management</h1>
        <p className="mt-1 text-sm text-charcoal/70">
          Review, approve, submit, or annotate orders from Customer Portal, Dealer Portal, Telegram,
          and ERPNext.
        </p>
      </div>
      <AdminOrdersView data={data} initialFilters={sp} />
    </div>
  );
}
