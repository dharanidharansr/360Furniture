"use client";

import Image from "next/image";
import Link from "next/link";
import { useState } from "react";
import { Menu, MessageSquare, UserCheck, X } from "lucide-react";
import { Button } from "@/components/ui/button";
import { dashboardPathForRole } from "@/lib/auth-client";
import type { PortalSession } from "@/types/portal";

const NAV_LINKS = [
  { href: "/collections", label: "Collections" },
  { href: "/products", label: "Products" },
  { href: "/wholesale", label: "Wholesale" },
  { href: "/about", label: "About" },
  { href: "/contact", label: "Contact" },
];

export function PublicHeader({ session }: { session: PortalSession }) {
  const [open, setOpen] = useState(false);
  const telegramUrl = process.env.NEXT_PUBLIC_TELEGRAM_BOT_URL || "https://t.me/intelevobot";

  return (
    <header className="sticky top-0 z-40 border-b border-charcoal/10 bg-ivory/95 backdrop-blur-sm">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3.5 sm:px-6 lg:px-8">
        <Link href="/" className="flex items-center shrink-0">
          <Image
            src="/logo.png"
            alt="Furniture360 — Chennai Retail & Wholesale"
            width={160}
            height={120}
            priority
            className="h-12 w-auto object-contain mix-blend-multiply"
          />
        </Link>

        <nav className="hidden items-center gap-7 md:flex" aria-label="Public navigation">
          {NAV_LINKS.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              className="text-sm font-medium text-charcoal/85 transition-colors hover:text-forest"
            >
              {item.label}
            </Link>
          ))}
        </nav>

        <div className="hidden items-center gap-2.5 md:flex">
          <a
            href={telegramUrl}
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-1.5 rounded-lg border border-forest/20 px-3 py-2 text-xs font-medium text-forest hover:bg-sand/60"
          >
            <MessageSquare className="h-3.5 w-3.5" />
            Telegram Bot
          </a>
          {session.role !== "guest" ? (
            <Link href={dashboardPathForRole(session.role)}>
              <Button size="sm">
                <UserCheck className="h-4 w-4" />
                Portal
              </Button>
            </Link>
          ) : (
            <>
              <Link href="/login">
                <Button variant="outline" size="sm">
                  Sign In
                </Button>
              </Link>
              <Link href="/register">
                <Button size="sm">Register</Button>
              </Link>
            </>
          )}
        </div>

        <button
          type="button"
          className="rounded-lg p-2 text-charcoal hover:bg-sand md:hidden"
          onClick={() => setOpen((v) => !v)}
          aria-label="Toggle navigation menu"
        >
          {open ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </div>

      {open ? (
        <div className="border-t border-charcoal/10 bg-ivory px-4 py-4 md:hidden">
          <div className="flex flex-col gap-3">
            {NAV_LINKS.map((item) => (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setOpen(false)}
                className="rounded-lg px-3 py-2 text-sm font-medium text-charcoal hover:bg-sand"
              >
                {item.label}
              </Link>
            ))}
            <a
              href={telegramUrl}
              target="_blank"
              rel="noreferrer"
              className="rounded-lg px-3 py-2 text-sm font-medium text-forest hover:bg-sand"
            >
              AI Telegram Assistant
            </a>
            <div className="mt-2 flex gap-2">
              {session.role !== "guest" ? (
                <Link href={dashboardPathForRole(session.role)} className="w-full">
                  <Button className="w-full">Open Portal</Button>
                </Link>
              ) : (
                <>
                  <Link href="/login" className="flex-1">
                    <Button variant="outline" className="w-full">
                      Sign In
                    </Button>
                  </Link>
                  <Link href="/register" className="flex-1">
                    <Button className="w-full">Register</Button>
                  </Link>
                </>
              )}
            </div>
          </div>
        </div>
      ) : null}
    </header>
  );
}

export function PublicFooter() {
  const telegramUrl = process.env.NEXT_PUBLIC_TELEGRAM_BOT_URL || "https://t.me/intelevobot";

  return (
    <footer className="mt-auto border-t border-charcoal/10 bg-deep-green text-ivory">
      <div className="mx-auto grid max-w-7xl gap-10 px-4 py-14 sm:px-6 md:grid-cols-4 lg:px-8">
        <div className="md:col-span-2">
          <Link href="/" className="inline-block rounded-lg bg-ivory px-3 py-1.5 shadow-xs">
            <Image
              src="/logo.png"
              alt="Furniture360 — Chennai Retail & Wholesale"
              width={160}
              height={120}
              className="h-12 w-auto object-contain"
            />
          </Link>
          <p className="mt-3 max-w-md text-sm leading-relaxed text-ivory/75">
            Chennai-based retail and wholesale solid wood furniture trading company supplying
            finished solid timber furniture for residences, hospitality projects, and trade dealers.
          </p>
          <div className="mt-5">
            <a
              href={telegramUrl}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-2 rounded-lg bg-wood px-4 py-2 text-xs font-semibold text-ivory hover:bg-wood/90"
            >
              <MessageSquare className="h-4 w-4" />
              Shop via Telegram AI Assistant
            </a>
          </div>
        </div>

        <div>
          <h4 className="text-xs font-semibold uppercase tracking-widest text-sand">Catalogue</h4>
          <ul className="mt-3 space-y-2 text-sm text-ivory/80">
            <li>
              <Link href="/collections" className="hover:text-white">
                Collections
              </Link>
            </li>
            <li>
              <Link href="/products" className="hover:text-white">
                All Products
              </Link>
            </li>
            <li>
              <Link href="/wholesale" className="hover:text-white">
                Wholesale &amp; Dealers
              </Link>
            </li>
            <li>
              <Link href="/about" className="hover:text-white">
                About Us
              </Link>
            </li>
          </ul>
        </div>

        <div>
          <h4 className="text-xs font-semibold uppercase tracking-widest text-sand">Account</h4>
          <ul className="mt-3 space-y-2 text-sm text-ivory/80">
            <li>
              <Link href="/login" className="hover:text-white">
                Portal Sign In
              </Link>
            </li>
            <li>
              <Link href="/register" className="hover:text-white">
                Customer Registration
              </Link>
            </li>
            <li>
              <Link href="/register?type=dealer" className="hover:text-white">
                Dealer Registration
              </Link>
            </li>
            <li>
              <Link href="/contact" className="hover:text-white">
                Contact Chennai Desk
              </Link>
            </li>
          </ul>
        </div>
      </div>
      <div className="border-t border-white/10 px-4 py-4 text-center text-xs text-ivory/60">
        Furniture360 · Solid Wood Furniture Trading · Chennai, India · Currency INR
      </div>
    </footer>
  );
}
