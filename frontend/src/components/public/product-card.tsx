import Link from "next/link";
import { ArrowRight, Package } from "lucide-react";
import { Badge, statusTone } from "@/components/ui/badge";
import { availabilityText, erpImageUrl, formatINR } from "@/lib/format";
import type { ProductSummary } from "@/types/portal";

export function ProductCard({
  product,
  href,
  action,
  showWholesaleNote = false,
}: {
  product: ProductSummary;
  href: string;
  action?: React.ReactNode;
  showWholesaleNote?: boolean;
}) {
  const imgUrl = erpImageUrl(product.image);

  return (
    <article className="group flex flex-col overflow-hidden rounded-xl border border-charcoal/10 bg-white transition-shadow hover:shadow-md">
      <Link href={href} className="relative flex aspect-[4/3] items-center justify-center overflow-hidden bg-sand/45">
        {imgUrl ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={imgUrl}
            alt={product.item_name}
            className="h-full w-full object-cover transition-transform duration-300 group-hover:scale-103"
          />
        ) : (
          <div className="flex flex-col items-center gap-2 px-6 text-center text-forest/65">
            <Package className="h-10 w-10 stroke-[1.4]" />
            <span className="text-xs font-medium uppercase tracking-widest">
              {product.item_group}
            </span>
            <span className="font-mono text-[11px] text-charcoal/55">{product.item_code}</span>
          </div>
        )}
        {product.featured ? (
          <span className="absolute left-3 top-3 rounded-full bg-forest px-2.5 py-0.5 text-[11px] font-medium text-ivory">
            Featured
          </span>
        ) : null}
      </Link>

      <div className="flex flex-1 flex-col p-5">
        <div className="flex items-center justify-between gap-2 text-xs text-charcoal/60">
          <span>{product.item_group}</span>
          <span className="font-mono">{product.item_code}</span>
        </div>

        <Link href={href} className="mt-1.5 line-clamp-2 text-base font-semibold text-charcoal group-hover:text-forest">
          {product.item_name}
        </Link>

        {product.description ? (
          <p className="mt-2 line-clamp-2 text-xs leading-relaxed text-charcoal/70">
            {product.description}
          </p>
        ) : null}

        <div className="mt-auto pt-4">
          <div className="space-y-2">
            <div>
              {product.price_available && product.rate != null ? (
                <p className="whitespace-nowrap text-lg font-bold text-forest">
                  {formatINR(product.rate, product.currency)}
                  <span className="ml-1 text-xs font-normal text-charcoal/60">/ {product.uom}</span>
                </p>
              ) : (
                <p className="text-sm font-medium text-charcoal/65">Price on request</p>
              )}
              {showWholesaleNote ? (
                <span className="block text-[11px] text-wood">Dealer price list applied</span>
              ) : null}
            </div>
            <div>
              <Badge tone={statusTone(product.availability)}>
                {availabilityText(product.availability)}
              </Badge>
            </div>
          </div>

          <div className="mt-4 flex items-center justify-between gap-2 border-t border-charcoal/8 pt-3">
            <Link
              href={href}
              className="inline-flex items-center gap-1 text-xs font-semibold text-forest hover:text-wood"
            >
              View Details
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
            {action}
          </div>
        </div>
      </div>
    </article>
  );
}
