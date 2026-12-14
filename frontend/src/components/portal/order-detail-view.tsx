"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { ArrowLeft, CheckCircle2, Circle, RotateCcw, ShieldAlert } from "lucide-react";
import { toast } from "sonner";
import { Badge, statusTone } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ConfirmDialog } from "@/components/ui/dialog";
import { Textarea } from "@/components/ui/input";
import { formatDate, formatINR, stageLabel } from "@/lib/format";
import { portalAction } from "@/lib/api-client";

interface OrderDetailPayload {
  order: {
    name: string;
    transaction_date: string;
    delivery_date: string;
    currency: string;
    net_total: number;
    total_taxes_and_charges: number;
    discount_amount: number;
    grand_total: number;
    docstatus: number;
    status: string;
    stage: string;
    per_delivered: number;
    per_billed: number;
    billing_status: string;
    delivery_status: string;
    shipping_address: string;
    po_no?: string;
    items: {
      item_code: string;
      item_name: string;
      qty: number;
      uom: string;
      rate: number;
      amount: number;
      delivered_qty: number;
    }[];
  };
  tracking: {
    milestones: { key: string; done: boolean; date: string | null }[];
    delivery_notes: {
      name: string;
      posting_date: string;
      status: string;
      packing_approved: boolean | null;
    }[];
  };
}

const MILESTONE_LABELS: Record<string, string> = {
  received: "Order Request Received",
  approved: "Order Approved by Sales Team",
  pending_fulfilment: "Pending Fulfilment",
  partially_delivered: "Partially Delivered (Delivery Note Issued)",
  delivery_notes_completed: "Delivery Notes Completed (Physical Delivery Confirmation Pending)",
  cancelled: "Cancelled",
};

export function OrderDetailView({
  data,
  ordersHref,
  cartHref,
}: {
  data: OrderDetailPayload;
  ordersHref: string;
  cartHref: string;
}) {
  const router = useRouter();
  const { order, tracking } = data;
  const [repeating, setRepeating] = useState(false);
  const [cancelOpen, setCancelOpen] = useState(false);
  const [cancelReason, setCancelReason] = useState("");
  const [submittingCancel, setSubmittingCancel] = useState(false);

  async function handleRepeat() {
    setRepeating(true);
    try {
      await portalAction("orders.repeat", { order_name: order.name });
      toast.success("Eligible items copied to your cart with current pricing");
      router.push(cartHref);
      router.refresh();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Could not repeat order");
    } finally {
      setRepeating(false);
    }
  }

  async function handleCancellationRequest() {
    setSubmittingCancel(true);
    try {
      const res = await portalAction<{ issue: string }>("support.create", {
        category: "Cancellation Request",
        reference: order.name,
        details: cancelReason.trim() || `Cancellation request submitted for ${order.name}.`,
      });
      toast.success(`Cancellation request ${res.issue} registered for staff review`);
      setCancelOpen(false);
      setCancelReason("");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Failed to submit cancellation request");
    } finally {
      setSubmittingCancel(false);
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Link
          href={ordersHref}
          className="inline-flex items-center gap-1.5 text-sm font-medium text-forest hover:underline"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to Orders
        </Link>
        <div className="flex flex-wrap gap-2">
          <Button variant="outline" size="sm" onClick={handleRepeat} disabled={repeating}>
            <RotateCcw className="h-3.5 w-3.5" />
            {repeating ? "Copying..." : "Repeat Order"}
          </Button>
          {order.docstatus !== 2 ? (
            <Button variant="danger" size="sm" onClick={() => setCancelOpen(true)}>
              <ShieldAlert className="h-3.5 w-3.5" />
              Request Cancellation
            </Button>
          ) : null}
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-12">
        <Card className="lg:col-span-8">
          <CardHeader className="flex-row items-center justify-between">
            <div>
              <CardTitle className="font-mono text-lg text-forest">{order.name}</CardTitle>
              <p className="text-xs text-charcoal/65">
                Ordered {formatDate(order.transaction_date)} · Requested delivery{" "}
                {formatDate(order.delivery_date)}
              </p>
            </div>
            <Badge tone={statusTone(order.stage)}>{stageLabel(order.stage)}</Badge>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid gap-3 rounded-xl bg-ivory p-4 text-xs sm:grid-cols-3">
              <div>
                <span className="text-charcoal/60">Billing Status</span>
                <p className="mt-0.5 font-semibold text-charcoal">
                  {order.billing_status} ({order.per_billed.toFixed(0)}%)
                </p>
              </div>
              <div>
                <span className="text-charcoal/60">Delivery Status</span>
                <p className="mt-0.5 font-semibold text-charcoal">
                  {order.delivery_status} ({order.per_delivered.toFixed(0)}%)
                </p>
              </div>
              <div>
                <span className="text-charcoal/60">Customer PO Ref</span>
                <p className="mt-0.5 font-mono font-semibold text-charcoal">
                  {order.po_no || "Not provided"}
                </p>
              </div>
            </div>

            {order.shipping_address ? (
              <p className="text-xs text-charcoal/75">
                <span className="font-semibold text-charcoal">Delivery Address: </span>
                {order.shipping_address}
              </p>
            ) : null}

            <div className="overflow-x-auto rounded-lg border border-charcoal/10">
              <table className="w-full text-left text-sm">
                <thead className="bg-sand/50 text-xs uppercase text-charcoal/70">
                  <tr>
                    <th className="px-4 py-2.5">Product</th>
                    <th className="px-4 py-2.5 text-right">Qty</th>
                    <th className="px-4 py-2.5 text-right">Rate</th>
                    <th className="px-4 py-2.5 text-right">Amount</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-charcoal/8">
                  {order.items.map((item, idx) => (
                    <tr key={`${item.item_code}-${idx}`}>
                      <td className="px-4 py-3">
                        <p className="font-medium text-charcoal">{item.item_name}</p>
                        <p className="font-mono text-xs text-charcoal/55">{item.item_code}</p>
                      </td>
                      <td className="px-4 py-3 text-right">
                        {item.qty} {item.uom}
                      </td>
                      <td className="px-4 py-3 text-right">
                        {formatINR(item.rate, order.currency)}
                      </td>
                      <td className="px-4 py-3 text-right font-semibold">
                        {formatINR(item.amount, order.currency)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="ml-auto max-w-xs space-y-1.5 text-sm">
              <div className="flex justify-between">
                <span className="text-charcoal/70">Subtotal</span>
                <span>{formatINR(order.net_total, order.currency)}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-charcoal/70">Taxes</span>
                <span>{formatINR(order.total_taxes_and_charges, order.currency)}</span>
              </div>
              <div className="flex justify-between border-t border-charcoal/10 pt-2 text-base font-bold text-forest">
                <span>Grand Total</span>
                <span>{formatINR(order.grand_total, order.currency)}</span>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card className="lg:col-span-4">
          <CardHeader>
            <CardTitle>Verified Fulfilment Tracking</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <ul className="space-y-3">
              {tracking.milestones.map((m) => (
                <li key={m.key} className="flex items-start gap-2.5 text-sm">
                  {m.done ? (
                    <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-forest" />
                  ) : (
                    <Circle className="mt-0.5 h-4 w-4 shrink-0 text-charcoal/30" />
                  )}
                  <div>
                    <p className={m.done ? "font-medium text-charcoal" : "text-charcoal/55"}>
                      {MILESTONE_LABELS[m.key] || m.key}
                    </p>
                    {m.date ? <p className="text-xs text-charcoal/60">{formatDate(m.date)}</p> : null}
                  </div>
                </li>
              ))}
            </ul>

            {tracking.delivery_notes.length > 0 ? (
              <div className="border-t border-charcoal/10 pt-4">
                <h4 className="text-xs font-semibold uppercase tracking-wider text-charcoal/65">
                  ERPNext Delivery Notes
                </h4>
                <div className="mt-2 space-y-2">
                  {tracking.delivery_notes.map((dn) => (
                    <div key={dn.name} className="rounded-lg bg-ivory p-3 text-xs">
                      <p className="font-mono font-semibold text-charcoal">{dn.name}</p>
                      <p className="text-charcoal/70">
                        Posted {formatDate(dn.posting_date)} · {dn.status}
                        {dn.packing_approved === true
                          ? " · Packing Approved"
                          : dn.packing_approved === false
                          ? " · Packing Pending"
                          : ""}
                      </p>
                    </div>
                  ))}
                </div>
              </div>
            ) : null}

            <p className="text-[11px] leading-relaxed text-charcoal/60">
              Milestones reflect actual ERPNext Sales Order and Delivery Note records. A submitted
              Delivery Note indicates ERP dispatch documentation rather than confirmed physical
              customer receipt.
            </p>
          </CardContent>
        </Card>
      </div>

      {cancelOpen ? (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-charcoal/45 p-4">
          <div className="w-full max-w-md rounded-xl bg-ivory p-6 shadow-xl">
            <h3 className="text-lg font-semibold text-charcoal">
              Request Cancellation for {order.name}
            </h3>
            <p className="mt-1 text-xs text-charcoal/70">
              Cancellation requests are logged as support tickets for sales team review and do not
              automatically cancel ERPNext orders.
            </p>
            <Textarea
              className="mt-4"
              value={cancelReason}
              onChange={(e) => setCancelReason(e.target.value)}
              placeholder="Explain why you want to cancel this order..."
            />
            <div className="mt-4 flex justify-end gap-2">
              <Button variant="outline" onClick={() => setCancelOpen(false)} disabled={submittingCancel}>
                Close
              </Button>
              <Button variant="danger" onClick={handleCancellationRequest} disabled={submittingCancel}>
                {submittingCancel ? "Submitting..." : "Submit Request"}
              </Button>
            </div>
          </div>
        </div>
      ) : null}

      <ConfirmDialog
        open={false}
        title=""
        description=""
        onConfirm={() => null}
        onClose={() => null}
      />
    </div>
  );
}
