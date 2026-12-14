import { RegisterForms } from "@/components/auth/register-forms";

export default async function RegisterPage({
  searchParams,
}: {
  searchParams: Promise<{ type?: string }>;
}) {
  const sp = await searchParams;
  const initialType = sp.type === "dealer" ? "dealer" : "customer";
  return (
    <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8">
      <RegisterForms initialType={initialType} />
    </div>
  );
}
