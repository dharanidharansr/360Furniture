import type { PortalRole } from "@/types/portal";

export function dashboardPathForRole(role: PortalRole): string {
  if (role === "admin") return "/admin/dashboard";
  if (role === "dealer") return "/dealer/dashboard";
  if (role === "customer") return "/customer/dashboard";
  return "/login";
}
