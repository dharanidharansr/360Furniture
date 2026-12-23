import { LoadingSkeleton } from "@/components/ui/states";

export default function PublicProductsLoading() {
  return (
    <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8">
      <div className="mb-6 h-10 w-64 animate-pulse rounded-lg bg-sand/70" />
      <LoadingSkeleton rows={6} />
    </div>
  );
}
