import { CatalogueBrowser } from "@/components/public/catalogue-browser";
import { ErrorBanner } from "@/components/ui/states";
import { frappeMethod } from "@/lib/frappe";
import type { CategorySummary, ProductSummary } from "@/types/portal";

export const dynamic = "force-dynamic";

export default async function PublicProductsPage({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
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

  let data: {
    items: ProductSummary[];
    total: number;
    page: number;
    total_pages: number;
    exact_match?: boolean;
    categories: CategorySummary[];
    wood_types: string[];
  } | null = null;
  let errorMsg = "";

  try {
    data = await frappeMethod("furniture360.api.portal_products.public_catalogue", {
      ...query,
      page_size: 12,
    }, { httpMethod: "GET", guest: true });
  } catch (err) {
    errorMsg = err instanceof Error ? err.message : "Unable to load catalogue.";
  }

  return (
    <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8">
      <div className="mb-8">
        <p className="text-xs font-semibold uppercase tracking-[0.2em] text-wood">
          Public Retail Catalogue
        </p>
        <h1 className="font-editorial mt-2 text-4xl font-semibold text-forest">
          Solid Wood Furniture
        </h1>
        <p className="mt-2 max-w-2xl text-sm text-charcoal/75">
          Approved products with standard retail selling rates in INR. Sign in with a customer or
          dealer account to place orders with your applicable pricing.
        </p>
      </div>

      {errorMsg || !data ? (
        <ErrorBanner message={errorMsg || "Catalogue is temporarily unavailable."} />
      ) : (
        <CatalogueBrowser
          initialData={data}
          basePath="/products"
          productHrefPrefix="/products"
          initialQuery={query}
        />
      )}
    </div>
  );
}
