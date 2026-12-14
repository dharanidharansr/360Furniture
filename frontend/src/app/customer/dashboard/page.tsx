import Link from "next/link";
import { ArrowRight, Headphones, Package, ShoppingCart, Truck } from "lucide-react";
import { Badge, statusTone } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ProductCard } from "@/components/public/product-card";
import { formatDate, formatINR, stageLabel } from "@/lib/format";
import { frappeMethod, getSessionSid } from "@/lib/frappe";
import type { CartState, InvoiceRow, OrderSummaryRow, ProductSummary } from "@/types/portal";

export const dynamic = "force-dynamic";

interface CustomerDashboardData {
  profile: { customer_name: string };
  total_orders: number;
  recent_orders: OrderSummaryRow[];
  pending_delivery_count: number;
  recent_invoices: InvoiceRow[];
  outstanding: { balances: { currency: string; outstanding: number }[] };
  cart: CartState;
  recommended_products: ProductSummary[];
}

export default async function CustomerDashboardPage() {
  const sid = await getSessionSid();
  const data = await frappeMethod<CustomerDashboardData>(
    "furniture360.api.portal_accounts.get_dashboard",
    undefined,
    { httpMethod: "GET", sid }
  );
  const outstandingTotal = data.outstanding.balances.reduce((acc, b) => acc + b.outstanding, 0);

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="font-editorial text-3xl font-semibold text-forest">
            Welcome, {data.profile.customer_name}
          </h1>
          <p className="mt-1 text-sm text-charcoal/70">
            Manage your solid wood furniture orders, invoices, and active shopping cart.
          </p>
        </div>
        <div className="flex gap-2.5">
          <Link href="/customer/products">
            <Button>Browse Catalogue</Button>
          </Link>
          <Link href="/customer/support">
            <Button variant="outline">
              <Headphones className="h-4 w-4" />
              Support
            </Button>
          </Link>
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardContent className="p-5">
            <div className="flex items-center justify-between text-xs text-charcoal/65">
              <span>Cart Summary</span>
              <ShoppingCart className="h-4 w-4 text-forest" />
            </div>
            <p className="mt-2 text-2xl font-bold text-forest">{data.cart.items.length} items</p>
            <p className="mt-1 text-xs text-charcoal/70">
              Subtotal: {formatINR(data.cart.subtotal, data.cart.currency)}
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-5">
            <div className="flex items-center justify-between text-xs text-charcoal/65">
              <span>Total Orders</span>
              <Package className="h-4 w-4 text-forest" />
            </div>
            <p className="mt-2 text-2xl font-bold text-charcoal">{data.total_orders}</p>
            <Link href="/customer/orders" className="mt-1 inline-block text-xs font-medium text-forest hover:underline">
              View order history
            </Link>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-5">
            <div className="flex items-center justify-between text-xs text-charcoal/65">
              <span>Pending Deliveries</span>
              <Truck className="h-4 w-4 text-wood" />
            </div>
            <p className="mt-2 text-2xl font-bold text-charcoal">{data.pending_delivery_count}</p>
            <Link href="/customer/orders?status=pending_delivery" className="mt-1 inline-block text-xs font-medium text-forest hover:underline">
              Track deliveries
            </Link>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-5">
            <div className="flex items-center justify-between text-xs text-charcoal/65">
              <span>Outstanding Balance</span>
            </div>
            <p className="mt-2 text-2xl font-bold text-charcoal">{formatINR(outstandingTotal)}</p>
            <Link href="/customer/invoices" className="mt-1 inline-block text-xs font-medium text-forest hover:underline">
              View invoices
            </Link>
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader className="flex-row items-center justify-between">
            <CardTitle>Recent Orders</CardTitle>
            <Link href="/customer/orders" className="text-xs font-semibold text-forest hover:underline">
              View All
            </Link>
          </CardHeader>
          <CardContent>
            {data.recent_orders.length === 0 ? (
              <p className="text-sm text-charcoal/65">You have not placed any orders yet.</p>
            ) : (
              <div className="divide-y divide-charcoal/8">
                {data.recent_orders.map((ord) => (
                  <Link
                    key={ord.name}
                    href={`/customer/orders/${encodeURIComponent(ord.name)}`}
                    className="flex items-center justify-between py-3 hover:bg-ivory/60"
                  >
                    <div>
                      <p className="font-mono text-xs font-semibold text-forest">{ord.name}</p>
                      <p className="text-xs text-charcoal/65">{formatDate(ord.transaction_date)}</p>
                    </div>
                    <div className="text-right">
                      <p className="text-sm font-semibold">{formatINR(ord.display_total, ord.currency)}</p>
                      <Badge tone={statusTone(ord.stage)}>{stageLabel(ord.stage)}</Badge>
                    </div>
                  </Link>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex-row items-center justify-between">
            <CardTitle>Recent Invoices</CardTitle>
            <Link href="/customer/invoices" className="text-xs font-semibold text-forest hover:underline">
              View All
            </Link>
          </CardHeader>
          <CardContent>
            {data.recent_invoices.length === 0 ? (
              <p className="text-sm text-charcoal/65">No submitted invoices found.</p>
            ) : (
              <div className="divide-y divide-charcoal/8">
                {data.recent_invoices.map((inv) => (
                  <div key={inv.name} className="flex items-center justify-between py-3">
                    <div>
                      <p className="font-mono text-xs font-semibold text-forest">{inv.name}</p>
                      <p className="text-xs text-charcoal/65">Due {formatDate(inv.due_date)}</p>
                    </div>
                    <div className="flex items-center gap-3">
                      <span className="text-sm font-semibold">
                        {formatINR(inv.display_total, inv.currency)}
                      </span>
                      <a
                        href={`/api/invoices/${encodeURIComponent(inv.name)}/pdf`}
                        className="text-xs font-semibold text-forest underline"
                      >
                        PDF
                      </a>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {data.recommended_products.length > 0 ? (
        <section>
          <div className="mb-4 flex items-center justify-between">
            <h2 className="font-editorial text-2xl font-semibold text-forest">
              Recommended Solid Wood Pieces
            </h2>
            <Link
              href="/customer/products"
              className="inline-flex items-center gap-1 text-xs font-semibold text-forest hover:underline"
            >
              Browse All
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>
          <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
            {data.recommended_products.map((item) => (
              <ProductCard
                key={item.item_code}
                product={item}
                href={`/customer/products/${encodeURIComponent(item.item_code)}`}
              />
            ))}
          </div>
        </section>
      ) : null}
    </div>
  );
}
