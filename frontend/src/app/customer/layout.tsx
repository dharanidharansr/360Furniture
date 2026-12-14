import { PortalShell, type PortalNavItem } from "@/components/portal/portal-shell";
import { requireRole } from "@/lib/auth";

export const dynamic = "force-dynamic";

const CUSTOMER_NAV: PortalNavItem[] = [
  { href: "/customer/dashboard", label: "Dashboard", icon: "dashboard" },
  { href: "/customer/products", label: "Catalogue", icon: "products" },
  { href: "/customer/cart", label: "My Cart", icon: "cart" },
  { href: "/customer/orders", label: "My Orders", icon: "orders" },
  { href: "/customer/invoices", label: "Invoices", icon: "invoices" },
  { href: "/customer/support", label: "Support", icon: "support" },
  { href: "/customer/profile", label: "My Account", icon: "profile" },
];

export default async function CustomerLayout({ children }: { children: React.ReactNode }) {
  const session = await requireRole(["customer"]);
  return (
    <PortalShell session={session} title="Customer Portal" navItems={CUSTOMER_NAV}>
      {children}
    </PortalShell>
  );
}
