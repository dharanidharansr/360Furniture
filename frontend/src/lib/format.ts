import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatINR(value: number | string | null | undefined, currency = "INR"): string {
  const num = Number(value ?? 0);
  if (Number.isNaN(num)) return "₹0.00";
  if (currency !== "INR") {
    return `${currency} ${num.toLocaleString("en-US", {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    })}`;
  }
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(num);
}

export function formatDate(value: string | null | undefined): string {
  if (!value) return "Not provided";
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) return value;
  return parsed.toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

export function availabilityText(status: string, qty?: number | null): string {
  if (status === "in_stock") {
    return qty != null ? `In Stock (${qty})` : "In Stock";
  }
  if (status === "out_of_stock") return "Out of Stock";
  return "Availability Confirmed by Sales";
}

export function erpImageUrl(path: string | null | undefined): string | null {
  if (!path) return null;
  if (path.startsWith("/files/") || path.startsWith("/private/files/")) {
    return `/api/files?path=${encodeURIComponent(path)}`;
  }
  return null;
}

export function stageLabel(stage: string): string {
  const map: Record<string, string> = {
    awaiting_approval: "Awaiting Sales Approval",
    confirmed: "Confirmed",
    pending_delivery: "Pending Delivery",
    partially_delivered: "Partially Delivered",
    completed: "Completed",
    cancelled: "Cancelled",
    closed: "Closed",
    on_hold: "On Hold",
  };
  return map[stage] ?? stage.replace(/_/g, " ");
}
