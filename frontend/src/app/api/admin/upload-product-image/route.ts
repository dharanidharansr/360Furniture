import { NextResponse } from "next/server";
import {
  assertSameOrigin,
  extractFrappeError,
  frappeBaseUrl,
  getSessionSid,
} from "@/lib/frappe";

export async function POST(request: Request) {
  try {
    assertSameOrigin(request);
    const sid = await getSessionSid();
    if (!sid) {
      return NextResponse.json({ error: "Authentication required." }, { status: 401 });
    }
    const form = await request.formData();
    const itemCode = form.get("item_code");
    const file = form.get("file");
    if (typeof itemCode !== "string" || !itemCode.trim() || !(file instanceof File)) {
      return NextResponse.json({ error: "Item code and image file are required." }, { status: 400 });
    }

    const forward = new FormData();
    forward.append("item_code", itemCode.trim());
    forward.append("file", file, file.name);
    const res = await fetch(
      `${frappeBaseUrl()}/api/method/furniture360.api.portal_admin.upload_product_image`,
      {
        method: "POST",
        headers: { Cookie: `sid=${sid}`, Accept: "application/json" },
        body: forward,
        cache: "no-store",
      }
    );
    const payload = await res.json().catch(() => null);
    if (!res.ok) {
      return NextResponse.json(
        { error: extractFrappeError(payload, "Failed to upload product image.") },
        { status: res.status }
      );
    }
    return NextResponse.json({ data: (payload as { message?: unknown })?.message ?? payload });
  } catch (err) {
    const msg = err instanceof Error ? err.message : "Upload failed.";
    return NextResponse.json({ error: msg }, { status: 500 });
  }
}
