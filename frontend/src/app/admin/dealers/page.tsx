import { AdminDealersView, type AdminDealerRow } from "@/components/admin/admin-dealers-view";
import { frappeMethod, getSessionSid } from "@/lib/frappe";

export const dynamic = "force-dynamic";

export default async function AdminDealersPage({
  searchParams,
}: {
  searchParams: Promise<{ search?: string; page?: string }>;
}) {
  const sid = await getSessionSid();
  const sp = await searchParams;
  const data = await frappeMethod<{
    dealers: AdminDealerRow[];
    price_lists: string[];
    customer_groups: string[];
  }>(
    "furniture360.api.portal_admin.list_dealers",
    { search: sp.search, page: Number(sp.page || "1") || 1, page_size: 20 },
    { httpMethod: "GET", sid }
  );

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-editorial text-3xl font-semibold text-forest">
          Wholesale Dealer Management
        </h1>
        <p className="mt-1 text-sm text-charcoal/70">
          Review dealer accounts and assign ERPNext wholesale Price Lists. Registration
          approvals are managed in ERPNext Desk.
        </p>
      </div>
      <AdminDealersView data={data} initialSearch={sp.search} />
    </div>
  );
}
