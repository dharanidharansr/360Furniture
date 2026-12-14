"use client";

import { useState } from "react";
import Link from "next/link";
import { CheckCircle2, AlertTriangle } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Select, Textarea } from "@/components/ui/input";
import { EmptyState } from "@/components/ui/states";
import { formatDate, formatINR } from "@/lib/format";
import { portalAction } from "@/lib/api-client";
import type { CartState, CustomerAddress } from "@/types/portal";

interface PreviewPayload {
  confirmation_token: string;
  customer_name: string;
  delivery_date: string;
  shipping_address: string;
  po_no: string;
  terms: string;
  currency: string;
  net_total: number;
  discount_amount: number;
  taxes: { description: string; tax_amount: number }[];
  total_taxes_and_charges: number;
  grand_total: number;
  items: {
    item_code: string;
    item_name: string;
    qty: number;
    uom: string;
    rate: number;
    amount: number;
    stock_warning: string | null;
    price_discrepancy: { requested_rate: number; authorised_rate: number } | null;
  }[];
}

export function CheckoutView({
  cart,
  addresses,
  ordersBaseHref,
  cartHref,
  isDealer = false,
}: {
  cart: CartState;
  addresses: CustomerAddress[];
  ordersBaseHref: string;
  cartHref: string;
  isDealer?: boolean;
}) {
  const [minDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [addressName, setAddressName] = useState(
    cart.shipping_address_name || addresses[0]?.name || ""
  );
  const [newAddressText, setNewAddressText] = useState("");
  const [deliveryDate, setDeliveryDate] = useState(
    () => cart.delivery_date || new Date(Date.now() + 7 * 86400000).toISOString().slice(0, 10)
  );
  const [poReference, setPoReference] = useState(cart.po_reference || "");
  const [instructions, setInstructions] = useState(cart.instructions || "");
  const [preview, setPreview] = useState<PreviewPayload | null>(null);
  const [confirmed, setConfirmed] = useState<{
    sales_order: string;
    grand_total?: number;
    currency?: string;
    delivery_date?: string;
    status: string;
  } | null>(null);
  const [loading, setLoading] = useState(false);

  if (!cart.items.length && !confirmed) {
    return (
      <EmptyState
        title="Nothing to check out"
        description="Your cart is empty. Add items before proceeding to checkout."
        action={
          <Link href={cartHref}>
            <Button>Go to Cart</Button>
          </Link>
        }
      />
    );
  }

  async function handlePreview(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    try {
      const data = await portalAction<PreviewPayload>("checkout.preview", {
        delivery_date: deliveryDate,
        shipping_address_name: addressName || undefined,
        po_reference: poReference || undefined,
        instructions: instructions || undefined,
        new_address_text: addressName ? undefined : newAddressText || undefined,
      });
      setPreview(data);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Could not calculate order preview");
    } finally {
      setLoading(false);
    }
  }

  async function handleConfirm() {
    if (!preview) return;
    setLoading(true);
    try {
      const res = await portalAction<{
        sales_order?: string;
        grand_total?: number;
        currency?: string;
        delivery_date?: string;
        status?: string;
        requires_reconfirmation?: boolean;
        summary?: PreviewPayload;
        message?: string;
      }>("checkout.confirm", {
        confirmation_token: preview.confirmation_token,
      });
      if (res.requires_reconfirmation && res.summary) {
        setPreview(res.summary);
        toast.warning(res.message || "Order totals updated; please confirm again.");
        return;
      }
      if (res.sales_order) {
        setConfirmed({
          sales_order: res.sales_order,
          grand_total: res.grand_total ?? preview.grand_total,
          currency: res.currency ?? preview.currency,
          delivery_date: res.delivery_date ?? preview.delivery_date,
          status: res.status || "Awaiting Sales Team Approval",
        });
        toast.success(`Order request ${res.sales_order} submitted`);
      }
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Confirmation failed");
    } finally {
      setLoading(false);
    }
  }

  if (confirmed) {
    return (
      <Card className="mx-auto max-w-2xl bg-white">
        <CardContent className="space-y-4 p-8">
          <div className="flex items-center gap-3 text-forest">
            <CheckCircle2 className="h-8 w-8" />
            <div>
              <h2 className="font-editorial text-2xl font-semibold">Order Request Received</h2>
              <p className="text-xs text-charcoal/70">Draft Sales Order created in ERPNext</p>
            </div>
          </div>
          <div className="grid gap-3 rounded-xl bg-ivory p-4 text-sm sm:grid-cols-2">
            <div>
              <span className="text-xs text-charcoal/60">Order Reference</span>
              <p className="font-mono font-semibold text-charcoal">{confirmed.sales_order}</p>
            </div>
            <div>
              <span className="text-xs text-charcoal/60">Status</span>
              <p className="font-semibold text-forest">{confirmed.status}</p>
            </div>
            <div>
              <span className="text-xs text-charcoal/60">Order Value</span>
              <p className="font-bold text-charcoal">
                {formatINR(confirmed.grand_total, confirmed.currency)}
              </p>
            </div>
            <div>
              <span className="text-xs text-charcoal/60">Requested Delivery</span>
              <p className="font-medium text-charcoal">{formatDate(confirmed.delivery_date)}</p>
            </div>
          </div>
          <p className="text-xs text-charcoal/70">
            Our sales team will review pricing, stock, taxes, and confirm your delivery schedule before
            final approval.
          </p>
          <div className="flex flex-wrap gap-3 pt-2">
            <Link href={`${ordersBaseHref}/${encodeURIComponent(confirmed.sales_order)}`}>
              <Button>View Order Details</Button>
            </Link>
            <Link href={ordersBaseHref}>
              <Button variant="outline">All Orders</Button>
            </Link>
          </div>
        </CardContent>
      </Card>
    );
  }

  return (
    <div className="grid gap-6 lg:grid-cols-12">
      <form onSubmit={handlePreview} className="space-y-5 lg:col-span-6">
        <Card>
          <CardHeader>
            <CardTitle>Delivery &amp; Order Details</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div>
              <label className="mb-1.5 block text-xs font-semibold">Delivery Address</label>
              <Select value={addressName} onChange={(e) => setAddressName(e.target.value)}>
                {addresses.map((a) => (
                  <option key={a.name} value={a.name}>
                    {a.address_title || a.name} — {a.city} ({a.pincode})
                  </option>
                ))}
                <option value="">Other / Request Alternate Delivery Address</option>
              </Select>
            </div>

            {!addressName ? (
              <div>
                <label className="mb-1.5 block text-xs font-semibold">
                  Alternate Delivery Address Details (for staff review)
                </label>
                <Textarea
                  value={newAddressText}
                  onChange={(e) => setNewAddressText(e.target.value)}
                  placeholder="Street, Area, City, State, 6-digit Pincode, Contact Phone"
                />
              </div>
            ) : null}

            <div>
              <label className="mb-1.5 block text-xs font-semibold">Requested Delivery Date *</label>
              <Input
                type="date"
                required
                min={minDate}
                value={deliveryDate}
                onChange={(e) => {
                  setDeliveryDate(e.target.value);
                  setPreview(null);
                }}
              />
              <p className="mt-1 text-xs text-charcoal/60">
                Requested delivery dates remain subject to sales team confirmation.
              </p>
            </div>

            <div>
              <label className="mb-1.5 block text-xs font-semibold">
                Customer PO Reference {isDealer ? "(Recommended for B2B)" : "(Optional)"}
              </label>
              <Input
                value={poReference}
                onChange={(e) => {
                  setPoReference(e.target.value);
                  setPreview(null);
                }}
                placeholder="e.g. PO-2026-041"
              />
            </div>

            <div>
              <label className="mb-1.5 block text-xs font-semibold">Delivery Instructions</label>
              <Textarea
                value={instructions}
                onChange={(e) => {
                  setInstructions(e.target.value);
                  setPreview(null);
                }}
                placeholder="Floor access, unloading timing, or special handling notes"
              />
            </div>

            <Button type="submit" className="w-full" disabled={loading}>
              {loading ? "Calculating ERPNext Summary..." : "Review Order Summary"}
            </Button>
          </CardContent>
        </Card>
      </form>

      <div className="lg:col-span-6">
        {!preview ? (
          <Card className="bg-white/70">
            <CardContent className="p-8 text-center text-sm text-charcoal/70">
              Complete the delivery details and click <strong>Review Order Summary</strong> to
              calculate live ERPNext pricing, discounts, taxes, and availability before confirming.
            </CardContent>
          </Card>
        ) : (
          <Card className="border-forest/25 bg-white">
            <CardHeader>
              <CardTitle className="font-editorial text-2xl text-forest">
                Order Summary
              </CardTitle>
              <p className="text-xs text-charcoal/70">
                {preview.customer_name} · Requested Delivery: {formatDate(preview.delivery_date)}
              </p>
            </CardHeader>
            <CardContent className="space-y-4">
              {preview.shipping_address ? (
                <div className="rounded-lg bg-ivory p-3 text-xs text-charcoal/85">
                  <span className="font-semibold">Delivery Address: </span>
                  {preview.shipping_address}
                </div>
              ) : null}

              <div className="divide-y divide-charcoal/8">
                {preview.items.map((item) => (
                  <div key={`${item.item_code}-${item.uom}`} className="py-3 text-sm">
                    <div className="flex justify-between gap-3">
                      <div>
                        <p className="font-semibold text-charcoal">{item.item_name}</p>
                        <p className="text-xs text-charcoal/65">
                          {item.qty} {item.uom} × {formatINR(item.rate, preview.currency)}
                        </p>
                      </div>
                      <p className="font-bold text-charcoal">
                        {formatINR(item.amount, preview.currency)}
                      </p>
                    </div>
                    {item.stock_warning ? (
                      <p className="mt-1 flex items-center gap-1.5 text-xs text-amber-800">
                        <AlertTriangle className="h-3.5 w-3.5" />
                        {item.stock_warning}
                      </p>
                    ) : null}
                    {item.price_discrepancy ? (
                      <p className="mt-1 text-xs text-amber-800">
                        PO rate {formatINR(item.price_discrepancy.requested_rate)} differs from
                        authorised rate {formatINR(item.price_discrepancy.authorised_rate)}. Authorised
                        rate applies.
                      </p>
                    ) : null}
                  </div>
                ))}
              </div>

              <div className="space-y-1.5 border-t border-charcoal/10 pt-3 text-sm">
                <div className="flex justify-between">
                  <span className="text-charcoal/70">Subtotal</span>
                  <span>{formatINR(preview.net_total, preview.currency)}</span>
                </div>
                {preview.discount_amount > 0 ? (
                  <div className="flex justify-between text-forest">
                    <span>Discount</span>
                    <span>-{formatINR(preview.discount_amount, preview.currency)}</span>
                  </div>
                ) : null}
                {preview.taxes.length > 0 ? (
                  preview.taxes.map((tx, idx) => (
                    <div key={idx} className="flex justify-between text-xs text-charcoal/75">
                      <span>{tx.description}</span>
                      <span>{formatINR(tx.tax_amount, preview.currency)}</span>
                    </div>
                  ))
                ) : (
                  <p className="text-xs text-charcoal/60">
                    Applicable taxes will be verified by our sales team before submission.
                  </p>
                )}
                <div className="flex justify-between border-t border-charcoal/10 pt-2 text-base font-bold text-forest">
                  <span>Grand Total</span>
                  <span>{formatINR(preview.grand_total, preview.currency)}</span>
                </div>
              </div>

              <div className="flex gap-3 pt-2">
                <Button onClick={handleConfirm} disabled={loading} className="flex-1">
                  {loading ? "Submitting Draft..." : "Confirm Order Request"}
                </Button>
                <Link href={cartHref}>
                  <Button type="button" variant="outline">
                    Back to Cart
                  </Button>
                </Link>
              </div>
            </CardContent>
          </Card>
        )}
      </div>
    </div>
  );
}
