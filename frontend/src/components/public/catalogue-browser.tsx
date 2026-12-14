"use client";

import { useState, useTransition } from "react";
import { useRouter } from "next/navigation";
import { Search, SlidersHorizontal, ShoppingBag } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input, Select } from "@/components/ui/input";
import { EmptyState } from "@/components/ui/states";
import { ProductCard } from "@/components/public/product-card";
import { portalAction } from "@/lib/api-client";
import type { CategorySummary, ProductSummary } from "@/types/portal";

export function CatalogueBrowser({
  initialData,
  basePath,
  productHrefPrefix,
  canOrder = false,
  isDealer = false,
  initialQuery,
}: {
  initialData: {
    items: ProductSummary[];
    total: number;
    page: number;
    total_pages: number;
    exact_match?: boolean;
    categories: CategorySummary[];
    wood_types: string[];
    price_list?: string;
  };
  basePath: string;
  productHrefPrefix: string;
  canOrder?: boolean;
  isDealer?: boolean;
  initialQuery: {
    category?: string;
    search?: string;
    wood_type?: string;
    min_price?: string;
    max_price?: string;
    sort_by?: string;
    page?: number;
  };
}) {
  const router = useRouter();
  const [isPending, startTransition] = useTransition();
  const [search, setSearch] = useState(initialQuery.search || "");
  const [category, setCategory] = useState(initialQuery.category || "");
  const [woodType, setWoodType] = useState(initialQuery.wood_type || "");
  const [priceRange, setPriceRange] = useState(
    initialQuery.min_price || initialQuery.max_price
      ? `${initialQuery.min_price || ""}-${initialQuery.max_price || ""}`
      : ""
  );
  const [sortBy, setSortBy] = useState(initialQuery.sort_by || "");
  const [addingCode, setAddingCode] = useState<string | null>(null);

  function navigateWithFilters(nextPage = 1, override?: Partial<{
    search: string;
    category: string;
    woodType: string;
    priceRange: string;
    sortBy: string;
  }>) {
    const qSearch = override?.search !== undefined ? override.search : search;
    const qCat = override?.category !== undefined ? override.category : category;
    const qWood = override?.woodType !== undefined ? override.woodType : woodType;
    const qPrice = override?.priceRange !== undefined ? override.priceRange : priceRange;
    const qSort = override?.sortBy !== undefined ? override.sortBy : sortBy;

    const params = new URLSearchParams();
    if (qSearch.trim()) params.set("search", qSearch.trim());
    if (qCat) params.set("category", qCat);
    if (qWood) params.set("wood_type", qWood);
    if (qPrice) {
      const [lo, hi] = qPrice.split("-");
      if (lo) params.set("min_price", lo);
      if (hi) params.set("max_price", hi);
    }
    if (qSort) params.set("sort_by", qSort);
    if (nextPage > 1) params.set("page", String(nextPage));
    const qs = params.toString();
    startTransition(() => {
      router.push(qs ? `${basePath}?${qs}` : basePath);
    });
  }

  async function handleQuickAdd(code: string) {
    setAddingCode(code);
    try {
      await portalAction("cart.add", { item_code: code, quantity: 1 });
      toast.success(`Added ${code} to your cart`);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Could not add item");
    } finally {
      setAddingCode(null);
    }
  }

  return (
    <div className="space-y-6">
      <form
        onSubmit={(e) => {
          e.preventDefault();
          navigateWithFilters(1);
        }}
        className="rounded-xl border border-charcoal/10 bg-white p-4 shadow-xs"
      >
        <div className="grid gap-3 md:grid-cols-12">
          <div className="relative md:col-span-4">
            <Search className="pointer-events-none absolute left-3 top-3 h-4 w-4 text-charcoal/45" />
            <Input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search name, item code, teak, sofa..."
              className="pl-9"
              aria-label="Search products"
            />
          </div>

          <div className="md:col-span-2">
            <Select
              value={category}
              onChange={(e) => {
                setCategory(e.target.value);
                navigateWithFilters(1, { category: e.target.value });
              }}
              aria-label="Filter by category"
            >
              <option value="">All Categories</option>
              {initialData.categories.map((c) => (
                <option key={c.name} value={c.name}>
                  {c.name} ({c.count})
                </option>
              ))}
            </Select>
          </div>

          <div className="md:col-span-2">
            <Select
              value={woodType}
              onChange={(e) => {
                setWoodType(e.target.value);
                navigateWithFilters(1, { woodType: e.target.value });
              }}
              aria-label="Filter by wood type"
            >
              <option value="">All Wood Types</option>
              {initialData.wood_types.map((w) => (
                <option key={w} value={w}>
                  {w}
                </option>
              ))}
            </Select>
          </div>

          <div className="md:col-span-2">
            <Select
              value={priceRange}
              onChange={(e) => {
                setPriceRange(e.target.value);
                navigateWithFilters(1, { priceRange: e.target.value });
              }}
              aria-label="Filter by price range"
            >
              <option value="">All Prices</option>
              <option value="-5000">Under ₹5,000</option>
              <option value="5000-15000">₹5,000 – ₹15,000</option>
              <option value="15000-35000">₹15,000 – ₹35,000</option>
              <option value="35000-">Above ₹35,000</option>
            </Select>
          </div>

          <div className="flex gap-2 md:col-span-2">
            <Select
              value={sortBy}
              onChange={(e) => {
                setSortBy(e.target.value);
                navigateWithFilters(1, { sortBy: e.target.value });
              }}
              aria-label="Sort products"
            >
              <option value="">Default Sort</option>
              <option value="price_asc">Price: Low to High</option>
              <option value="price_desc">Price: High to Low</option>
            </Select>
          </div>
        </div>

        <div className="mt-3 flex flex-wrap items-center justify-between gap-3 border-t border-charcoal/8 pt-3 text-xs text-charcoal/65">
          <div className="flex items-center gap-2">
            <SlidersHorizontal className="h-3.5 w-3.5 text-forest" />
            <span>
              Showing {initialData.items.length} of {initialData.total} products
              {initialData.price_list ? ` · Price List: ${initialData.price_list}` : ""}
            </span>
          </div>
          <div className="flex items-center gap-2">
            <Button
              type="button"
              variant="ghost"
              size="sm"
              onClick={() => {
                setSearch("");
                setCategory("");
                setWoodType("");
                setPriceRange("");
                setSortBy("");
                startTransition(() => router.push(basePath));
              }}
            >
              Reset
            </Button>
            <Button type="submit" size="sm" disabled={isPending}>
              {isPending ? "Updating..." : "Apply"}
            </Button>
          </div>
        </div>
      </form>

      {initialData.exact_match === false && initialData.items.length > 0 ? (
        <div className="rounded-xl border border-wood/30 bg-sand/50 px-4 py-3 text-sm text-charcoal">
          No exact match was found for your query. Showing closest matching solid wood furniture from our live catalogue.
        </div>
      ) : null}

      {initialData.items.length === 0 ? (
        <EmptyState
          title="No matching products found"
          description="Try clearing a filter or searching with another wood type or category."
          action={
            <Button variant="outline" onClick={() => router.push(basePath)}>
              Show All Products
            </Button>
          }
        />
      ) : (
        <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {initialData.items.map((item) => (
            <ProductCard
              key={item.item_code}
              product={item}
              href={`${productHrefPrefix}/${encodeURIComponent(item.item_code)}`}
              showWholesaleNote={isDealer}
              action={
                canOrder ? (
                  <Button
                    size="sm"
                    variant="secondary"
                    disabled={addingCode === item.item_code}
                    onClick={() => handleQuickAdd(item.item_code)}
                  >
                    <ShoppingBag className="h-3.5 w-3.5" />
                    {addingCode === item.item_code ? "Adding..." : "Add"}
                  </Button>
                ) : undefined
              }
            />
          ))}
        </div>
      )}

      {initialData.total_pages > 1 ? (
        <div className="flex items-center justify-between border-t border-charcoal/10 pt-4">
          <Button
            variant="outline"
            size="sm"
            disabled={initialData.page <= 1 || isPending}
            onClick={() => navigateWithFilters(initialData.page - 1)}
          >
            Previous
          </Button>
          <span className="text-sm text-charcoal/75">
            Page {initialData.page} of {initialData.total_pages}
          </span>
          <Button
            variant="outline"
            size="sm"
            disabled={initialData.page >= initialData.total_pages || isPending}
            onClick={() => navigateWithFilters(initialData.page + 1)}
          >
            Next
          </Button>
        </div>
      ) : null}
    </div>
  );
}
