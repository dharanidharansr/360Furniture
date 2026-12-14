"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { type ColumnDef } from "@tanstack/react-table";
import { Eye, RotateCcw } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";
import { Badge, statusTone } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { DataTable } from "@/components/ui/data-table";
import { formatDate, formatINR, stageLabel } from "@/lib/format";
import { portalAction } from "@/lib/api-client";
import type { OrderSummaryRow } from "@/types/portal";

const FILTERS = [
  { key: "all", label: "All" },
  { key: "awaiting_approval", label: "Awaiting Approval" },
  { key: "confirmed", label: "Confirmed" },
  { key: "pending_delivery", label: "Pending Delivery" },
  { key: "completed", label: "Completed" },
  { key: "cancelled", label: "Cancelled" },
];

export function OrdersListView({
  data,
  statusFilter,
  basePath,
  cartHref,
}: {
  data: { orders: OrderSummaryRow[]; total: number; page: number; total_pages: number };
  statusFilter: string;
  basePath: string;
  cartHref: string;
}) {
  const router = useRouter();
  const [repeating, setRepeating] = useState<string | null>(null);

  async function handleRepeat(orderName: string) {
    setRepeating(orderName);
    try {
      const res = await portalAction<{ skipped?: string[] }>("orders.repeat", {
        order_name: orderName,
      });
      toast.success(`Items from ${orderName} copied to your cart`);
      if (res.skipped?.length) {
        toast.warning(`Unavailable items skipped: ${res.skipped.join(", ")}`);
      }
      router.push(cartHref);
      router.refresh();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Could not repeat order");
    } finally {
      setRepeating(null);
    }
  }

  const columns: ColumnDef<OrderSummaryRow, unknown>[] = [
    {
      accessorKey: "name",
      header: "Order Ref",
      cell: ({ row }) => (
        <Link
          href={`${basePath}/${encodeURIComponent(row.original.name)}`}
          className="font-mono text-xs font-semibold text-forest hover:underline"
        >
          {row.original.name}
        </Link>
      ),
    },
    {
      accessorKey: "transaction_date",
      header: "Order Date",
      cell: ({ row }) => formatDate(row.original.transaction_date),
    },
    {
      accessorKey: "delivery_date",
      header: "Requested Delivery",
      cell: ({ row }) => formatDate(row.original.delivery_date),
    },
    {
      accessorKey: "stage",
      header: "Status",
      cell: ({ row }) => (
        <Badge tone={statusTone(row.original.stage)}>{stageLabel(row.original.stage)}</Badge>
      ),
    },
    {
      accessorKey: "display_total",
      header: "Order Value",
      cell: ({ row }) => (
        <span className="font-semibold text-charcoal">
          {formatINR(row.original.display_total, row.original.currency)}
        </span>
      ),
    },
    {
      id: "actions",
      header: "Actions",
      cell: ({ row }) => (
        <div className="flex items-center gap-2">
          <Link href={`${basePath}/${encodeURIComponent(row.original.name)}`}>
            <Button size="sm" variant="outline">
              <Eye className="h-3.5 w-3.5" />
              View
            </Button>
          </Link>
          <Button
            size="sm"
            variant="ghost"
            disabled={repeating === row.original.name}
            onClick={() => handleRepeat(row.original.name)}
          >
            <RotateCcw className="h-3.5 w-3.5" />
            Repeat
          </Button>
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap gap-2">
        {FILTERS.map((f) => {
          const active = statusFilter === f.key;
          return (
            <Link
              key={f.key}
              href={f.key === "all" ? basePath : `${basePath}?status=${f.key}`}
              className={`rounded-full px-3.5 py-1.5 text-xs font-semibold transition-colors ${
                active
                  ? "bg-forest text-ivory"
                  : "border border-charcoal/15 bg-white text-charcoal hover:bg-sand/60"
              }`}
            >
              {f.label}
            </Link>
          );
        })}
      </div>

      <DataTable columns={columns} data={data.orders} emptyText="No orders match this filter." />

      {data.total_pages > 1 ? (
        <div className="flex items-center justify-between pt-2">
          <Button
            size="sm"
            variant="outline"
            disabled={data.page <= 1}
            onClick={() =>
              router.push(
                `${basePath}?status=${statusFilter}&page=${Math.max(1, data.page - 1)}`
              )
            }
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
            onClick={() =>
              router.push(`${basePath}?status=${statusFilter}&page=${data.page + 1}`)
            }
          >
            Next
          </Button>
        </div>
      ) : null}
    </div>
  );
}
