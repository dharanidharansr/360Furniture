"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { type ColumnDef } from "@tanstack/react-table";
import { toast } from "sonner";
import { Badge, statusTone } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { DataTable } from "@/components/ui/data-table";
import { Input, Select } from "@/components/ui/input";
import { portalAction } from "@/lib/api-client";

export interface AdminDealerRow {
  name: string;
  customer_name: string;
  customer_group: string;
  default_price_list?: string;
  mobile_no?: string;
  email_id?: string;
  portal_status: string;
  portal_users: string[];
}

export function AdminDealersView({
  data,
  initialSearch,
}: {
  data: {
    dealers: AdminDealerRow[];
    price_lists: string[];
    customer_groups: string[];
  };
  initialSearch?: string;
}) {
  const router = useRouter();
  const [search, setSearch] = useState(initialSearch || "");
  const [priceChoice, setPriceChoice] = useState<Record<string, string>>(
    Object.fromEntries(data.dealers.map((d) => [d.name, d.default_price_list || "Wholesale Selling"]))
  );
  const [busy, setBusy] = useState<string | null>(null);

  async function handleAction(
    name: string,
    action: "suspend" | "update_commercial",
    priceList?: string
  ) {
    setBusy(name);
    try {
      await portalAction("admin.dealerManage", {
        customer_name: name,
        action,
        price_list: priceList,
      });
      toast.success(`Dealer ${name} updated`);
      router.refresh();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Dealer action failed");
    } finally {
      setBusy(null);
    }
  }

  const columns: ColumnDef<AdminDealerRow, unknown>[] = [
    {
      accessorKey: "customer_name",
      header: "Dealer Business",
      cell: ({ row }) => (
        <div>
          <p className="font-semibold text-charcoal">{row.original.customer_name}</p>
          <p className="text-xs text-charcoal/60">
            {row.original.customer_group} · {row.original.portal_users[0] || row.original.email_id || ""}
          </p>
        </div>
      ),
    },
    {
      accessorKey: "portal_status",
      header: "Status",
      cell: ({ row }) => (
        <Badge tone={statusTone(row.original.portal_status)}>{row.original.portal_status}</Badge>
      ),
    },
    {
      id: "price_list",
      header: "Wholesale Price List",
      cell: ({ row }) => (
        <div className="flex items-center gap-2">
          <Select
            className="h-8 w-44 text-xs"
            value={priceChoice[row.original.name] || "Wholesale Selling"}
            onChange={(e) =>
              setPriceChoice((prev) => ({ ...prev, [row.original.name]: e.target.value }))
            }
          >
            {data.price_lists.map((pl) => (
              <option key={pl} value={pl}>
                {pl}
              </option>
            ))}
          </Select>
          <Button
            size="sm"
            variant="outline"
            disabled={busy === row.original.name}
            onClick={() =>
              handleAction(row.original.name, "update_commercial", priceChoice[row.original.name])
            }
          >
            Assign
          </Button>
        </div>
      ),
    },
    {
      id: "actions",
      header: "Account Control",
      cell: ({ row }) => (
        <div className="flex flex-wrap items-center gap-1.5">
          {row.original.portal_status === "Approved" ? (
            <Button
              size="sm"
              variant="danger"
              disabled={busy === row.original.name}
              onClick={() => handleAction(row.original.name, "suspend")}
            >
              Suspend
            </Button>
          ) : (
            <span className="text-xs text-charcoal/65">Managed in ERPNext Desk</span>
          )}
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-5">
      <div className="rounded-lg border border-sand bg-ivory px-4 py-3 text-xs text-charcoal/80">
        Dealer registration approvals and rejections are managed exclusively in{" "}
        <span className="font-semibold text-forest">ERPNext Desk → Portal Registration</span> by a
        Sales Manager or System Manager.
      </div>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          router.push(
            search.trim() ? `/admin/dealers?search=${encodeURIComponent(search.trim())}` : "/admin/dealers"
          );
        }}
        className="flex gap-2"
      >
        <Input
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search dealer business name, email..."
          className="max-w-md"
        />
        <Button type="submit">Search</Button>
      </form>

      <DataTable columns={columns} data={data.dealers} emptyText="No dealers found." />
    </div>
  );
}
