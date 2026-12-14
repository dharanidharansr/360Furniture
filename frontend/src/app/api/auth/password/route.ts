import { NextResponse } from "next/server";
import { assertSameOrigin, FrappeApiError, frappeMethod } from "@/lib/frappe";

export async function POST(request: Request) {
  try {
    assertSameOrigin(request);
    const body = (await request.json()) as { mode?: "forgot" | "reset"; email?: string; key?: string; new_password?: string };
    if (body.mode === "reset") {
      const result = await frappeMethod(
        "furniture360.api.portal_auth.reset_password",
        { key: body.key, new_password: body.new_password },
        { httpMethod: "POST", guest: true }
      );
      return NextResponse.json({ data: result });
    }
    const result = await frappeMethod(
      "furniture360.api.portal_auth.forgot_password",
      { email: body.email },
      { httpMethod: "POST", guest: true }
    );
    return NextResponse.json({ data: result });
  } catch (err) {
    if (err instanceof FrappeApiError) {
      return NextResponse.json({ error: err.message }, { status: err.status });
    }
    return NextResponse.json({ error: "Password reset request failed." }, { status: 400 });
  }
}
