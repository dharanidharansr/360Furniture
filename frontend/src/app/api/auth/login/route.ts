import { NextResponse } from "next/server";
import { dashboardPathForRole } from "@/lib/auth";
import {
  assertSameOrigin,
  extractFrappeError,
  frappeBaseUrl,
  frappeMethod,
  SESSION_COOKIE,
} from "@/lib/frappe";
import type { PortalSession } from "@/types/portal";

function parseSidFromHeaders(headers: Headers): string | null {
  const getSetCookie = (headers as unknown as { getSetCookie?: () => string[] }).getSetCookie;
  const cookieHeaders = getSetCookie ? getSetCookie.call(headers) : [headers.get("set-cookie") || ""];
  for (const raw of cookieHeaders) {
    const match = raw.match(/(?:^|;\s*)sid=([^;]+)/);
    if (match && match[1] && match[1] !== "Guest") {
      return match[1];
    }
  }
  return null;
}

export async function POST(request: Request) {
  try {
    assertSameOrigin(request);
    const body = (await request.json()) as { email?: string; password?: string };
    const usr = (body.email || "").trim();
    const pwd = body.password || "";
    if (!usr || !pwd) {
      return NextResponse.json({ error: "Email and password are required." }, { status: 400 });
    }

    const res = await fetch(`${frappeBaseUrl()}/api/method/login`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Accept: "application/json",
      },
      body: JSON.stringify({ usr, pwd }),
      cache: "no-store",
    });

    const payload = await res.json().catch(() => null);
    if (!res.ok) {
      const baseErr = extractFrappeError(payload, "Invalid email or password.");
      if (baseErr.toLowerCase().includes("disabled")) {
        try {
          const reg = await frappeMethod<{
            portal_status?: string;
            rejection_reason?: string;
          }>("furniture360.api.portal_auth.registration_status", { email: usr }, { httpMethod: "GET" });
          if (reg.portal_status === "Pending Approval") {
            return NextResponse.json(
              {
                error:
                  "Your registration request is currently Pending Approval. Please wait for an authorised Furniture360 manager to approve your account in ERPNext.",
              },
              { status: 403 }
            );
          }
          if (reg.portal_status === "Rejected") {
            const reason = reg.rejection_reason ? ` Reason: ${reg.rejection_reason}` : "";
            return NextResponse.json(
              { error: `Your registration request was Rejected.${reason}` },
              { status: 403 }
            );
          }
        } catch {
          // Fall through to generic disabled message if lookup fails
        }
        return NextResponse.json(
          { error: "This account is currently disabled or awaiting approval." },
          { status: 403 }
        );
      }
      return NextResponse.json(
        { error: baseErr },
        { status: res.status === 401 ? 401 : 400 }
      );
    }

    const sid = parseSidFromHeaders(res.headers);
    if (!sid) {
      return NextResponse.json({ error: "Session could not be established." }, { status: 401 });
    }

    const session = await frappeMethod<PortalSession & { rejection_reason?: string }>(
      "furniture360.api.portal_auth.me",
      undefined,
      {
        httpMethod: "GET",
        sid,
      }
    );

    if (session.portal_status === "Pending Approval") {
      return NextResponse.json(
        {
          error:
            "Your registration request is currently Pending Approval. Please wait for an authorised Furniture360 manager to approve your account in ERPNext.",
        },
        { status: 403 }
      );
    }
    if (session.portal_status === "Rejected") {
      const reason = session.rejection_reason ? ` Reason: ${session.rejection_reason}` : "";
      return NextResponse.json(
        { error: `Your registration request was Rejected.${reason}` },
        { status: 403 }
      );
    }
    if ((session.role === "customer" || session.role === "dealer") && session.portal_status !== "Approved") {
      return NextResponse.json(
        { error: `Your account status is '${session.portal_status}'. Please contact Furniture360.` },
        { status: 403 }
      );
    }
    if (session.role === "guest") {
      return NextResponse.json(
        { error: "This account is not linked to an approved Furniture360 portal profile." },
        { status: 403 }
      );
    }

    const response = NextResponse.json({
      session,
      redirectTo: dashboardPathForRole(session.role),
    });
    response.cookies.set(SESSION_COOKIE, sid, {
      httpOnly: true,
      sameSite: "lax",
      path: "/",
      secure: process.env.NODE_ENV === "production" && request.url.startsWith("https://"),
      maxAge: 60 * 60 * 24 * 7,
    });
    return response;
  } catch (err) {
    const message = err instanceof Error ? err.message : "Login failed.";
    return NextResponse.json({ error: message }, { status: 500 });
  }
}
