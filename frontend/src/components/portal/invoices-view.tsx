"use client";

import { useRouter } from "next/navigation";
import { type ColumnDef } from "@tanstack/react-table";
import { Download } from "lucide-react";
import { Badge, statusTone } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { DataTable } from "@/components/ui/data-table";
import { formatDate, formatINR } from "@/lib/format";
import type { InvoiceRow } from "@/types/portal";

export function InvoicesView({
  data,
  basePath,
}: {
  data: { invoices: InvoiceRow[]; total: number; page: number; total_pages: number };
  basePath: string;
}) {
  const router = useRouter();

  const columns: ColumnDef<InvoiceRow, unknown>[] = [
    {
      accessorKey: "name",
      header: "Invoice Ref",
      cell: ({ row }) => (
        <span className="font-mono text-xs font-semibold text-forest">{row.original.name}</span>
      ),
    },
    {
      accessorKey: "posting_date",
      header: "Invoice Date",
      cell: ({ row }) => formatDate(row.original.posting_date),
    },
    {
      accessorKey: "due_date",
      header: "Due Date",
      cell: ({ row }) => formatDate(row.original.due_date),
    },
    {
      accessorKey: "display_total",
      header: "Total",
      cell: ({ row }) => formatINR(row.original.display_total, row.original.currency),
    },
    {
      accessorKey: "paid_amount",
      header: "Paid",
      cell: ({ row }) => formatINR(row.original.paid_amount, row.original.currency),
    },
    {
      accessorKey: "outstanding_amount",
      header: "Outstanding",
      cell: ({ row }) => (
        <span className="font-semibold">
          {formatINR(row.original.outstanding_amount, row.original.currency)}
        </span>
      ),
    },
    {
      accessorKey: "status",
      header: "Status",
      cell: ({ row }) => (
        <Badge tone={statusTone(row.original.status || "Submitted")}>
          {row.original.status || "Submitted"}
        </Badge>
      ),
    },
    {
      id: "pdf",
      header: "PDF",
      cell: ({ row }) => (
        <a href={`/api/invoices/${encodeURIComponent(row.original.name)}/pdf`}>
          <Button size="sm" variant="outline">
            <Download className="h-3.5 w-3.5" />
            Download PDF
          </Button>
        </a>
      ),
    },
  ];

  return (
    <div className="space-y-4">
      <DataTable columns={columns} data={data.invoices} emptyText="No submitted invoices found." />

      {data.total_pages > 1 ? (
        <div className="flex items-center justify-between pt-2">
          <Button
            size="sm"
            variant="outline"
            disabled={data.page <= 1}
            onClick={() => router.push(`${basePath}?page=${Math.max(1, data.page - 1)}`)}
          >
            Previous
          </Button>
          <span className="text-xs text-charcoal/70">
            Page {data.page} of {data.total_pages}
          </span>
          <Button
            size="sm"
            variant="outline"
            disabled={data.page >= data.total_pages}
            onClick={() => router.push(`${basePath}?page=${data.page + 1}`)}
          >
            Next
          </Button>
        </div>
      ) : null}
    </div>
  );
}
