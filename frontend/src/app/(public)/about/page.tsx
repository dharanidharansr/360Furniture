import Link from "next/link";
import { ArrowRight, Building2, CheckCircle2, Layers } from "lucide-react";
import { Button } from "@/components/ui/button";
import { frappeMethod } from "@/lib/frappe";
import type { CategorySummary } from "@/types/portal";

export const revalidate = 120;

export default async function AboutPage() {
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
    // ignore
  }

  return (
    <div className="mx-auto max-w-6xl px-4 py-14 sm:px-6 lg:px-8">
      <div className="grid items-center gap-10 lg:grid-cols-12">
        <div className="lg:col-span-7">
          <p className="text-xs font-semibold uppercase tracking-[0.2em] text-wood">About Furniture360</p>
          <h1 className="font-editorial mt-3 text-4xl font-semibold text-forest sm:text-5xl">
            Solid Wood Trading from Chennai, Built for Retail &amp; Trade
          </h1>
          <p className="mt-5 text-base leading-relaxed text-charcoal/80">
            Furniture360 is a Chennai-based solid wood furniture trading company serving retail
            homeowners, hospitality buyers, corporate offices, and wholesale trade dealers across
            India. We partner with established furniture suppliers to source finished solid wood
            furniture and maintain transparent pricing, order tracking, and invoicing through
            ERPNext.
          </p>
          <p className="mt-4 text-sm leading-relaxed text-charcoal/75">
            As a dedicated trading enterprise, we focus on curated sourcing, reliable supply
            coordination, and multi-channel ordering—connecting our web portals and AI-assisted
            Telegram storefront directly to one ERPNext source of truth.
          </p>
          <div className="mt-7 flex flex-wrap gap-3">
            <Link href="/products">
              <Button>
                Browse Approved Products
                <ArrowRight className="h-4 w-4" />
              </Button>
            </Link>
            <Link href="/wholesale">
              <Button variant="outline">Dealer Partnerships</Button>
            </Link>
          </div>
        </div>
        <div className="overflow-hidden rounded-2xl border border-charcoal/10 lg:col-span-5">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src="/images/editorial-woodcraft.jpg"
            alt="Editorial solid wood furniture study"
            className="h-full w-full object-cover"
          />
        </div>
      </div>

      <div className="mt-14 grid gap-6 md:grid-cols-3">
        <div className="rounded-xl border border-charcoal/10 bg-white p-6">
          <Layers className="h-6 w-6 text-forest" />
          <h2 className="mt-3 text-base font-semibold text-charcoal">Timber Varieties</h2>
          <p className="mt-2 text-sm text-charcoal/75">
            {woodTypes.length
              ? `Active catalogue species include ${woodTypes.join(", ")}.`
              : "Curated solid wood finishes across dining, bedroom, living, and office furniture."}
          </p>
        </div>
        <div className="rounded-xl border border-charcoal/10 bg-white p-6">
          <Building2 className="h-6 w-6 text-forest" />
          <h2 className="mt-3 text-base font-semibold text-charcoal">
            {categories.length || "Multiple"} Product Categories
          </h2>
          <p className="mt-2 text-sm text-charcoal/75">
            From dining sets and solid wood cots to wardrobes, bookshelves, sofas, and office desks.
          </p>
        </div>
        <div className="rounded-xl border border-charcoal/10 bg-white p-6">
          <CheckCircle2 className="h-6 w-6 text-forest" />
          <h2 className="mt-3 text-base font-semibold text-charcoal">Sales-Verified Orders</h2>
          <p className="mt-2 text-sm text-charcoal/75">
            Every portal and Telegram order enters ERPNext as a draft Sales Order for staff stock,
            tax, and delivery schedule confirmation.
          </p>
        </div>
      </div>
    </div>
  );
}
