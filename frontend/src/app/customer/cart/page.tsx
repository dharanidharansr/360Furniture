import { CartView } from "@/components/portal/cart-view";
import { frappeMethod, getSessionSid } from "@/lib/frappe";
import type { CartState } from "@/types/portal";

export const dynamic = "force-dynamic";

export default async function CustomerCartPage() {
  const sid = await getSessionSid();
  const cart = await frappeMethod<CartState>("furniture360.api.portal_orders.get_cart", undefined, {
    httpMethod: "GET",
    sid,
  });

  return (
    <div className="space-y-6">
      <h1 className="font-editorial text-3xl font-semibold text-forest">My Shopping Cart</h1>
      <CartView initialCart={cart} browseHref="/customer/products" checkoutHref="/customer/checkout" />
    </div>
  );
}
