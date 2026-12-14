import Link from "next/link";
import { MapPin, MessageSquare, ShieldCheck } from "lucide-react";
import { Button } from "@/components/ui/button";

export default function ContactPage() {
  const telegramUrl = process.env.NEXT_PUBLIC_TELEGRAM_BOT_URL || "https://t.me/intelevobot";

  return (
    <div className="mx-auto max-w-5xl px-4 py-14 sm:px-6 lg:px-8">
      <div className="max-w-2xl">
        <p className="text-xs font-semibold uppercase tracking-[0.2em] text-wood">Contact</p>
        <h1 className="font-editorial mt-2 text-4xl font-semibold text-forest">
          Connect with Furniture360
        </h1>
        <p className="mt-3 text-sm leading-relaxed text-charcoal/75">
          Operating from Chennai, India for retail and wholesale solid wood furniture orders.
          Verified customers and trade partners can submit support, delivery, billing, or
          wholesale enquiries directly through the portal or Telegram assistant.
        </p>
      </div>

      <div className="mt-10 grid gap-6 md:grid-cols-3">
        <div className="rounded-xl border border-charcoal/10 bg-white p-6">
          <MapPin className="h-6 w-6 text-forest" />
          <h2 className="mt-3 text-base font-semibold text-charcoal">Trading Location</h2>
          <p className="mt-2 text-sm text-charcoal/75">Chennai, Tamil Nadu, India</p>
          <p className="mt-1 text-xs text-charcoal/55">Retail &amp; Wholesale Solid Wood Trading</p>
        </div>

        <div className="rounded-xl border border-charcoal/10 bg-white p-6">
          <MessageSquare className="h-6 w-6 text-forest" />
          <h2 className="mt-3 text-base font-semibold text-charcoal">Telegram Commerce Desk</h2>
          <p className="mt-2 text-sm text-charcoal/75">
            Enquire about products, check prices, or send `/start` to obtain your Telegram ID for
            account linking.
          </p>
          <a href={telegramUrl} target="_blank" rel="noreferrer" className="mt-4 inline-block">
            <Button size="sm" variant="outline">
              Open Telegram Bot
            </Button>
          </a>
        </div>

        <div className="rounded-xl border border-charcoal/10 bg-white p-6">
          <ShieldCheck className="h-6 w-6 text-forest" />
          <h2 className="mt-3 text-base font-semibold text-charcoal">Portal Support Desk</h2>
          <p className="mt-2 text-sm text-charcoal/75">
            Signed-in retail customers and dealers can log tracked support tickets linked directly
            to Sales Orders or Invoices.
          </p>
          <Link href="/login" className="mt-4 inline-block">
            <Button size="sm">Sign In to Support</Button>
          </Link>
        </div>
      </div>
    </div>
  );
}
