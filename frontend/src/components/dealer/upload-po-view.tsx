"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { AlertTriangle, ArrowRight, FileUp, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { Badge, statusTone } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Select } from "@/components/ui/input";
import { formatINR } from "@/lib/format";
import { portalAction } from "@/lib/api-client";
import type { ProductSummary } from "@/types/portal";

interface ExtractedLine {
  original_description: string;
  item_code: string | null;
  item_name: string;
  quantity: number;
  uom: string;
  requested_rate: number | null;
  authorised_rate: number | null;
  currency: string;
  price_discrepancy: boolean;
  matching_status: "Matched" | "Unresolved";
}

interface ExtractedPO {
  document_customer: string;
  po_reference: string;
  po_date: string;
  delivery_date: string;
  instructions: string;
  clarification: string;
  items: ExtractedLine[];
}

export function UploadPoView({ products }: { products: ProductSummary[] }) {
  const router = useRouter();
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [poData, setPoData] = useState<ExtractedPO | null>(null);
  const [saving, setSaving] = useState(false);

  async function handleExtract(e: React.FormEvent) {
    e.preventDefault();
    if (!file) {
      toast.error("Please select a PDF Purchase Order");
      return;
    }
    setUploading(true);
    try {
      const form = new FormData();
      form.append("file", file);
      const res = await fetch("/api/dealer/upload-po", { method: "POST", body: form });
      const payload = (await res.json()) as { data?: ExtractedPO; error?: string };
      if (!res.ok || !payload.data) {
        toast.error(payload.error || "PDF extraction failed");
        return;
      }
      setPoData(payload.data);
      toast.success("Purchase Order extracted for your review");
    } catch {
      toast.error("Network error while extracting Purchase Order");
    } finally {
      setUploading(false);
    }
  }

  function updateItem(idx: number, patch: Partial<ExtractedLine>) {
    setPoData((prev) =>
      prev
        ? {
            ...prev,
            items: prev.items.map((row, i) => (i === idx ? { ...row, ...patch } : row)),
          }
        : null
    );
  }

  function removeItem(idx: number) {
    setPoData((prev) =>
      prev ? { ...prev, items: prev.items.filter((_, i) => i !== idx) } : null
    );
  }

  async function handleConfirmIntoCart() {
    if (!poData) return;
    const unresolved = poData.items.filter((i) => !i.item_code || i.quantity <= 0);
    if (unresolved.length > 0) {
      toast.error("Please match every product line to an ERPNext Item before continuing.");
      return;
    }
    setSaving(true);
    try {
      await portalAction("cart.bulkSet", {
        items_json: JSON.stringify(
          poData.items.map((i) => ({
            item_code: i.item_code,
            quantity: i.quantity,
            uom: i.uom,
            requested_rate: i.requested_rate,
            original_product_description: i.original_description,
          }))
        ),
        replace: 1,
      });
      toast.success("PO lines loaded into checkout");
      router.push("/dealer/checkout");
      router.refresh();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Could not save PO lines");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="space-y-6">
      <Card>
        <CardHeader>
          <CardTitle>Upload Purchase Order PDF</CardTitle>
          <p className="text-xs text-charcoal/70">
            Uses Furniture360&apos;s shared Gemini AI extractor (max 10 MB, 1–20 pages). Authorised
            ERPNext wholesale rates always take precedence over requested PO prices.
          </p>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleExtract} className="flex flex-col gap-4 sm:flex-row sm:items-center">
            <Input
              type="file"
              accept="application/pdf,.pdf"
              onChange={(e) => setFile(e.target.files?.[0] || null)}
            />
            <Button type="submit" disabled={uploading || !file}>
              <FileUp className="h-4 w-4" />
              {uploading ? "Extracting with Gemini..." : "Extract PO Details"}
            </Button>
          </form>
        </CardContent>
      </Card>

      {poData ? (
        <Card className="border-forest/25">
          <CardHeader>
            <CardTitle>Review Extracted Purchase Order</CardTitle>
            <div className="mt-2 grid gap-3 text-xs sm:grid-cols-4">
              <div>
                <span className="text-charcoal/60">PO Reference</span>
                <p className="font-mono font-semibold">{poData.po_reference || "Not found"}</p>
              </div>
              <div>
                <span className="text-charcoal/60">PO Date</span>
                <p className="font-semibold">{poData.po_date || "Not found"}</p>
              </div>
              <div>
                <span className="text-charcoal/60">Requested Delivery</span>
                <p className="font-semibold">{poData.delivery_date || "To be selected"}</p>
              </div>
              <div>
                <span className="text-charcoal/60">Customer on PDF</span>
                <p className="font-semibold">{poData.document_customer || "Not specified"}</p>
              </div>
            </div>
            {poData.clarification ? (
              <p className="mt-2 rounded-lg bg-amber-50 p-3 text-xs text-amber-900">
                AI Note: {poData.clarification}
              </p>
            ) : null}
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="divide-y divide-charcoal/10">
              {poData.items.map((row, idx) => (
                <div key={idx} className="grid items-center gap-3 py-4 md:grid-cols-12">
                  <div className="md:col-span-5">
                    <p className="text-xs text-charcoal/60">
                      PDF Description: {row.original_description}
                    </p>
                    <Select
                      className="mt-1.5"
                      value={row.item_code || ""}
                      onChange={(e) => {
                        const chosen = products.find((p) => p.item_code === e.target.value);
                        updateItem(idx, {
                          item_code: e.target.value || null,
                          item_name: chosen?.item_name || row.original_description,
                          authorised_rate: chosen?.rate ?? null,
                          matching_status: e.target.value ? "Matched" : "Unresolved",
                        });
                      }}
                    >
                      <option value="">-- Select Matching Product --</option>
                      {products.map((p) => (
                        <option key={p.item_code} value={p.item_code}>
                          {p.item_code} — {p.item_name} ({p.rate ? formatINR(p.rate) : "N/A"})
                        </option>
                      ))}
                    </Select>
                  </div>

                  <div className="md:col-span-2">
                    <label className="text-[11px] text-charcoal/60">Quantity</label>
                    <Input
                      type="number"
                      min={1}
                      max={10000}
                      value={row.quantity}
                      onChange={(e) =>
                        updateItem(idx, {
                          quantity: Math.max(1, Math.min(10000, Number(e.target.value) || 1)),
                        })
                      }
                    />
                  </div>

                  <div className="md:col-span-4">
                    <Badge tone={statusTone(row.matching_status)}>{row.matching_status}</Badge>
                    <p className="mt-1 text-xs text-charcoal/75">
                      Authorised:{" "}
                      <strong>
                        {row.authorised_rate != null ? formatINR(row.authorised_rate) : "Select product"}
                      </strong>
                      {row.requested_rate != null
                        ? ` · Requested: ${formatINR(row.requested_rate)}`
                        : ""}
                    </p>
                    {row.price_discrepancy ? (
                      <p className="mt-0.5 flex items-center gap-1 text-xs text-amber-800">
                        <AlertTriangle className="h-3.5 w-3.5" />
                        Price discrepancy: ERPNext authorised rate applies
                      </p>
                    ) : null}
                  </div>

                  <div className="text-right md:col-span-1">
                    <button
                      type="button"
                      onClick={() => removeItem(idx)}
                      className="rounded p-2 text-red-700 hover:bg-red-50"
                      aria-label="Remove extracted line"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </div>
              ))}
            </div>

            <div className="flex justify-end pt-2">
              <Button onClick={handleConfirmIntoCart} disabled={saving || !poData.items.length}>
                {saving ? "Applying to Cart..." : "Review & Proceed to Checkout"}
                <ArrowRight className="h-4 w-4" />
              </Button>
            </div>
          </CardContent>
        </Card>
      ) : null}
    </div>
  );
}
