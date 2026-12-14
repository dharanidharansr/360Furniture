import { NextResponse } from "next/server";
import { assertSameOrigin, FrappeApiError, frappeMethod } from "@/lib/frappe";

export async function POST(request: Request) {
  try {
    assertSameOrigin(request);
    const body = (await request.json()) as {
      accountType?: "customer" | "dealer";
      data?: Record<string, unknown>;
    };
    const method =
      body.accountType === "dealer"
        ? "furniture360.api.portal_auth.request_dealer_account"
        : "furniture360.api.portal_auth.register_customer";
    const result = await frappeMethod(method, body.data ?? {}, { httpMethod: "POST", guest: true });
    return NextResponse.json({ data: result });
  } catch (err) {
    if (err instanceof FrappeApiError) {
      return NextResponse.json({ error: err.message }, { status: err.status });
    }
    return NextResponse.json({ error: "Registration failed." }, { status: 400 });
  }
}
