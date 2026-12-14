import { redirect } from "next/navigation";
import { LoginForm } from "@/components/auth/login-form";
import { dashboardPathForRole, getCurrentSession } from "@/lib/auth";

export const dynamic = "force-dynamic";

export default async function LoginPage({
  searchParams,
}: {
  searchParams: Promise<{ pending?: string }>;
}) {
  const session = await getCurrentSession();
  if (session.role !== "guest" && session.portal_status === "Approved") {
    redirect(dashboardPathForRole(session.role));
  }
  const sp = await searchParams;
  return (
    <div className="mx-auto flex max-w-7xl items-center justify-center px-4 py-14 sm:px-6 lg:px-8">
      <LoginForm pendingNotice={sp.pending === "1"} />
    </div>
  );
}
