import { AdminProductsView, type AdminProductRow } from "@/components/admin/admin-products-view";
import { frappeMethod, getSessionSid } from "@/lib/frappe";

export const dynamic = "force-dynamic";

export default async function AdminProductsPage({
  searchParams,
}: {
  searchParams: Promise<{ search?: string; item_group?: string; page?: string }>;
}) {
  const sid = await getSessionSid();
  const sp = await searchParams;
  const data = await frappeMethod<{
    items: AdminProductRow[];
    total: number;
    page: number;
    total_pages: number;
    item_groups: string[];
  }>(
    "furniture360.api.portal_admin.list_products",
    { search: sp.search, item_group: sp.item_group, page: Number(sp.page || "1") || 1, page_size: 20 },
    { httpMethod: "GET", sid }
  );

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-editorial text-3xl font-semibold text-forest">
          Website Catalogue Management
        </h1>
        <p className="mt-1 text-sm text-charcoal/70">
          Control website publication, featured status, and product imagery directly on the ERPNext
          Item Master.
        </p>
      </div>
      <AdminProductsView data={data} initialFilters={sp} />
    </div>
  );
}
