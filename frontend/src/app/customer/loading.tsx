import { LoadingSkeleton } from "@/components/ui/states";

export default function CustomerLoading() {
  return (
    <div className="space-y-6">
      <div className="h-9 w-56 animate-pulse rounded-lg bg-sand/70" />
      <LoadingSkeleton rows={5} />
    </div>
  );
}
