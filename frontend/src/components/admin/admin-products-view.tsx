"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { toast } from "sonner";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input, Select } from "@/components/ui/input";
import { erpImageUrl, formatINR } from "@/lib/format";
import { portalAction } from "@/lib/api-client";

export interface AdminProductRow {
  item_code: string;
  item_name: string;
  item_group: string;
  stock_uom: string;
  image: string | null;
  published: number;
  featured: number;
  public_description: string;
  retail_rate: number | null;
  wholesale_rate: number | null;
}

export function AdminProductsView({
  data,
  initialFilters,
}: {
  data: {
    items: AdminProductRow[];
    total: number;
    page: number;
    total_pages: number;
    item_groups: string[];
  };
  initialFilters: { search?: string; item_group?: string };
}) {
  const router = useRouter();
  const [search, setSearch] = useState(initialFilters.search || "");
  const [group, setGroup] = useState(initialFilters.item_group || "");
  const [busy, setBusy] = useState<string | null>(null);

  function filter(pg = 1) {
    const p = new URLSearchParams();
    if (search.trim()) p.set("search", search.trim());
    if (group) p.set("item_group", group);
    if (pg > 1) p.set("page", String(pg));
    const qs = p.toString();
    router.push(qs ? `/admin/products?${qs}` : "/admin/products");
  }

  async function toggle(itemCode: string, patch: { published?: number; featured?: number }) {
    setBusy(itemCode);
    try {
      await portalAction("admin.productUpdate", { item_code: itemCode, ...patch });
      toast.success(`Updated ${itemCode}`);
      router.refresh();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Could not update item");
    } finally {
      setBusy(null);
    }
  }

  async function uploadImage(itemCode: string, file: File) {
    setBusy(itemCode);
    try {
      const form = new FormData();
      form.append("item_code", itemCode);
      form.append("file", file);
      const res = await fetch("/api/admin/upload-product-image", { method: "POST", body: form });
      const payload = (await res.json()) as { error?: string };
      if (!res.ok) {
        toast.error(payload.error || "Image upload failed");
        return;
      }
      toast.success(`Image updated for ${itemCode}`);
      router.refresh();
    } finally {
      setBusy(null);
    }
  }

  return (
    <div className="space-y-6">
      <form
        onSubmit={(e) => {
          e.preventDefault();
          filter(1);
        }}
        className="flex flex-wrap gap-3"
      >
        <Input
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search item code or name..."
          className="max-w-sm"
        />
        <Select value={group} onChange={(e) => setGroup(e.target.value)} className="max-w-xs">
          <option value="">All Categories</option>
          {data.item_groups.map((g) => (
            <option key={g} value={g}>
              {g}
            </option>
          ))}
        </Select>
        <Button type="submit">Filter</Button>
      </form>

      <div className="grid gap-4">
        {data.items.map((item) => {
          const img = erpImageUrl(item.image);
          return (
            <Card key={item.item_code}>
              <CardContent className="flex flex-col gap-4 p-4 sm:flex-row sm:items-center sm:justify-between">
                <div className="flex items-center gap-4">
                  <div className="flex h-16 w-20 shrink-0 items-center justify-center overflow-hidden rounded-lg bg-sand/50 text-[10px] font-mono">
                    {img ? (
                      // eslint-disable-next-line @next/next/no-img-element
                      <img src={img} alt={item.item_name} className="h-full w-full object-cover" />
                    ) : (
                      item.item_code
                    )}
                  </div>
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-mono text-xs text-charcoal/60">{item.item_code}</span>
                      <Badge tone={item.published ? "forest" : "neutral"}>
                        {item.published ? "Published" : "Hidden"}
                      </Badge>
                      {item.featured ? <Badge tone="wood">Featured</Badge> : null}
                    </div>
                    <p className="font-semibold text-charcoal">{item.item_name}</p>
                    <p className="text-xs text-charcoal/65">
                      {item.item_group} · Retail:{" "}
                      {item.retail_rate != null ? formatINR(item.retail_rate) : "N/A"} · Wholesale:{" "}
                      {item.wholesale_rate != null ? formatINR(item.wholesale_rate) : "N/A"}
                    </p>
                  </div>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <Button
                    size="sm"
                    variant={item.published ? "outline" : "primary"}
                    disabled={busy === item.item_code}
                    onClick={() => toggle(item.item_code, { published: item.published ? 0 : 1 })}
                  >
                    {item.published ? "Unpublish" : "Publish"}
                  </Button>
                  <Button
                    size="sm"
                    variant={item.featured ? "wood" : "outline"}
                    disabled={busy === item.item_code}
                    onClick={() => toggle(item.item_code, { featured: item.featured ? 0 : 1 })}
                  >
                    {item.featured ? "Unfeature" : "Feature"}
                  </Button>
                  <label className="cursor-pointer rounded-lg border border-charcoal/20 px-3 py-1.5 text-xs font-medium hover:bg-sand/50">
                    Upload Photo
                    <input
                      type="file"
                      accept="image/*"
                      className="hidden"
                      onChange={(e) => {
                        const f = e.target.files?.[0];
                        if (f) uploadImage(item.item_code, f);
                      }}
                    />
                  </label>
                </div>
              </CardContent>
            </Card>
          );
        })}
      </div>

      {data.total_pages > 1 ? (
        <div className="flex items-center justify-between">
          <Button
            size="sm"
            variant="outline"
            disabled={data.page <= 1}
            onClick={() => filter(data.page - 1)}
          >
            Previous
          </Button>
          <span className="text-xs text-charcoal/70">
            Page {data.page} of {data.total_pages} ({data.total} items)
          </span>
          <Button
            size="sm"
            variant="outline"
            disabled={data.page >= data.total_pages}
            onClick={() => filter(data.page + 1)}
          >
            Next
          </Button>
        </div>
      ) : null}
    </div>
  );
}
