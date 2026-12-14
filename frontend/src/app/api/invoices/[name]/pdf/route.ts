import { NextResponse } from "next/server";
import { FrappeApiError, frappeMethod, getSessionSid } from "@/lib/frappe";

export async function GET(
  _request: Request,
  context: { params: Promise<{ name: string }> }
) {
  try {
    const sid = await getSessionSid();
    if (!sid) {
      return NextResponse.json({ error: "Authentication required." }, { status: 401 });
    }
    const { name } = await context.params;
    const data = await frappeMethod<{ filename: string; content_base64: string }>(
      "furniture360.api.portal_orders.get_invoice_pdf",
      { invoice_name: decodeURIComponent(name) },
      { httpMethod: "GET", sid }
    );
    const pdfBuffer = Buffer.from(data.content_base64, "base64");
    return new NextResponse(pdfBuffer, {
      status: 200,
      headers: {
        "Content-Type": "application/pdf",
        "Content-Disposition": `attachment; filename="${data.filename.replace(/[^A-Za-z0-9._-]/g, "_")}"`,
        "Cache-Control": "no-store",
      },
    });
  } catch (err) {
    if (err instanceof FrappeApiError) {
      return NextResponse.json({ error: err.message }, { status: err.status });
    }
    return NextResponse.json({ error: "Unable to download invoice PDF." }, { status: 500 });
  }
}
