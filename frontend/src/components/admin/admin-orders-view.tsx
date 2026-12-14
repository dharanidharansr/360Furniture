"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { type ColumnDef } from "@tanstack/react-table";
import { Check, Eye, XCircle } from "lucide-react";
import { toast } from "sonner";
import { Badge, statusTone } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ConfirmDialog } from "@/components/ui/dialog";
import { DataTable } from "@/components/ui/data-table";
import { Input, Select, Textarea } from "@/components/ui/input";
import { formatDate, formatINR } from "@/lib/format";
import { portalAction } from "@/lib/api-client";

export interface AdminOrderRow {
  name: string;
  customer: string;
  customer_name: string;
  transaction_date: string;
  delivery_date: string;
  currency: string;
  grand_total: number;
  docstatus: number;
  status: string;
  per_delivered: number;
  per_billed: number;
  po_no: string;
  channel: string;
}

interface AdminOrderDetail extends AdminOrderRow {
  selling_price_list: string;
  net_total: number;
  total_taxes_and_charges: number;
  shipping_address: string;
  terms: string;
  commerce_request: string;
  items: {
    item_code: string;
    item_name: string;
    qty: number;
    uom: string;
    rate: number;
    amount: number;
  }[];
}

export function AdminOrdersView({
  data,
  initialFilters,
}: {
  data: { orders: AdminOrderRow[]; total: number; page: number; total_pages: number };
  initialFilters: { channel?: string; status?: string; search?: string };
}) {
  const router = useRouter();
  const [search, setSearch] = useState(initialFilters.search || "");
  const [channel, setChannel] = useState(initialFilters.channel || "");
  const [status, setStatus] = useState(initialFilters.status || "");
  const [selected, setSelected] = useState<AdminOrderDetail | null>(null);
  const [confirmSubmitOrder, setConfirmSubmitOrder] = useState<string | null>(null);
  const [confirmCancelOrder, setConfirmCancelOrder] = useState<string | null>(null);
  const [revisionNote, setRevisionNote] = useState("");
  const [busy, setBusy] = useState(false);

  function applyFilters(nextPage = 1) {
    const p = new URLSearchParams();
    if (search.trim()) p.set("search", search.trim());
    if (channel) p.set("channel", channel);
    if (status) p.set("status", status);
    if (nextPage > 1) p.set("page", String(nextPage));
    const qs = p.toString();
    router.push(qs ? `/admin/orders?${qs}` : "/admin/orders");
  }

  async function inspectOrder(orderName: string) {
    try {
      const detail = await portalAction<AdminOrderDetail>("admin.orderDetail", {
        order_name: orderName,
      });
      setSelected(detail);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Could not load order");
    }
  }

  async function performAction(orderName: string, action: "approve_submit" | "cancel" | "request_revision") {
    setBusy(true);
    try {
      await portalAction("admin.orderAction", {
        order_name: orderName,
        action,
        reason: revisionNote || undefined,
      });
      toast.success(
        action === "approve_submit"
          ? `Order ${orderName} approved & submitted`
          : action === "cancel"
          ? `Order ${orderName} cancelled`
          : "Revision note logged"
      );
      setConfirmSubmitOrder(null);
      setConfirmCancelOrder(null);
      setRevisionNote("");
      setSelected(null);
      router.refresh();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Action failed");
    } finally {
      setBusy(false);
    }
  }

  const columns: ColumnDef<AdminOrderRow, unknown>[] = [
    {
      accessorKey: "name",
      header: "Sales Order",
      cell: ({ row }) => (
        <div>
          <p className="font-mono text-xs font-semibold text-forest">{row.original.name}</p>
          {row.original.po_no ? (
            <p className="text-[11px] text-charcoal/60">PO: {row.original.po_no}</p>
          ) : null}
        </div>
      ),
    },
    {
      accessorKey: "customer_name",
      header: "Customer",
      cell: ({ row }) => (
        <div>
          <p className="font-medium text-charcoal">{row.original.customer_name}</p>
          <p className="text-[11px] text-charcoal/55">{row.original.customer}</p>
        </div>
      ),
    },
    {
      accessorKey: "channel",
      header: "Channel",
      cell: ({ row }) => <Badge tone="wood">{row.original.channel}</Badge>,
    },
    {
      accessorKey: "delivery_date",
      header: "Req. Delivery",
      cell: ({ row }) => formatDate(row.original.delivery_date),
    },
    {
      accessorKey: "status",
      header: "Status",
      cell: ({ row }) => (
        <Badge tone={statusTone(row.original.docstatus === 0 ? "draft" : row.original.status)}>
          {row.original.docstatus === 0 ? "Draft (Awaiting Approval)" : row.original.status}
        </Badge>
      ),
    },
    {
      accessorKey: "grand_total",
      header: "Total",
      cell: ({ row }) => (
        <span className="font-semibold">
          {formatINR(row.original.grand_total, row.original.currency)}
        </span>
      ),
    },
    {
      id: "actions",
      header: "Actions",
      cell: ({ row }) => (
        <div className="flex flex-wrap gap-1.5">
          <Button size="sm" variant="outline" onClick={() => inspectOrder(row.original.name)}>
            <Eye className="h-3.5 w-3.5" />
            Review
          </Button>
          {row.original.docstatus === 0 ? (
            <Button
              size="sm"
              onClick={() => setConfirmSubmitOrder(row.original.name)}
            >
              <Check className="h-3.5 w-3.5" />
              Approve
            </Button>
          ) : null}
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <form
        onSubmit={(e) => {
          e.preventDefault();
          applyFilters(1);
        }}
        className="grid gap-3 rounded-xl border border-charcoal/10 bg-white p-4 sm:grid-cols-4"
      >
        <Input
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search order ID, customer, PO..."
        />
        <Select value={channel} onChange={(e) => setChannel(e.target.value)}>
          <option value="">All Channels</option>
          <option value="Customer Portal">Customer Portal</option>
          <option value="Dealer Portal">Dealer Portal</option>
          <option value="Telegram">Telegram</option>
          <option value="ERPNext">ERPNext</option>
        </Select>
        <Select value={status} onChange={(e) => setStatus(e.target.value)}>
          <option value="">All Statuses</option>
          <option value="draft">Draft (Awaiting Approval)</option>
          <option value="submitted">Submitted</option>
          <option value="cancelled">Cancelled</option>
        </Select>
        <Button type="submit">Filter Orders</Button>
      </form>

      <DataTable columns={columns} data={data.orders} emptyText="No matching orders." />

      {data.total_pages > 1 ? (
        <div className="flex items-center justify-between">
          <Button
            size="sm"
            variant="outline"
            disabled={data.page <= 1}
            onClick={() => applyFilters(data.page - 1)}
          >
            Previous
          </Button>
          <span className="text-xs text-charcoal/70">
            Page {data.page} of {data.total_pages} ({data.total} orders)
          </span>
          <Button
            size="sm"
            variant="outline"
            disabled={data.page >= data.total_pages}
            onClick={() => applyFilters(data.page + 1)}
          >
            Next
          </Button>
        </div>
      ) : null}

      {selected ? (
        <Card className="border-forest/30 bg-white">
          <CardHeader className="flex-row items-center justify-between">
            <div>
              <CardTitle className="font-mono text-forest">{selected.name}</CardTitle>
              <p className="text-xs text-charcoal/65">
                {selected.customer_name} · {selected.channel} · Price List: {selected.selling_price_list}
              </p>
            </div>
            <Button size="sm" variant="ghost" onClick={() => setSelected(null)}>
              Close
            </Button>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="overflow-x-auto rounded-lg border border-charcoal/10">
              <table className="w-full text-left text-sm">
                <thead className="bg-sand/50 text-xs uppercase">
                  <tr>
                    <th className="px-4 py-2">Item</th>
                    <th className="px-4 py-2 text-right">Qty</th>
                    <th className="px-4 py-2 text-right">Rate</th>
                    <th className="px-4 py-2 text-right">Amount</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-charcoal/8">
                  {selected.items.map((it, i) => (
                    <tr key={i}>
                      <td className="px-4 py-2.5">
                        {it.item_name}{" "}
                        <span className="font-mono text-xs text-charcoal/55">({it.item_code})</span>
                      </td>
                      <td className="px-4 py-2.5 text-right">
                        {it.qty} {it.uom}
                      </td>
                      <td className="px-4 py-2.5 text-right">{formatINR(it.rate, selected.currency)}</td>
                      <td className="px-4 py-2.5 text-right font-semibold">
                        {formatINR(it.amount, selected.currency)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="flex flex-wrap items-end justify-between gap-4 border-t border-charcoal/10 pt-4">
              <div className="flex-1 space-y-2">
                <label className="block text-xs font-semibold">Revision / Staff Comment</label>
                <div className="flex gap-2">
                  <Textarea
                    rows={2}
                    value={revisionNote}
                    onChange={(e) => setRevisionNote(e.target.value)}
                    placeholder="Optional note for sales revision or internal audit..."
                  />
                  <Button
                    type="button"
                    variant="outline"
                    disabled={busy}
                    onClick={() => performAction(selected.name, "request_revision")}
                  >
                    Save Note
                  </Button>
                </div>
              </div>
              <div className="flex gap-2">
                {selected.docstatus === 0 ? (
                  <Button onClick={() => setConfirmSubmitOrder(selected.name)} disabled={busy}>
                    <Check className="h-4 w-4" />
                    Approve &amp; Submit SO
                  </Button>
                ) : null}
                {selected.docstatus === 1 ? (
                  <Button
                    variant="danger"
                    onClick={() => setConfirmCancelOrder(selected.name)}
                    disabled={busy}
                  >
                    <XCircle className="h-4 w-4" />
                    Cancel Order
                  </Button>
                ) : null}
              </div>
            </div>
          </CardContent>
        </Card>
      ) : null}

      <ConfirmDialog
        open={Boolean(confirmSubmitOrder)}
        title={`Approve and Submit ${confirmSubmitOrder}?`}
        description="This submits the draft Sales Order in ERPNext using standard validation and permissions."
        confirmLabel="Approve & Submit"
        loading={busy}
        onConfirm={() => confirmSubmitOrder && performAction(confirmSubmitOrder, "approve_submit")}
        onClose={() => setConfirmSubmitOrder(null)}
      />

      <ConfirmDialog
        open={Boolean(confirmCancelOrder)}
        title={`Cancel Sales Order ${confirmCancelOrder}?`}
        description="Cancelling a submitted Sales Order updates ERPNext document status to Cancelled."
        confirmLabel="Confirm Cancel"
        confirmVariant="danger"
        loading={busy}
        onConfirm={() => confirmCancelOrder && performAction(confirmCancelOrder, "cancel")}
        onClose={() => setConfirmCancelOrder(null)}
      />
    </div>
  );
}
