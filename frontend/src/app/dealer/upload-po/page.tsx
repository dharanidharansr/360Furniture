import { UploadPoView } from "@/components/dealer/upload-po-view";
import { frappeMethod, getSessionSid } from "@/lib/frappe";
import type { ProductSummary } from "@/types/portal";

export const dynamic = "force-dynamic";

export default async function DealerUploadPoPage() {
  const sid = await getSessionSid();
  const data = await frappeMethod<{ items: ProductSummary[] }>(
    "furniture360.api.portal_products.portal_catalogue",
    { page: 1, page_size: 60 },
    { httpMethod: "GET", sid }
  );

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-editorial text-3xl font-semibold text-forest">
          AI Purchase Order Upload
        </h1>
        <p className="mt-1 text-sm text-charcoal/70">
          Extract PDF Purchase Order lines with Gemini AI, resolve product matches, and review
          authorised ERPNext pricing before confirming.
        </p>
      </div>
      <UploadPoView products={data.items} />
    </div>
  );
}
