import { AdminSupportView } from "@/components/admin/admin-support-view";
import { frappeMethod, getSessionSid } from "@/lib/frappe";
import type { SupportIssue } from "@/types/portal";

export const dynamic = "force-dynamic";

export default async function AdminSupportPage() {
  const sid = await getSessionSid();
  const data = await frappeMethod<{ issues: SupportIssue[] }>(
    "furniture360.api.portal_admin.list_support",
    { page: 1, page_size: 30 },
    { httpMethod: "GET", sid }
  );

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-editorial text-3xl font-semibold text-forest">
          Customer &amp; Dealer Support
        </h1>
        <p className="mt-1 text-sm text-charcoal/70">
          Review product, delivery, damaged furniture, billing, and cancellation requests.
        </p>
      </div>
      <AdminSupportView issues={data.issues} />
    </div>
  );
}
