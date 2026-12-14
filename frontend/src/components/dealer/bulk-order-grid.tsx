"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { ArrowRight, Plus, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { Badge, statusTone } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Select } from "@/components/ui/input";
import { availabilityText, formatINR } from "@/lib/format";
import { portalAction } from "@/lib/api-client";
import type { ProductSummary } from "@/types/portal";

interface BulkLine {
  item_code: string;
  quantity: number;
}

export function BulkOrderGrid({ products }: { products: ProductSummary[] }) {
  const router = useRouter();
  const byCode = new Map(products.map((p) => [p.item_code, p]));
  const [lines, setLines] = useState<BulkLine[]>([{ item_code: products[0]?.item_code || "", quantity: 5 }]);
  const [quickPaste, setQuickPaste] = useState("");
  const [submitting, setSubmitting] = useState(false);

  function updateLine(idx: number, patch: Partial<BulkLine>) {
    setLines((prev) => prev.map((row, i) => (i === idx ? { ...row, ...patch } : row)));
  }

  function addRow() {
    setLines((prev) => [...prev, { item_code: products[0]?.item_code || "", quantity: 1 }]);
  }

  function removeRow(idx: number) {
    setLines((prev) => prev.filter((_, i) => i !== idx));
  }

  function handleQuickImport() {
    const imported: BulkLine[] = [];
    for (const rawLine of quickPaste.split(/\r?\n/)) {
      const cleaned = rawLine.trim();
      if (!cleaned) continue;
      const parts = cleaned.split(/[\s,;]+/);
      const code = parts[0].toUpperCase();
      const qty = Number(parts[1] || 1);
      if (byCode.has(code) && qty > 0 && qty <= 10000) {
        imported.push({ item_code: code, quantity: qty });
      }
    }
    if (!imported.length) {
      toast.error("No valid Item Codes found. Format: F360-DC-001 10");
      return;
    }
    setLines(imported);
    setQuickPaste("");
    toast.success(`Loaded ${imported.length} item lines`);
  }

  const totalEstimate = lines.reduce((sum, l) => {
    const p = byCode.get(l.item_code);
    return sum + (p?.rate ? p.rate * l.quantity : 0);
  }, 0);

  async function handleProceedToCheckout() {
    const valid = lines.filter((l) => l.item_code && l.quantity > 0);
    if (!valid.length) {
      toast.error("Add at least one product line.");
      return;
    }
    setSubmitting(true);
    try {
      await portalAction("cart.bulkSet", {
        items_json: JSON.stringify(valid),
        replace: 1,
      });
      toast.success("Bulk order loaded into cart");
      router.push("/dealer/checkout");
      router.refresh();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Failed to save bulk order");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="space-y-6">
      <Card>
        <CardHeader>
          <CardTitle>Quick Item Code Entry</CardTitle>
          <p className="text-xs text-charcoal/65">
            Paste lines like <code>F360-DC-001 12</code> or <code>F360-DT-001, 4</code> to populate
            the order table immediately.
          </p>
        </CardHeader>
        <CardContent className="flex flex-col gap-3 sm:flex-row">
          <textarea
            value={quickPaste}
            onChange={(e) => setQuickPaste(e.target.value)}
            rows={2}
            placeholder={"F360-DC-001 10\nF360-DT-001 2"}
            className="flex-1 rounded-lg border border-charcoal/20 bg-white px-3 py-2 font-mono text-xs"
          />
          <Button type="button" variant="outline" onClick={handleQuickImport}>
            Parse Lines
          </Button>
        </CardContent>
      </Card>

      <Card>
        <CardHeader className="flex-row items-center justify-between">
          <CardTitle>Editable B2B Order Table</CardTitle>
          <Button type="button" size="sm" variant="outline" onClick={addRow}>
            <Plus className="h-3.5 w-3.5" />
            Add Row
          </Button>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-charcoal/10 text-xs uppercase text-charcoal/65">
                <tr>
                  <th className="py-2 pr-3">Product (Item Code)</th>
                  <th className="px-3 py-2">Availability</th>
                  <th className="px-3 py-2 text-right">Wholesale Rate</th>
                  <th className="px-3 py-2 text-right">Qty</th>
                  <th className="px-3 py-2 text-right">Amount</th>
                  <th className="py-2 pl-2" />
                </tr>
              </thead>
              <tbody className="divide-y divide-charcoal/8">
                {lines.map((line, idx) => {
                  const prod = byCode.get(line.item_code);
                  const lineAmount = prod?.rate ? prod.rate * line.quantity : 0;
                  return (
                    <tr key={idx}>
                      <td className="py-3 pr-3 min-w-[260px]">
                        <Select
                          value={line.item_code}
                          onChange={(e) => updateLine(idx, { item_code: e.target.value })}
                        >
                          {products.map((p) => (
                            <option key={p.item_code} value={p.item_code}>
                              {p.item_code} — {p.item_name}
                            </option>
                          ))}
                        </Select>
                      </td>
                      <td className="px-3 py-3">
                        {prod ? (
                          <Badge tone={statusTone(prod.availability)}>
                            {availabilityText(prod.availability, prod.available_qty)}
                          </Badge>
                        ) : null}
                      </td>
                      <td className="px-3 py-3 text-right">
                        {prod?.rate != null ? formatINR(prod.rate, prod.currency) : "N/A"}
                      </td>
                      <td className="px-3 py-3 text-right">
                        <Input
                          type="number"
                          min={1}
                          max={10000}
                          value={line.quantity}
                          onChange={(e) =>
                            updateLine(idx, {
                              quantity: Math.max(1, Math.min(10000, Number(e.target.value) || 1)),
                            })
                          }
                          className="ml-auto w-24 text-right"
                        />
                      </td>
                      <td className="px-3 py-3 text-right font-semibold text-forest">
                        {formatINR(lineAmount, prod?.currency || "INR")}
                      </td>
                      <td className="py-3 pl-2 text-right">
                        <button
                          type="button"
                          onClick={() => removeRow(idx)}
                          className="rounded p-1.5 text-red-700 hover:bg-red-50"
                          aria-label="Remove row"
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-4 border-t border-charcoal/10 pt-4">
            <div>
              <span className="text-xs text-charcoal/65">Estimated Bulk Subtotal</span>
              <p className="text-xl font-bold text-forest">{formatINR(totalEstimate)}</p>
            </div>
            <Button onClick={handleProceedToCheckout} disabled={submitting || !lines.length}>
              {submitting ? "Saving Order..." : "Continue to Checkout"}
              <ArrowRight className="h-4 w-4" />
            </Button>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
