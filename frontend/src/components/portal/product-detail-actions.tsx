"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Minus, Plus, ShoppingCart } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Select } from "@/components/ui/input";
import { formatINR } from "@/lib/format";
import { portalAction } from "@/lib/api-client";
import type { ProductDetail } from "@/types/portal";

export function ProductDetailActions({
  product,
  cartHref,
}: {
  product: ProductDetail;
  cartHref: string;
}) {
  const router = useRouter();
  const [qty, setQty] = useState(1);
  const [uom, setUom] = useState(product.uom);
  const [adding, setAdding] = useState(false);

  async function handleAdd() {
    setAdding(true);
    try {
      await portalAction("cart.add", { item_code: product.item_code, quantity: qty, uom });
      toast.success(`Added ${qty} ${uom} of ${product.item_name} to cart`);
      router.push(cartHref);
      router.refresh();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Could not add to cart");
    } finally {
      setAdding(false);
    }
  }

  return (
    <div className="space-y-4 rounded-xl border border-charcoal/10 bg-white p-5">
      <div className="flex flex-wrap items-center gap-4">
        <div className="flex items-center rounded-lg border border-charcoal/20 bg-ivory">
          <button
            type="button"
            className="p-2.5 hover:bg-sand"
            onClick={() => setQty((q) => Math.max(1, q - 1))}
            aria-label="Decrease quantity"
          >
            <Minus className="h-4 w-4" />
          </button>
          <input
            type="number"
            min={1}
            max={10000}
            value={qty}
            onChange={(e) => setQty(Math.max(1, Math.min(10000, Number(e.target.value) || 1)))}
            className="w-16 bg-transparent text-center text-sm font-semibold focus:outline-none"
          />
          <button
            type="button"
            className="p-2.5 hover:bg-sand"
            onClick={() => setQty((q) => Math.min(10000, q + 1))}
            aria-label="Increase quantity"
          >
            <Plus className="h-4 w-4" />
          </button>
        </div>

        {product.supported_uoms.length > 1 ? (
          <Select value={uom} onChange={(e) => setUom(e.target.value)} className="w-32">
            {product.supported_uoms.map((u) => (
              <option key={u} value={u}>
                {u}
              </option>
            ))}
          </Select>
        ) : null}

        {product.rate != null ? (
          <div className="text-sm">
            <span className="text-charcoal/65">Estimated: </span>
            <span className="font-bold text-forest">
              {formatINR(product.rate * qty, product.currency)}
            </span>
          </div>
        ) : null}
      </div>

      <Button onClick={handleAdd} disabled={adding || !product.price_available} className="w-full sm:w-auto">
        <ShoppingCart className="h-4 w-4" />
        {adding ? "Adding to Cart..." : "Add to Cart"}
      </Button>
    </div>
  );
}
