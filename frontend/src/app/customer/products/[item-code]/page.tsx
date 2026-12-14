import Link from "next/link";
import { notFound } from "next/navigation";
import { ArrowLeft, Package } from "lucide-react";
import { Badge, statusTone } from "@/components/ui/badge";
import { ProductDetailActions } from "@/components/portal/product-detail-actions";
import { ProductCard } from "@/components/public/product-card";
import { availabilityText, erpImageUrl, formatINR } from "@/lib/format";
import { frappeMethod, getSessionSid } from "@/lib/frappe";
import type { ProductDetail, ProductSummary } from "@/types/portal";

export const dynamic = "force-dynamic";

export default async function CustomerProductDetailPage({
  params,
}: {
  params: Promise<{ "item-code": string }>;
}) {
  const sid = await getSessionSid();
  const { "item-code": rawCode } = await params;
  const itemCode = decodeURIComponent(rawCode);

  let data: { product: ProductDetail; related: ProductSummary[] } | null = null;
  try {
    data = await frappeMethod(
      "furniture360.api.portal_products.portal_product",
      { item_code: itemCode },
      { httpMethod: "GET", sid }
    );
  } catch {
    notFound();
  }
  if (!data?.product) notFound();
  const { product, related } = data;
  const imgUrl = erpImageUrl(product.image);

  return (
    <div className="space-y-8">
      <Link href="/customer/products" className="inline-flex items-center gap-1.5 text-sm font-medium text-forest hover:underline">
        <ArrowLeft className="h-4 w-4" />
        Back to Catalogue
      </Link>

      <div className="grid gap-8 lg:grid-cols-12">
        <div className="flex aspect-[4/3] items-center justify-center overflow-hidden rounded-2xl border border-charcoal/10 bg-sand/40 lg:col-span-5">
          {imgUrl ? (
            // eslint-disable-next-line @next/next/no-img-element
            <img src={imgUrl} alt={product.item_name} className="h-full w-full object-cover" />
          ) : (
            <div className="flex flex-col items-center gap-2 text-forest/65">
              <Package className="h-12 w-12" />
              <span className="font-mono text-xs">{product.item_code}</span>
            </div>
          )}
        </div>

        <div className="space-y-4 lg:col-span-7">
          <div className="flex items-center gap-2 text-xs text-charcoal/65">
            <span>{product.item_group}</span>
            <span>·</span>
            <span className="font-mono">{product.item_code}</span>
          </div>
          <h1 className="font-editorial text-3xl font-semibold text-forest">{product.item_name}</h1>
          <div className="flex flex-wrap items-center gap-3">
            {product.rate != null ? (
              <p className="text-2xl font-bold text-forest">
                {formatINR(product.rate, product.currency)}
                <span className="ml-1 text-sm font-normal text-charcoal/60">/ {product.uom}</span>
              </p>
            ) : null}
            <Badge tone={statusTone(product.availability)}>
              {availabilityText(product.availability, product.available_qty)}
            </Badge>
          </div>
          <p className="text-sm leading-relaxed text-charcoal/80">{product.description}</p>
          <ProductDetailActions product={product} cartHref="/customer/cart" />
        </div>
      </div>

      {related.length > 0 ? (
        <section className="border-t border-charcoal/10 pt-8">
          <h2 className="font-editorial mb-4 text-2xl font-semibold text-forest">Related Furniture</h2>
          <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
            {related.map((r) => (
              <ProductCard
                key={r.item_code}
                product={r}
                href={`/customer/products/${encodeURIComponent(r.item_code)}`}
              />
            ))}
          </div>
        </section>
      ) : null}
    </div>
  );
}
