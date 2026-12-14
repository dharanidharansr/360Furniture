import { PortalShell, type PortalNavItem } from "@/components/portal/portal-shell";
import { requireRole } from "@/lib/auth";

export const dynamic = "force-dynamic";

const DEALER_NAV: PortalNavItem[] = [
  { href: "/dealer/dashboard", label: "Dashboard", icon: "dashboard" },
  { href: "/dealer/catalogue", label: "Wholesale Catalogue", icon: "products" },
  { href: "/dealer/bulk-order", label: "Bulk Order Entry", icon: "bulk" },
  { href: "/dealer/upload-po", label: "AI PO Upload", icon: "upload" },
  { href: "/dealer/cart", label: "Order Cart", icon: "cart" },
  { href: "/dealer/orders", label: "Orders & Tracking", icon: "orders" },
  { href: "/dealer/invoices", label: "Invoices", icon: "invoices" },
  { href: "/dealer/outstanding", label: "Outstanding & Credit", icon: "outstanding" },
  { href: "/dealer/support", label: "Support", icon: "support" },
  { href: "/dealer/profile", label: "Dealer Account", icon: "profile" },
];

export default async function DealerLayout({ children }: { children: React.ReactNode }) {
  const session = await requireRole(["dealer"]);
  return (
    <PortalShell session={session} title="Dealer Portal" navItems={DEALER_NAV}>
      {children}
    </PortalShell>
  );
}
