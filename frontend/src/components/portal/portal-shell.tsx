"use client";

import Image from "next/image";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useState } from "react";
import {
  Activity,
  Bot,
  Boxes,
  Building2,
  ChevronRight,
  CreditCard,
  FileSpreadsheet,
  FileText,
  Headphones,
  LayoutDashboard,
  LogOut,
  Menu,
  Package,
  Settings,
  ShoppingBag,
  ShoppingCart,
  Store,
  TableProperties,
  User,
  Users,
  X,
} from "lucide-react";
import { toast } from "sonner";
import { cn } from "@/lib/format";
import type { PortalSession } from "@/types/portal";

export type NavIconKey =
  | "dashboard"
  | "products"
  | "cart"
  | "orders"
  | "invoices"
  | "support"
  | "profile"
  | "bulk"
  | "upload"
  | "outstanding"
  | "customers"
  | "dealers"
  | "telegram"
  | "ai"
  | "settings";

const ICONS: Record<NavIconKey, React.ComponentType<{ className?: string }>> = {
  dashboard: LayoutDashboard,
  products: Package,
  cart: ShoppingCart,
  orders: ShoppingBag,
  invoices: FileText,
  support: Headphones,
  profile: User,
  bulk: TableProperties,
  upload: FileSpreadsheet,
  outstanding: CreditCard,
  customers: Users,
  dealers: Building2,
  telegram: Bot,
  ai: Activity,
  settings: Settings,
};

export interface PortalNavItem {
  href: string;
  label: string;
  icon: NavIconKey;
}

export function PortalShell({
  session,
  title,
  navItems,
  children,
}: {
  session: PortalSession;
  title: string;
  navItems: PortalNavItem[];
  children: React.ReactNode;
}) {
  const pathname = usePathname();
  const router = useRouter();
  const [mobileOpen, setMobileOpen] = useState(false);

  async function handleLogout() {
    await fetch("/api/auth/logout", { method: "POST" });
    toast.success("Signed out");
    router.push("/login");
    router.refresh();
  }

  const activeItem = navItems.find((item) => pathname === item.href || pathname.startsWith(item.href + "/"));

  const sidebarContent = (
    <div className="flex h-full flex-col bg-deep-green text-ivory">
      <div className="border-b border-white/10 px-5 py-4">
        <Link href="/" className="inline-block rounded-lg bg-ivory px-3 py-1.5 shadow-xs">
          <Image
            src="/logo.png"
            alt="Furniture360 — Chennai Retail & Wholesale"
            width={160}
            height={120}
            priority
            className="h-11 w-auto object-contain"
          />
        </Link>
        <p className="mt-2 text-[11px] font-medium uppercase tracking-wider text-sand/85">{title}</p>
      </div>

      <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-4" aria-label={`${title} navigation`}>
        {navItems.map((item) => {
          const Icon = ICONS[item.icon];
          const active = pathname === item.href || pathname.startsWith(item.href + "/");
          return (
            <Link
              key={item.href}
              href={item.href}
              onClick={() => setMobileOpen(false)}
              className={cn(
                "flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors",
                active
                  ? "bg-forest text-white shadow-xs"
                  : "text-ivory/80 hover:bg-white/8 hover:text-white"
              )}
            >
              <Icon className="h-4 w-4 shrink-0 text-sand" />
              <span>{item.label}</span>
            </Link>
          );
        })}
      </nav>

      <div className="border-t border-white/10 p-4 text-xs">
        <p className="truncate font-semibold text-ivory">{session.customer_name || session.full_name || session.user}</p>
        <p className="mt-0.5 truncate text-ivory/60">{session.user}</p>
        <div className="mt-3 flex items-center justify-between gap-2">
          <Link
            href="/"
            className="inline-flex items-center gap-1 rounded-md px-2 py-1 text-ivory/75 hover:bg-white/10 hover:text-white"
          >
            <Store className="h-3.5 w-3.5" />
            Storefront
          </Link>
          <button
            type="button"
            onClick={handleLogout}
            className="inline-flex items-center gap-1 rounded-md px-2 py-1 text-ivory/75 hover:bg-red-500/20 hover:text-white"
          >
            <LogOut className="h-3.5 w-3.5" />
            Logout
          </button>
        </div>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-ivory text-charcoal">
      <aside className="hidden w-64 shrink-0 lg:block">{sidebarContent}</aside>

      {mobileOpen ? (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="w-64">{sidebarContent}</div>
          <button
            type="button"
            aria-label="Close menu"
            className="flex-1 bg-charcoal/45"
            onClick={() => setMobileOpen(false)}
          />
        </div>
      ) : null}

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex items-center justify-between border-b border-charcoal/10 bg-white/90 px-4 py-3 backdrop-blur-sm sm:px-6">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileOpen((v) => !v)}
              className="rounded-lg p-1.5 text-charcoal hover:bg-sand lg:hidden"
              aria-label="Open menu"
            >
              {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </button>
            <div className="flex items-center gap-1.5 text-xs text-charcoal/65">
              <Boxes className="h-3.5 w-3.5 text-forest" />
              <span>{title}</span>
              {activeItem ? (
                <>
                  <ChevronRight className="h-3.5 w-3.5" />
                  <span className="font-semibold text-charcoal">{activeItem.label}</span>
                </>
              ) : null}
            </div>
          </div>
          <div className="flex items-center gap-3 text-xs">
            <span className="hidden rounded-full bg-sand px-2.5 py-1 font-medium text-forest sm:inline-block">
              {session.customer_name || session.full_name}
            </span>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8">{children}</main>
      </div>
    </div>
  );
}
