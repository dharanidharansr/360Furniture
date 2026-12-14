import Link from "next/link";
import { ArrowRight, FileText, Layers, ShieldCheck, TableProperties } from "lucide-react";
import { Button } from "@/components/ui/button";

export default function WholesalePage() {
  return (
    <div className="mx-auto max-w-6xl px-4 py-14 sm:px-6 lg:px-8">
      <div className="rounded-2xl bg-forest px-8 py-12 text-ivory sm:px-12">
        <p className="text-xs font-semibold uppercase tracking-[0.2em] text-sand">
          B2B Wholesale Solutions
        </p>
        <h1 className="font-editorial mt-3 text-4xl font-semibold sm:text-5xl">
          Dedicated Wholesale Portal for Furniture Dealers &amp; Corporate Buyers
        </h1>
        <p className="mt-4 max-w-2xl text-sm leading-relaxed text-ivory/85">
          Furniture360 supplies trade partners, interior contractors, and institutional buyers with
          verified wholesale Price Lists, bulk order entry, AI Purchase Order PDF extraction, and
          real-time ERPNext order and invoice visibility.
        </p>
        <div className="mt-7 flex flex-wrap gap-3">
          <Link href="/register?type=dealer">
            <Button variant="wood" size="lg">
              Request Dealer Account
              <ArrowRight className="h-4 w-4" />
            </Button>
          </Link>
          <Link href="/login">
            <Button variant="outline" size="lg" className="border-ivory/35 text-ivory hover:bg-white/10">
              Dealer Sign In
            </Button>
          </Link>
        </div>
      </div>

      <div className="mt-12 grid gap-6 md:grid-cols-2">
        <div className="rounded-xl border border-charcoal/10 bg-white p-6">
          <TableProperties className="h-6 w-6 text-forest" />
          <h2 className="mt-3 text-lg font-semibold text-charcoal">Bulk Order Grid</h2>
          <p className="mt-2 text-sm text-charcoal/75">
            Enter multiple Item Codes and quantities in a fast editable order table with live
            wholesale rate calculations, UOM validation, and availability checks.
          </p>
        </div>

        <div className="rounded-xl border border-charcoal/10 bg-white p-6">
          <FileText className="h-6 w-6 text-forest" />
          <h2 className="mt-3 text-lg font-semibold text-charcoal">AI PDF Purchase Order Upload</h2>
          <p className="mt-2 text-sm text-charcoal/75">
            Upload your company PO PDF to extract product lines, quantities, requested rates, and
            delivery dates—then review price discrepancies and confirm directly in ERPNext.
          </p>
        </div>

        <div className="rounded-xl border border-charcoal/10 bg-white p-6">
          <Layers className="h-6 w-6 text-forest" />
          <h2 className="mt-3 text-lg font-semibold text-charcoal">Assigned Wholesale Price Lists</h2>
          <p className="mt-2 text-sm text-charcoal/75">
            Once verified by Furniture360 staff, your dealer account automatically uses your
            assigned ERPNext selling Price List, pricing rules, and approved credit limit.
          </p>
        </div>

        <div className="rounded-xl border border-charcoal/10 bg-white p-6">
          <ShieldCheck className="h-6 w-6 text-forest" />
          <h2 className="mt-3 text-lg font-semibold text-charcoal">Employee-Verified Onboarding</h2>
          <p className="mt-2 text-sm text-charcoal/75">
            Every dealer registration request goes through Furniture360 staff verification before
            wholesale pricing and B2B ordering permissions are activated.
          </p>
        </div>
      </div>
    </div>
  );
}
