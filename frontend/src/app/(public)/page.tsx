import Link from "next/link";
import { ArrowRight, Building2, MessageSquare, ShieldCheck, Trees } from "lucide-react";
import { Button } from "@/components/ui/button";
import { MotionReveal } from "@/components/public/motion-reveal";
import { ProductCard } from "@/components/public/product-card";
import { frappeMethod } from "@/lib/frappe";
import type { CategorySummary, ProductSummary } from "@/types/portal";

export const revalidate = 60;

export default async function HomePage() {
  const telegramUrl = process.env.NEXT_PUBLIC_TELEGRAM_BOT_URL || "https://t.me/intelevobot";

  let featured: ProductSummary[] = [];
  let categories: CategorySummary[] = [];
  let woodTypes: string[] = [];

  try {
    const data = await frappeMethod<{
      items: ProductSummary[];
      categories: CategorySummary[];
      wood_types: string[];
    }>(
      "furniture360.api.portal_products.public_catalogue",
      { featured_only: 1, page: 1, page_size: 6 },
      { httpMethod: "GET", guest: true }
    );
    featured = data.items || [];
    categories = data.categories || [];
    woodTypes = data.wood_types || [];
  } catch {
    // Render graceful fallback if ERPNext is temporarily restarting
  }

  return (
    <div>
      {/* Hero */}
      <section className="relative overflow-hidden border-b border-charcoal/10 bg-forest text-ivory">
        <div className="mx-auto grid max-w-7xl items-center gap-10 px-4 py-16 sm:px-6 lg:grid-cols-12 lg:px-8 lg:py-22">
          <MotionReveal className="lg:col-span-6">
            <p className="text-xs font-semibold uppercase tracking-[0.22em] text-sand">
              Chennai · Retail &amp; Wholesale Solid Wood Trading
            </p>
            <h1 className="font-editorial mt-4 text-4xl font-semibold leading-tight text-ivory sm:text-5xl lg:text-6xl">
              Timeless Wood. Thoughtful Living.
            </h1>
            <p className="mt-5 max-w-xl text-base leading-relaxed text-ivory/85">
              Furniture360 is a Chennai-based retail and wholesale solid wood furniture trading
              company. We source and supply finished solid timber pieces—crafted in teak, rosewood,
              sheesham, mango wood, rubberwood, and acacia—for homes, villas, hospitality spaces,
              and trade dealers.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link href="/products">
                <Button variant="wood" size="lg">
                  Explore Catalogue
                  <ArrowRight className="h-4 w-4" />
                </Button>
              </Link>
              <Link href="/wholesale">
                <Button
                  variant="outline"
                  size="lg"
                  className="border-ivory/35 text-ivory hover:bg-white/10"
                >
                  Wholesale &amp; Dealers
                </Button>
              </Link>
              <a href={telegramUrl} target="_blank" rel="noreferrer">
                <Button
                  variant="ghost"
                  size="lg"
                  className="text-sand hover:bg-white/10 hover:text-white"
                >
                  <MessageSquare className="h-4 w-4" />
                  Telegram Assistant
                </Button>
              </a>
            </div>
          </MotionReveal>

          <MotionReveal delay={0.1} className="lg:col-span-6">
            <div className="relative overflow-hidden rounded-2xl border border-white/15 bg-deep-green shadow-2xl">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src="/images/editorial-living.jpg"
                alt="Editorial living and dining space showcasing solid teak furniture in warm daylight"
                className="aspect-[4/3] w-full object-cover"
              />
              <div className="border-t border-white/10 bg-deep-green/90 px-4 py-2.5 text-xs text-ivory/80">
                Editorial showroom ambiance · Live product catalogue &amp; INR pricing powered by ERPNext
              </div>
            </div>
          </MotionReveal>
        </div>
      </section>

      {/* Value Pillars */}
      <section className="border-b border-charcoal/10 bg-sand/40 py-12">
        <div className="mx-auto grid max-w-7xl gap-6 px-4 sm:px-6 md:grid-cols-3 lg:px-8">
          <div className="rounded-xl border border-charcoal/10 bg-ivory p-6">
            <Trees className="h-6 w-6 text-forest" />
            <h2 className="mt-3 text-base font-semibold text-charcoal">Curated Solid Timber</h2>
            <p className="mt-1.5 text-sm text-charcoal/75">
              Finished furniture sourced across{" "}
              {woodTypes.length ? woodTypes.join(", ") : "Teak, Rosewood, Sheesham & Acacia"} for
              residential and commercial interiors.
            </p>
          </div>
          <div className="rounded-xl border border-charcoal/10 bg-ivory p-6">
            <Building2 className="h-6 w-6 text-forest" />
            <h2 className="mt-3 text-base font-semibold text-charcoal">Retail &amp; B2B Wholesale</h2>
            <p className="mt-1.5 text-sm text-charcoal/75">
              Dedicated customer portal for retail buyers and verified dealer workspace with
              wholesale price lists, bulk entry, and Purchase Order PDF upload.
            </p>
          </div>
          <div className="rounded-xl border border-charcoal/10 bg-ivory p-6">
            <ShieldCheck className="h-6 w-6 text-forest" />
            <h2 className="mt-3 text-base font-semibold text-charcoal">Live ERPNext Integration</h2>
            <p className="mt-1.5 text-sm text-charcoal/75">
              Every order request, price calculation, invoice PDF, and delivery status connects
              directly to Furniture360&apos;s live ERPNext operations.
            </p>
          </div>
        </div>
      </section>

      {/* Categories */}
      <section className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.2em] text-wood">Collections</p>
            <h2 className="font-editorial mt-2 text-3xl font-semibold text-forest sm:text-4xl">
              Browse by Furniture Category
            </h2>
          </div>
          <Link
            href="/collections"
            className="inline-flex items-center gap-1.5 text-sm font-semibold text-forest hover:text-wood"
          >
            All Collections
            <ArrowRight className="h-4 w-4" />
          </Link>
        </div>

        {categories.length > 0 ? (
          <div className="mt-8 grid gap-4 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-5">
            {categories.map((cat) => (
              <Link
                key={cat.name}
                href={`/products?category=${encodeURIComponent(cat.name)}`}
                className="group rounded-xl border border-charcoal/10 bg-white p-5 transition-all hover:border-forest/40 hover:shadow-sm"
              >
                <p className="text-sm font-semibold text-charcoal group-hover:text-forest">
                  {cat.name}
                </p>
                <p className="mt-1 text-xs text-charcoal/60">{cat.count} published items</p>
              </Link>
            ))}
          </div>
        ) : (
          <p className="mt-6 text-sm text-charcoal/70">
            Categories are loaded live from ERPNext when published products are active.
          </p>
        )}
      </section>

      {/* Featured Published Products */}
      <section className="border-y border-charcoal/10 bg-white/60 py-16">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="flex flex-wrap items-end justify-between gap-4">
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.2em] text-wood">
                Approved Catalogue
              </p>
              <h2 className="font-editorial mt-2 text-3xl font-semibold text-forest sm:text-4xl">
                Featured Solid Wood Pieces
              </h2>
            </div>
            <Link
              href="/products"
              className="inline-flex items-center gap-1.5 text-sm font-semibold text-forest hover:text-wood"
            >
              View Full Catalogue
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>

          <div className="mt-8 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {featured.map((product) => (
              <ProductCard
                key={product.item_code}
                product={product}
                href={`/products/${encodeURIComponent(product.item_code)}`}
              />
            ))}
          </div>
        </div>
      </section>

      {/* AI Telegram Assistant & Editorial Trading Story */}
      <section className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
        <div className="grid items-center gap-10 overflow-hidden rounded-2xl border border-charcoal/10 bg-deep-green text-ivory lg:grid-cols-12">
          <div className="p-8 sm:p-12 lg:col-span-7">
            <p className="text-xs font-semibold uppercase tracking-[0.2em] text-sand">
              Conversational Commerce
            </p>
            <h2 className="font-editorial mt-3 text-3xl font-semibold text-ivory sm:text-4xl">
              Order &amp; Track Directly on Telegram
            </h2>
            <p className="mt-4 text-sm leading-relaxed text-ivory/80">
              Prefer messaging? Furniture360&apos;s Gemini-powered Telegram shopping assistant lets
              verified retail and wholesale buyers browse categories with native buttons, enquire in
              English, Tamil, or Tanglish, upload PDF Purchase Orders, download invoice PDFs, and
              manage carts seamlessly alongside this web portal.
            </p>
            <div className="mt-6 flex flex-wrap gap-3">
              <a href={telegramUrl} target="_blank" rel="noreferrer">
                <Button variant="wood">
                  <MessageSquare className="h-4 w-4" />
                  Open Furniture360 Telegram Bot
                </Button>
              </a>
              <Link href="/register">
                <Button variant="outline" className="border-ivory/35 text-ivory hover:bg-white/10">
                  Create Portal Account
                </Button>
              </Link>
            </div>
          </div>
          <div className="lg:col-span-5">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src="/images/editorial-woodcraft.jpg"
              alt="Editorial solid wood furniture craftsmanship detail"
              className="h-full min-h-[280px] w-full object-cover"
            />
          </div>
        </div>
      </section>
    </div>
  );
}
