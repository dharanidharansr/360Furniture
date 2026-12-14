import { PortalShell, type PortalNavItem } from "@/components/portal/portal-shell";
import { requireRole } from "@/lib/auth";

export const dynamic = "force-dynamic";

const ADMIN_NAV: PortalNavItem[] = [
  { href: "/admin/dashboard", label: "Dashboard", icon: "dashboard" },
  { href: "/admin/orders", label: "Orders", icon: "orders" },
  { href: "/admin/customers", label: "Customers", icon: "customers" },
  { href: "/admin/dealers", label: "Dealers", icon: "dealers" },
  { href: "/admin/products", label: "Products", icon: "products" },
  { href: "/admin/telegram", label: "Telegram Monitor", icon: "telegram" },
  { href: "/admin/ai-activity", label: "AI Activity", icon: "ai" },
  { href: "/admin/support", label: "Support", icon: "support" },
  { href: "/admin/settings", label: "Settings", icon: "settings" },
];

export default async function AdminLayout({ children }: { children: React.ReactNode }) {
  const session = await requireRole(["admin"]);
  return (
    <PortalShell session={session} title="Admin Portal" navItems={ADMIN_NAV}>
      {children}
    </PortalShell>
  );
}
