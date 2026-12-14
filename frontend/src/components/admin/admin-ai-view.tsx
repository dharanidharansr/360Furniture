"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { type ColumnDef } from "@tanstack/react-table";
import { RotateCw } from "lucide-react";
import { toast } from "sonner";
import { Badge, statusTone } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { DataTable } from "@/components/ui/data-table";
import { portalAction } from "@/lib/api-client";

export interface AiActivityRow {
  name: string;
  customer: string;
  channel: string;
  input_type: string;
  processing_status: string;
  sales_order: string;
  po_reference: string;
  matched_count: number;
  unresolved_count: number;
  error_message: string;
  created_at: string;
}

export function AdminAiView({
  data,
  currentStatus,
}: {
  data: { activities: AiActivityRow[]; total: number; page: number; total_pages: number };
  currentStatus?: string;
}) {
  const router = useRouter();
  const [busy, setBusy] = useState<string | null>(null);

  async function handleRetry(entryName: string) {
    setBusy(entryName);
    try {
      await portalAction("admin.aiRetry", { entry_name: entryName });
      toast.success(`Request ${entryName} requeued safely`);
      router.refresh();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Could not retry request");
    } finally {
      setBusy(null);
    }
  }

  const columns: ColumnDef<AiActivityRow, unknown>[] = [
    {
      accessorKey: "name",
      header: "Request ID",
      cell: ({ row }) => (
        <span className="font-mono text-xs font-semibold text-forest">{row.original.name}</span>
      ),
    },
    {
      accessorKey: "channel",
      header: "Channel / Input",
      cell: ({ row }) => (
        <div className="flex gap-1.5">
          <Badge tone="neutral">{row.original.channel}</Badge>
          <Badge tone="wood">{row.original.input_type}</Badge>
        </div>
      ),
    },
    {
      accessorKey: "customer",
      header: "Customer",
    },
    {
      accessorKey: "processing_status",
      header: "Status",
      cell: ({ row }) => (
        <Badge tone={statusTone(row.original.processing_status)}>
          {row.original.processing_status}
        </Badge>
      ),
    },
    {
      id: "matches",
      header: "Items",
      cell: ({ row }) => (
        <span className="text-xs">
          {row.original.matched_count} matched / {row.original.unresolved_count} unresolved
        </span>
      ),
    },
    {
      accessorKey: "sales_order",
      header: "Sales Order",
      cell: ({ row }) => (
        <span className="font-mono text-xs">{row.original.sales_order || "—"}</span>
      ),
    },
    {
      id: "actions",
      header: "Retry",
      cell: ({ row }) =>
        !row.original.sales_order &&
        row.original.channel === "Telegram" &&
        ["Error", "Open"].includes(row.original.processing_status) ? (
          <Button
            size="sm"
            variant="outline"
            disabled={busy === row.original.name}
            onClick={() => handleRetry(row.original.name)}
          >
            <RotateCw className="h-3.5 w-3.5" />
            Retry
          </Button>
        ) : (
          <span className="text-xs text-charcoal/45">—</span>
        ),
    },
  ];

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap gap-2">
        {["", "Open", "Awaiting Confirmation", "Ordered", "Error", "Cancelled"].map((st) => (
          <Button
            key={st || "all"}
            size="sm"
            variant={(currentStatus || "") === st ? "primary" : "outline"}
            onClick={() =>
              router.push(st ? `/admin/ai-activity?status=${encodeURIComponent(st)}` : "/admin/ai-activity")
            }
          >
            {st || "All"}
          </Button>
        ))}
      </div>

      <DataTable columns={columns} data={data.activities} emptyText="No AI activity records found." />
    </div>
  );
}
