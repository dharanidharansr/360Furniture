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
    const file = form.get("file");
    if (!(file instanceof File)) {
      return NextResponse.json({ error: "Please attach a PDF Purchase Order." }, { status: 400 });
    }
    if (!file.name.toLowerCase().endsWith(".pdf")) {
      return NextResponse.json({ error: "Only PDF files are accepted." }, { status: 400 });
    }
    if (file.size > 10 * 1024 * 1024) {
      return NextResponse.json({ error: "PDF file must be 10 MB or smaller." }, { status: 400 });
    }

    const forward = new FormData();
    forward.append("file", file, file.name);
    const res = await fetch(
      `${frappeBaseUrl()}/api/method/furniture360.api.portal_orders.extract_dealer_po`,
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
        { error: extractFrappeError(payload, "Failed to extract Purchase Order.") },
        { status: res.status }
      );
    }
    return NextResponse.json({ data: (payload as { message?: unknown })?.message ?? payload });
  } catch (err) {
    const msg = err instanceof Error ? err.message : "Upload failed.";
    return NextResponse.json({ error: msg }, { status: 500 });
  }
}
