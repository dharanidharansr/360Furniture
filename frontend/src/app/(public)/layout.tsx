import { PublicFooter, PublicHeader } from "@/components/public/public-shell";
import { getCurrentSession } from "@/lib/auth";

export const dynamic = "force-dynamic";

export default async function PublicLayout({ children }: { children: React.ReactNode }) {
  const session = await getCurrentSession();
  return (
    <div className="flex min-h-screen flex-col bg-ivory text-charcoal">
      <PublicHeader session={session} />
      <main className="flex-1">{children}</main>
      <PublicFooter />
    </div>
  );
}
