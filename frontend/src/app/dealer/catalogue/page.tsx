import { CatalogueBrowser } from "@/components/public/catalogue-browser";
import { frappeMethod, getSessionSid } from "@/lib/frappe";
import type { CategorySummary, ProductSummary } from "@/types/portal";

export const dynamic = "force-dynamic";

export default async function DealerCataloguePage({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const sid = await getSessionSid();
  const sp = await searchParams;
  const pick = (k: string) => (typeof sp[k] === "string" ? (sp[k] as string) : undefined);
  const query = {
    category: pick("category"),
    search: pick("search"),
    wood_type: pick("wood_type"),
    min_price: pick("min_price"),
    max_price: pick("max_price"),
    sort_by: pick("sort_by"),
    page: Number(pick("page") || "1") || 1,
  };

  const data = await frappeMethod<{
    items: ProductSummary[];
    total: number;
    page: number;
    total_pages: number;
    exact_match?: boolean;
    categories: CategorySummary[];
    wood_types: string[];
    price_list?: string;
  }>("furniture360.api.portal_products.portal_catalogue", { ...query, page_size: 12 }, { httpMethod: "GET", sid });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-editorial text-3xl font-semibold text-forest">Wholesale Catalogue</h1>
        <p className="mt-1 text-sm text-charcoal/70">
          Showing your assigned wholesale rates ({data.price_list || "Wholesale Selling"}) and
          ERPNext Pricing Rules.
        </p>
      </div>
      <CatalogueBrowser
        initialData={data}
        basePath="/dealer/catalogue"
        productHrefPrefix="/dealer/catalogue"
        canOrder
        isDealer
        initialQuery={query}
      />
    </div>
  );
}
