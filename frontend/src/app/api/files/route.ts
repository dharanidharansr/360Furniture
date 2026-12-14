import { NextResponse } from "next/server";
import { frappeBaseUrl, getSessionSid } from "@/lib/frappe";

export async function GET(request: Request) {
  const { searchParams } = new URL(request.url);
  const path = searchParams.get("path") || "";
  if (!path.startsWith("/files/") || path.includes("..")) {
    return NextResponse.json({ error: "Invalid public file path." }, { status: 400 });
  }
  const sid = await getSessionSid();
  const res = await fetch(`${frappeBaseUrl()}${path}`, {
    headers: sid ? { Cookie: `sid=${sid}` } : undefined,
    cache: "no-store",
  }).catch(() => null);
  if (!res || !res.ok) {
    return NextResponse.json({ error: "File not found." }, { status: 404 });
  }
  const contentType = res.headers.get("content-type") || "application/octet-stream";
  const buffer = await res.arrayBuffer();
  return new NextResponse(buffer, {
    status: 200,
    headers: {
      "Content-Type": contentType,
      "Cache-Control": "public, max-age=300",
    },
  });
}
