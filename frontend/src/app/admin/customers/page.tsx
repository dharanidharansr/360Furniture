import { AdminCustomersView, type AdminCustomerRow } from "@/components/admin/admin-customers-view";
import { frappeMethod, getSessionSid } from "@/lib/frappe";

export const dynamic = "force-dynamic";

export default async function AdminCustomersPage({
  searchParams,
}: {
  searchParams: Promise<{ search?: string; page?: string }>;
}) {
  const sid = await getSessionSid();
  const sp = await searchParams;
  const data = await frappeMethod<{
    customers: AdminCustomerRow[];
    total: number;
    page: number;
    total_pages: number;
  }>(
    "furniture360.api.portal_admin.list_customers",
    { search: sp.search, page: Number(sp.page || "1") || 1, page_size: 20 },
    { httpMethod: "GET", sid }
  );

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-editorial text-3xl font-semibold text-forest">Customer Management</h1>
        <p className="mt-1 text-sm text-charcoal/70">
          Manage retail portal access and staff-verified Telegram User ID mappings.
        </p>
      </div>
      <AdminCustomersView data={data} initialSearch={sp.search} />
    </div>
  );
}
