"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowRight, Minus, Plus, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ConfirmDialog } from "@/components/ui/dialog";
import { EmptyState } from "@/components/ui/states";
import { Badge, statusTone } from "@/components/ui/badge";
import { availabilityText, formatINR } from "@/lib/format";
import { portalAction } from "@/lib/api-client";
import type { CartState } from "@/types/portal";

export function CartView({
  initialCart,
  browseHref,
  checkoutHref,
}: {
  initialCart: CartState;
  browseHref: string;
  checkoutHref: string;
}) {
  const router = useRouter();
  const [cart, setCart] = useState<CartState>(initialCart);
  const [busyCode, setBusyCode] = useState<string | null>(null);
  const [clearOpen, setClearOpen] = useState(false);

  async function updateQty(itemCode: string, qty: number, uom: string) {
    setBusyCode(itemCode);
    try {
      const updated = await portalAction<CartState>("cart.update", {
        item_code: itemCode,
        quantity: qty,
        uom,
      });
      setCart(updated);
      router.refresh();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Could not update cart");
    } finally {
      setBusyCode(null);
    }
  }

  async function handleClear() {
    setBusyCode("clear");
    try {
      const cleared = await portalAction<CartState>("cart.clear", {});
      setCart(cleared);
      setClearOpen(false);
      toast.success("Cart cleared");
      router.refresh();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Could not clear cart");
    } finally {
      setBusyCode(null);
    }
  }

  if (!cart.items.length) {
    return (
      <EmptyState
        title="Your cart is empty"
        description="Browse the solid wood catalogue and add products to build your order request."
        action={
          <Link href={browseHref}>
            <Button>Browse Products</Button>
          </Link>
        }
      />
    );
  }

  return (
    <div className="grid gap-6 lg:grid-cols-12">
      <div className="space-y-4 lg:col-span-8">
        <Card>
          <CardHeader className="flex-row items-center justify-between">
            <CardTitle>Cart Items ({cart.items.length})</CardTitle>
            <Button
              variant="outline"
              size="sm"
              onClick={() => setClearOpen(true)}
              disabled={busyCode !== null}
            >
              Clear Cart
            </Button>
          </CardHeader>
          <CardContent className="divide-y divide-charcoal/8 p-0">
            {cart.items.map((item) => (
              <div
                key={`${item.item_code}-${item.uom}`}
                className="flex flex-col gap-4 p-5 sm:flex-row sm:items-center sm:justify-between"
              >
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-xs text-charcoal/60">{item.item_code}</span>
                    <Badge tone={statusTone(item.availability)}>
                      {availabilityText(item.availability, item.available_qty)}
                    </Badge>
                  </div>
                  <p className="mt-1 font-semibold text-charcoal">{item.item_name}</p>
                  <p className="mt-0.5 text-xs text-charcoal/70">
                    Unit Price: {formatINR(item.rate, item.currency)} / {item.uom}
                  </p>
                </div>

                <div className="flex items-center justify-between gap-4 sm:justify-end">
                  <div className="flex items-center rounded-lg border border-charcoal/15 bg-ivory">
                    <button
                      type="button"
                      className="p-2 hover:bg-sand disabled:opacity-40"
                      disabled={busyCode === item.item_code}
                      onClick={() => updateQty(item.item_code, Math.max(0, item.quantity - 1), item.uom)}
                      aria-label={`Decrease ${item.item_name}`}
                    >
                      <Minus className="h-3.5 w-3.5" />
                    </button>
                    <input
                      type="number"
                      min={1}
                      max={10000}
                      value={item.quantity}
                      onChange={(e) => {
                        const val = Number(e.target.value);
                        if (val >= 1 && val <= 10000) {
                          updateQty(item.item_code, val, item.uom);
                        }
                      }}
                      className="w-16 bg-transparent text-center text-sm font-semibold focus:outline-none"
                      aria-label={`Quantity for ${item.item_name}`}
                    />
                    <button
                      type="button"
                      className="p-2 hover:bg-sand disabled:opacity-40"
                      disabled={busyCode === item.item_code}
                      onClick={() => updateQty(item.item_code, item.quantity + 1, item.uom)}
                      aria-label={`Increase ${item.item_name}`}
                    >
                      <Plus className="h-3.5 w-3.5" />
                    </button>
                  </div>

                  <p className="w-28 text-right font-bold text-forest">
                    {formatINR(item.amount, item.currency)}
                  </p>

                  <button
                    type="button"
                    className="rounded-md p-2 text-red-700 hover:bg-red-50"
                    onClick={() => updateQty(item.item_code, 0, item.uom)}
                    aria-label={`Remove ${item.item_name}`}
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              </div>
            ))}
          </CardContent>
        </Card>
      </div>

      <div className="lg:col-span-4">
        <Card>
          <CardHeader>
            <CardTitle>Cart Summary</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex items-center justify-between text-sm">
              <span className="text-charcoal/70">Estimated Subtotal</span>
              <span className="text-lg font-bold text-forest">
                {formatINR(cart.subtotal, cart.currency)}
              </span>
            </div>
            <p className="text-xs text-charcoal/65">
              Final taxes, applicable discounts, and stock verification are calculated via ERPNext at
              checkout before you confirm your draft Sales Order.
            </p>
            <div className="space-y-2.5 pt-2">
              <Link href={checkoutHref} className="block">
                <Button className="w-full">
                  Proceed to Checkout
                  <ArrowRight className="h-4 w-4" />
                </Button>
              </Link>
              <Link href={browseHref} className="block">
                <Button variant="outline" className="w-full">
                  Continue Shopping
                </Button>
              </Link>
            </div>
          </CardContent>
        </Card>
      </div>

      <ConfirmDialog
        open={clearOpen}
        title="Clear shopping cart?"
        description="This removes all pending items from your cart. Existing submitted orders are unaffected."
        confirmLabel="Yes, Clear Cart"
        confirmVariant="danger"
        loading={busyCode === "clear"}
        onConfirm={handleClear}
        onClose={() => setClearOpen(false)}
      />
    </div>
  );
}
