import Link from "next/link";
import { Button } from "@/components/ui/button";

export default function NotFound() {
  return (
    <div className="flex min-h-[65vh] flex-col items-center justify-center px-4 text-center">
      <p className="text-xs font-semibold uppercase tracking-[0.2em] text-wood">404</p>
      <h1 className="font-editorial mt-2 text-4xl font-semibold text-forest">Page Not Found</h1>
      <p className="mt-2 max-w-md text-sm text-charcoal/75">
        The product or portal page you requested is unavailable or not published.
      </p>
      <div className="mt-6 flex gap-3">
        <Link href="/">
          <Button>Furniture360 Home</Button>
        </Link>
        <Link href="/products">
          <Button variant="outline">Browse Catalogue</Button>
        </Link>
      </div>
    </div>
  );
}
