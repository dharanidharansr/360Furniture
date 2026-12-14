import { notFound } from "next/navigation";
import { OrderDetailView } from "@/components/portal/order-detail-view";
import { frappeMethod, getSessionSid } from "@/lib/frappe";

export const dynamic = "force-dynamic";

export default async function CustomerOrderDetailPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const sid = await getSessionSid();
  const { id } = await params;
  let data = null;
  try {
    data = await frappeMethod<Parameters<typeof OrderDetailView>[0]["data"]>(
      "furniture360.api.portal_orders.get_order",
      { order_name: decodeURIComponent(id) },
      { httpMethod: "GET", sid }
    );
  } catch {
    notFound();
  }
  return <OrderDetailView data={data} ordersHref="/customer/orders" cartHref="/customer/cart" />;
}
