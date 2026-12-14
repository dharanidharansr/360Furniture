import { redirect } from "next/navigation";
import { frappeMethod, getSessionSid } from "@/lib/frappe";
import type { PortalRole, PortalSession } from "@/types/portal";

export function dashboardPathForRole(role: PortalRole): string {
  if (role === "admin") return "/admin/dashboard";
  if (role === "dealer") return "/dealer/dashboard";
  if (role === "customer") return "/customer/dashboard";
  return "/login";
}

export async function getCurrentSession(): Promise<PortalSession> {
  const sid = await getSessionSid();
  if (!sid) {
    return { role: "guest", user: "Guest", customer: null };
  }
  try {
    return await frappeMethod<PortalSession>("furniture360.api.portal_auth.me", undefined, {
      httpMethod: "GET",
      sid,
    });
  } catch {
    return { role: "guest", user: "Guest", customer: null };
  }
}

export async function requireRole(allowed: PortalRole[]): Promise<PortalSession> {
  const session = await getCurrentSession();
  if (session.role === "guest" || !allowed.includes(session.role)) {
    if (session.role !== "guest") {
      redirect(dashboardPathForRole(session.role));
    }
    redirect("/login");
  }
  if ((session.role === "customer" || session.role === "dealer") && session.portal_status !== "Approved") {
    redirect("/login?pending=1");
  }
  return session;
}
