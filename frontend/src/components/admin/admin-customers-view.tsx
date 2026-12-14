"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { type ColumnDef } from "@tanstack/react-table";
import { toast } from "sonner";
import { Badge, statusTone } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { DataTable } from "@/components/ui/data-table";
import { Input } from "@/components/ui/input";
import { portalAction } from "@/lib/api-client";

export interface AdminCustomerRow {
  name: string;
  customer_name: string;
  customer_group: string;
  mobile_no?: string;
  email_id?: string;
  portal_status: string;
  custom_telegram_user_id?: string;
  portal_users: string[];
}

export function AdminCustomersView({
  data,
  initialSearch,
}: {
  data: { customers: AdminCustomerRow[]; total: number; page: number; total_pages: number };
  initialSearch?: string;
}) {
  const router = useRouter();
  const [search, setSearch] = useState(initialSearch || "");
  const [tgMap, setTgMap] = useState<Record<string, string>>(
    Object.fromEntries(data.customers.map((c) => [c.name, c.custom_telegram_user_id || ""]))
  );
  const [busy, setBusy] = useState<string | null>(null);

  async function saveCustomer(name: string, patch: { portal_status?: string; telegram_user_id?: string }) {
    setBusy(name);
    try {
      await portalAction("admin.customerUpdate", { customer_name: name, ...patch });
      toast.success(`Updated ${name}`);
      router.refresh();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Update failed");
    } finally {
      setBusy(null);
    }
  }

  const columns: ColumnDef<AdminCustomerRow, unknown>[] = [
    {
      accessorKey: "customer_name",
      header: "Customer",
      cell: ({ row }) => (
        <div>
          <p className="font-semibold text-charcoal">{row.original.customer_name}</p>
          <p className="font-mono text-[11px] text-charcoal/55">{row.original.name}</p>
        </div>
      ),
    },
    {
      accessorKey: "email_id",
      header: "Contact / Portal User",
      cell: ({ row }) => (
        <div className="text-xs">
          <p>{row.original.portal_users[0] || row.original.email_id || "No portal user"}</p>
          <p className="text-charcoal/60">{row.original.mobile_no || "No phone"}</p>
        </div>
      ),
    },
    {
      accessorKey: "portal_status",
      header: "Portal Status",
      cell: ({ row }) => (
        <div className="flex items-center gap-2">
          <Badge tone={statusTone(row.original.portal_status)}>{row.original.portal_status}</Badge>
          {row.original.portal_status === "Approved" ? (
            <Button
              size="sm"
              variant="outline"
              disabled={busy === row.original.name}
              onClick={() => saveCustomer(row.original.name, { portal_status: "Suspended" })}
            >
              Suspend
            </Button>
          ) : null}
        </div>
      ),
    },
    {
      id: "telegram",
      header: "Telegram User ID",
      cell: ({ row }) => (
        <div className="flex items-center gap-1.5">
          <Input
            className="h-8 w-32 font-mono text-xs"
            value={tgMap[row.original.name] ?? ""}
            onChange={(e) =>
              setTgMap((prev) => ({ ...prev, [row.original.name]: e.target.value }))
            }
            placeholder="Numeric ID"
          />
          <Button
            size="sm"
            variant="outline"
            disabled={busy === row.original.name}
            onClick={() =>
              saveCustomer(row.original.name, { telegram_user_id: tgMap[row.original.name] ?? "" })
            }
          >
            Save
          </Button>
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-5">
      <div className="rounded-lg border border-sand bg-ivory px-4 py-3 text-xs text-charcoal/80">
        Customer and dealer registration approvals and rejections are managed exclusively in{" "}
        <span className="font-semibold text-forest">ERPNext Desk → Portal Registration</span> by a
        Sales Manager or System Manager.
      </div>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          router.push(
            search.trim() ? `/admin/customers?search=${encodeURIComponent(search.trim())}` : "/admin/customers"
          );
        }}
        className="flex gap-2"
      >
        <Input
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search customer name, ID, email, phone..."
          className="max-w-md"
        />
        <Button type="submit">Search</Button>
      </form>

      <DataTable columns={columns} data={data.customers} emptyText="No customers found." />
    </div>
  );
}
