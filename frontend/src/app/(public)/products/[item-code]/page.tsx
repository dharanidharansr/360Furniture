import Link from "next/link";
import { notFound } from "next/navigation";
import { ArrowLeft, MessageSquare, Package, ShoppingBag } from "lucide-react";
import { Badge, statusTone } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { ProductCard } from "@/components/public/product-card";
import { availabilityText, erpImageUrl, formatINR } from "@/lib/format";
import { frappeMethod } from "@/lib/frappe";
import type { ProductDetail, ProductSummary } from "@/types/portal";

export const dynamic = "force-dynamic";

export default async function PublicProductDetailPage({
  params,
}: {
  params: Promise<{ "item-code": string }>;
}) {
  const rawParams = await params;
  const itemCode = decodeURIComponent(rawParams["item-code"]);
  const telegramUrl = process.env.NEXT_PUBLIC_TELEGRAM_BOT_URL || "https://t.me/intelevobot";

  let data: { product: ProductDetail; related: ProductSummary[] } | null = null;
  try {
    data = await frappeMethod(
      "furniture360.api.portal_products.public_product",
      { item_code: itemCode },
      { httpMethod: "GET", guest: true }
    );
  } catch {
    notFound();
  }

  if (!data?.product) notFound();
  const { product, related } = data;
  const imgUrl = erpImageUrl(product.image);

  return (
    <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8">
      <Link
        href="/products"
        className="inline-flex items-center gap-1.5 text-sm font-medium text-forest hover:text-wood"
      >
        <ArrowLeft className="h-4 w-4" />
        Back to Catalogue
      </Link>

      <div className="mt-6 grid gap-10 lg:grid-cols-12">
        <div className="lg:col-span-6">
          <div className="flex aspect-[4/3] items-center justify-center overflow-hidden rounded-2xl border border-charcoal/10 bg-sand/40">
            {imgUrl ? (
              // eslint-disable-next-line @next/next/no-img-element
              <img
                src={imgUrl}
                alt={product.item_name}
                className="h-full w-full object-cover"
              />
            ) : (
              <div className="flex flex-col items-center gap-3 text-forest/65">
                <Package className="h-14 w-14 stroke-[1.3]" />
                <span className="font-mono text-sm">{product.item_code}</span>
              </div>
            )}
          </div>
        </div>

        <div className="flex flex-col lg:col-span-6">
          <div className="flex flex-wrap items-center gap-2 text-xs text-charcoal/65">
            <span className="rounded-full bg-sand px-3 py-1 font-medium text-charcoal">
              {product.item_group}
            </span>
            <span className="font-mono">{product.item_code}</span>
          </div>

          <h1 className="font-editorial mt-4 text-3xl font-semibold text-forest sm:text-4xl">
            {product.item_name}
          </h1>

          <div className="mt-4 flex flex-wrap items-center gap-4">
            {product.price_available && product.rate != null ? (
              <p className="text-2xl font-bold text-forest">
                {formatINR(product.rate, product.currency)}
                <span className="ml-1.5 text-sm font-normal text-charcoal/60">
                  per {product.uom}
                </span>
              </p>
            ) : (
              <p className="text-base font-medium text-charcoal/70">Price confirmed on enquiry</p>
            )}
            <Badge tone={statusTone(product.availability)}>
              {availabilityText(product.availability, product.available_qty)}
            </Badge>
          </div>

          <div className="mt-6 rounded-xl border border-charcoal/10 bg-white p-5">
            <h2 className="text-xs font-semibold uppercase tracking-widest text-charcoal/60">
              Product Details
            </h2>
            <p className="mt-2 text-sm leading-relaxed text-charcoal/85">
              {product.description || "Solid wood furniture item."}
            </p>
            <dl className="mt-4 grid grid-cols-2 gap-3 border-t border-charcoal/8 pt-4 text-xs">
              <div>
                <dt className="text-charcoal/60">Item Code</dt>
                <dd className="mt-0.5 font-mono font-semibold text-charcoal">{product.item_code}</dd>
              </div>
              <div>
                <dt className="text-charcoal/60">Unit of Measure</dt>
                <dd className="mt-0.5 font-semibold text-charcoal">{product.supported_uoms.join(", ")}</dd>
              </div>
            </dl>
          </div>

          <div className="mt-6 flex flex-wrap gap-3">
            <Link href="/login">
              <Button size="lg">
                <ShoppingBag className="h-4 w-4" />
                Sign In to Order
              </Button>
            </Link>
            <a href={telegramUrl} target="_blank" rel="noreferrer">
              <Button variant="outline" size="lg">
                <MessageSquare className="h-4 w-4" />
                Enquire on Telegram
              </Button>
            </a>
          </div>
          <p className="mt-3 text-xs text-charcoal/60">
            Trade dealer? <Link href="/register?type=dealer" className="font-medium text-forest underline">Request wholesale portal access</Link> for B2B pricing and bulk ordering.
          </p>
        </div>
      </div>

      {related.length > 0 ? (
        <section className="mt-16 border-t border-charcoal/10 pt-12">
          <h2 className="font-editorial text-2xl font-semibold text-forest">
            More from {product.item_group}
          </h2>
          <div className="mt-6 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
            {related.map((rel) => (
              <ProductCard
                key={rel.item_code}
                product={rel}
                href={`/products/${encodeURIComponent(rel.item_code)}`}
              />
            ))}
          </div>
        </section>
      ) : null}
    </div>
  );
}
