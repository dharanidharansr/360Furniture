import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { EmptyState } from "@/components/ui/states";
import { frappeMethod } from "@/lib/frappe";
import type { CategorySummary } from "@/types/portal";

export const revalidate = 60;

export default async function CollectionsPage() {
  let categories: CategorySummary[] = [];
  let woodTypes: string[] = [];
  try {
    const data = await frappeMethod<{ categories: CategorySummary[]; wood_types: string[] }>(
      "furniture360.api.portal_products.public_catalogue",
      { page: 1, page_size: 1 },
      { httpMethod: "GET", guest: true }
    );
    categories = data.categories || [];
    woodTypes = data.wood_types || [];
  } catch {
    // fallback empty
  }

  return (
    <div className="mx-auto max-w-7xl px-4 py-14 sm:px-6 lg:px-8">
      <div className="max-w-2xl">
        <p className="text-xs font-semibold uppercase tracking-[0.2em] text-wood">Collections</p>
        <h1 className="font-editorial mt-2 text-4xl font-semibold text-forest">
          Solid Wood Furniture Collections
        </h1>
        <p className="mt-3 text-sm leading-relaxed text-charcoal/75">
          Explore categories sourced and published directly from Furniture360&apos;s ERPNext item
          master. Select any collection to browse approved products and standard retail prices.
        </p>
      </div>

      {categories.length === 0 ? (
        <div className="mt-10">
          <EmptyState
            title="No published collections available"
            description="Collections appear automatically once approved items are published."
          />
        </div>
      ) : (
        <div className="mt-10 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {categories.map((cat) => (
            <Link
              key={cat.name}
              href={`/products?category=${encodeURIComponent(cat.name)}`}
              className="group flex flex-col justify-between rounded-xl border border-charcoal/10 bg-white p-6 transition-all hover:border-forest/40 hover:shadow-md"
            >
              <div>
                <span className="text-xs font-medium uppercase tracking-widest text-wood">
                  Collection
                </span>
                <h2 className="font-editorial mt-2 text-2xl font-semibold text-forest">
                  {cat.name}
                </h2>
                <p className="mt-1 text-sm text-charcoal/65">{cat.count} published products</p>
              </div>
              <div className="mt-6 inline-flex items-center gap-1.5 text-sm font-semibold text-forest group-hover:text-wood">
                Browse Collection
                <ArrowRight className="h-4 w-4" />
              </div>
            </Link>
          ))}
        </div>
      )}

      {woodTypes.length > 0 ? (
        <div className="mt-14 rounded-2xl border border-charcoal/10 bg-sand/45 p-8">
          <h2 className="font-editorial text-2xl font-semibold text-forest">Browse by Timber Species</h2>
          <div className="mt-4 flex flex-wrap gap-2.5">
            {woodTypes.map((wood) => (
              <Link
                key={wood}
                href={`/products?wood_type=${encodeURIComponent(wood)}`}
                className="rounded-full border border-forest/25 bg-white px-4 py-1.5 text-sm font-medium text-forest hover:bg-forest hover:text-ivory"
              >
                {wood}
              </Link>
            ))}
          </div>
        </div>
      ) : null}
    </div>
  );
}
