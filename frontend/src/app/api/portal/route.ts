import { NextResponse } from "next/server";
import { assertSameOrigin, FrappeApiError, frappeMethod, getSessionSid } from "@/lib/frappe";

const ACTION_METHODS: Record<string, { method: string; httpMethod: "GET" | "POST" }> = {
  "cart.get": { method: "furniture360.api.portal_orders.get_cart", httpMethod: "GET" },
  "cart.add": { method: "furniture360.api.portal_orders.add_to_cart", httpMethod: "POST" },
  "cart.update": { method: "furniture360.api.portal_orders.update_cart_item", httpMethod: "POST" },
  "cart.bulkSet": { method: "furniture360.api.portal_orders.bulk_set_cart", httpMethod: "POST" },
  "cart.clear": { method: "furniture360.api.portal_orders.clear_cart", httpMethod: "POST" },
  "checkout.preview": { method: "furniture360.api.portal_orders.preview_checkout", httpMethod: "POST" },
  "checkout.confirm": { method: "furniture360.api.portal_orders.confirm_checkout", httpMethod: "POST" },
  "orders.list": { method: "furniture360.api.portal_orders.list_orders", httpMethod: "GET" },
  "orders.get": { method: "furniture360.api.portal_orders.get_order", httpMethod: "GET" },
  "orders.repeat": { method: "furniture360.api.portal_orders.repeat_order", httpMethod: "POST" },
  "invoices.list": { method: "furniture360.api.portal_orders.list_invoices", httpMethod: "GET" },
  "outstanding.get": { method: "furniture360.api.portal_orders.get_outstanding", httpMethod: "GET" },
  "support.list": { method: "furniture360.api.portal_orders.list_support_requests", httpMethod: "GET" },
  "support.create": { method: "furniture360.api.portal_orders.create_support_request", httpMethod: "POST" },
  "profile.get": { method: "furniture360.api.portal_accounts.get_profile", httpMethod: "GET" },
  "profile.update": { method: "furniture360.api.portal_accounts.update_profile", httpMethod: "POST" },
  "address.add": { method: "furniture360.api.portal_accounts.add_address", httpMethod: "POST" },
  "products.portalList": { method: "furniture360.api.portal_products.portal_catalogue", httpMethod: "GET" },
  "products.portalDetail": { method: "furniture360.api.portal_products.portal_product", httpMethod: "GET" },
  "admin.orderDetail": { method: "furniture360.api.portal_admin.get_order", httpMethod: "GET" },
  "admin.orderAction": { method: "furniture360.api.portal_admin.order_action", httpMethod: "POST" },
  "admin.customerUpdate": { method: "furniture360.api.portal_admin.update_customer_access", httpMethod: "POST" },
  "admin.dealerManage": { method: "furniture360.api.portal_admin.manage_dealer", httpMethod: "POST" },
  "admin.productUpdate": { method: "furniture360.api.portal_admin.update_product_visibility", httpMethod: "POST" },
  "admin.aiRetry": { method: "furniture360.api.portal_admin.retry_ai_request", httpMethod: "POST" },
  "admin.supportUpdate": { method: "furniture360.api.portal_admin.update_support", httpMethod: "POST" },
};

export async function POST(request: Request) {
  try {
    assertSameOrigin(request);
    const sid = await getSessionSid();
    if (!sid) {
      return NextResponse.json({ error: "Please sign in to continue." }, { status: 401 });
    }
    const body = (await request.json()) as { action?: string; payload?: Record<string, unknown> };
    const spec = body.action ? ACTION_METHODS[body.action] : undefined;
    if (!spec) {
      return NextResponse.json({ error: "Unsupported portal action." }, { status: 400 });
    }
    const data = await frappeMethod(spec.method, body.payload ?? {}, {
      httpMethod: spec.httpMethod,
      sid,
    });
    return NextResponse.json({ data }, { headers: { "Cache-Control": "no-store" } });
  } catch (err) {
    if (err instanceof FrappeApiError) {
      return NextResponse.json({ error: err.message }, { status: err.status });
    }
    return NextResponse.json({ error: "Unable to complete portal action." }, { status: 500 });
  }
}
