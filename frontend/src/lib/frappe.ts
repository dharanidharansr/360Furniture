import { cookies } from "next/headers";

export const SESSION_COOKIE = "f360_sid";

export function frappeBaseUrl(): string {
  return (process.env.FRAPPE_BASE_URL || "http://127.0.0.1:8002").replace(/\/+$/, "");
}

export class FrappeApiError extends Error {
  status: number;
  constructor(message: string, status = 400) {
    super(message);
    this.status = status;
  }
}

export function extractFrappeError(payload: unknown, fallback = "Unable to process request."): string {
  if (!payload || typeof payload !== "object") return fallback;
  const obj = payload as Record<string, unknown>;
  if (typeof obj._server_messages === "string") {
    try {
      const arr = JSON.parse(obj._server_messages) as string[];
      if (Array.isArray(arr) && arr.length > 0) {
        const parsed = JSON.parse(arr[0]) as { message?: string };
        if (parsed?.message) {
          return parsed.message.replace(/<[^>]*>/g, " ").replace(/\s+/g, " ").trim();
        }
      }
    } catch {
      // ignore parse fallback
    }
  }
  if (typeof obj.message === "string" && obj.message.trim()) {
    return obj.message.replace(/<[^>]*>/g, " ").replace(/\s+/g, " ").trim();
  }
  if (typeof obj.exc_type === "string") {
    if (obj.exc_type === "PermissionError") return "You do not have permission for this operation.";
    if (obj.exc_type === "RateLimitExceededError") return "Too many requests. Please wait a moment and try again.";
  }
  return fallback;
}

export async function getSessionSid(): Promise<string | undefined> {
  const store = await cookies();
  return store.get(SESSION_COOKIE)?.value;
}

export async function frappeMethod<T = unknown>(
  method: string,
  params?: Record<string, unknown>,
  options?: { httpMethod?: "GET" | "POST"; guest?: boolean; sid?: string }
): Promise<T> {
  const httpMethod = options?.httpMethod ?? (params && Object.keys(params).length > 0 ? "POST" : "GET");
  const sid = options?.guest ? undefined : (options?.sid ?? (await getSessionSid()));
  const base = frappeBaseUrl();
  let url = `${base}/api/method/${method}`;

  const headers: Record<string, string> = {
    Accept: "application/json",
  };
  if (sid) {
    headers.Cookie = `sid=${sid}`;
  }

  let body: string | undefined;
  if (httpMethod === "GET") {
    if (params) {
      const qs = new URLSearchParams();
      for (const [k, v] of Object.entries(params)) {
        if (v !== undefined && v !== null && v !== "") {
          qs.set(k, String(v));
        }
      }
      const str = qs.toString();
      if (str) url += `?${str}`;
    }
  } else {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(params ?? {});
  }

  let res: Response;
  try {
    res = await fetch(url, {
      method: httpMethod,
      headers,
      body,
      cache: "no-store",
    });
  } catch {
    throw new FrappeApiError("ERPNext service is temporarily unreachable.", 503);
  }

  let data: unknown = null;
  try {
    data = await res.json();
  } catch {
    if (!res.ok) {
      throw new FrappeApiError("Unexpected response from ERPNext.", res.status);
    }
  }

  if (!res.ok) {
    throw new FrappeApiError(extractFrappeError(data), res.status);
  }

  const record = data as { message?: T } | null;
  return (record && "message" in record ? record.message : data) as T;
}

export function assertSameOrigin(request: Request): void {
  const origin = request.headers.get("origin");
  const host = request.headers.get("host");
  if (origin && host) {
    try {
      const originUrl = new URL(origin);
      if (originUrl.host !== host) {
        throw new FrappeApiError("Cross-origin request blocked.", 403);
      }
    } catch (err) {
      if (err instanceof FrappeApiError) throw err;
      throw new FrappeApiError("Invalid request origin.", 403);
    }
  }
}
