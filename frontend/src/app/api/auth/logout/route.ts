import { NextResponse } from "next/server";
import { assertSameOrigin, frappeBaseUrl, getSessionSid, SESSION_COOKIE } from "@/lib/frappe";

export async function POST(request: Request) {
  try {
    assertSameOrigin(request);
    const sid = await getSessionSid();
    if (sid) {
      await fetch(`${frappeBaseUrl()}/api/method/logout`, {
        method: "POST",
        headers: { Cookie: `sid=${sid}` },
        cache: "no-store",
      }).catch(() => null);
    }
  } catch {
    // always clear local cookie
  }
  const res = NextResponse.json({ ok: true });
  res.cookies.delete(SESSION_COOKIE);
  return res;
}
