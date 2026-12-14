import { AdminAiView, type AiActivityRow } from "@/components/admin/admin-ai-view";
import { frappeMethod, getSessionSid } from "@/lib/frappe";

export const dynamic = "force-dynamic";

export default async function AdminAiActivityPage({
  searchParams,
}: {
  searchParams: Promise<{ status?: string; page?: string }>;
}) {
  const sid = await getSessionSid();
  const sp = await searchParams;
  const data = await frappeMethod<{
    activities: AiActivityRow[];
    total: number;
    page: number;
    total_pages: number;
  }>(
    "furniture360.api.portal_admin.ai_activity",
    { status: sp.status, page: Number(sp.page || "1") || 1, page_size: 20 },
    { httpMethod: "GET", sid }
  );

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-editorial text-3xl font-semibold text-forest">
          AI Activity &amp; Extraction Log
        </h1>
        <p className="mt-1 text-sm text-charcoal/70">
          Actual Gemini text and PDF Purchase Order processing records across Web and Telegram.
          Retries preserve idempotency and never duplicate Sales Orders.
        </p>
      </div>
      <AdminAiView data={data} currentStatus={sp.status} />
    </div>
  );
}
