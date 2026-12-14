import { BulkOrderGrid } from "@/components/dealer/bulk-order-grid";
import { frappeMethod, getSessionSid } from "@/lib/frappe";
import type { ProductSummary } from "@/types/portal";

export const dynamic = "force-dynamic";

export default async function DealerBulkOrderPage() {
  const sid = await getSessionSid();
  const data = await frappeMethod<{ items: ProductSummary[]; price_list?: string }>(
    "furniture360.api.portal_products.portal_catalogue",
    { page: 1, page_size: 60 },
    { httpMethod: "GET", sid }
  );

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-editorial text-3xl font-semibold text-forest">Bulk Order Entry</h1>
        <p className="mt-1 text-sm text-charcoal/70">
          Fast B2B line entry using your assigned {data.price_list || "Wholesale Selling"} pricing.
        </p>
      </div>
      <BulkOrderGrid products={data.items} />
    </div>
  );
}
