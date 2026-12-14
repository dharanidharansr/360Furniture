import { CheckoutView } from "@/components/portal/checkout-view";
import { frappeMethod, getSessionSid } from "@/lib/frappe";
import type { CartState, CustomerAddress } from "@/types/portal";

export const dynamic = "force-dynamic";

export default async function DealerCheckoutPage() {
  const sid = await getSessionSid();
  const [cart, profileData] = await Promise.all([
    frappeMethod<CartState>("furniture360.api.portal_orders.get_cart", undefined, { httpMethod: "GET", sid }),
    frappeMethod<{ profile: { addresses: CustomerAddress[] } }>(
      "furniture360.api.portal_accounts.get_profile",
      undefined,
      { httpMethod: "GET", sid }
    ),
  ]);

  return (
    <div className="space-y-6">
      <h1 className="font-editorial text-3xl font-semibold text-forest">Wholesale Checkout</h1>
      <CheckoutView
        cart={cart}
        addresses={profileData.profile.addresses || []}
        ordersBaseHref="/dealer/orders"
        cartHref="/dealer/cart"
        isDealer
      />
    </div>
  );
}
