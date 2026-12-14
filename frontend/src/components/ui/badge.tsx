import { cn } from "@/lib/format";

type Tone = "neutral" | "forest" | "amber" | "red" | "wood";

const TONE_MAP: Record<Tone, string> = {
  neutral: "bg-sand text-charcoal border-charcoal/10",
  forest: "bg-emerald-900/10 text-forest border-forest/20",
  amber: "bg-amber-500/15 text-amber-900 border-amber-500/30",
  red: "bg-red-500/10 text-red-800 border-red-500/25",
  wood: "bg-wood/15 text-charcoal border-wood/30",
};

export function Badge({
  children,
  tone = "neutral",
  className,
}: {
  children: React.ReactNode;
  tone?: Tone;
  className?: string;
}) {
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium",
        TONE_MAP[tone],
        className
      )}
    >
      {children}
    </span>
  );
}

export function statusTone(status: string): Tone {
  const s = (status || "").toLowerCase();
  if (s.includes("approved") || s.includes("completed") || s.includes("paid") || s.includes("in_stock") || s.includes("in stock") || s.includes("resolved")) {
    return "forest";
  }
  if (s.includes("cancel") || s.includes("reject") || s.includes("suspend") || s.includes("overdue") || s.includes("out_of_stock") || s.includes("error")) {
    return "red";
  }
  if (s.includes("awaiting") || s.includes("pending") || s.includes("draft") || s.includes("open") || s.includes("partial")) {
    return "amber";
  }
  return "neutral";
}
