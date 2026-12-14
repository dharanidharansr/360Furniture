import { ProfileView } from "@/components/portal/profile-view";
import { frappeMethod, getSessionSid } from "@/lib/frappe";

export const dynamic = "force-dynamic";

export default async function DealerProfilePage() {
  const sid = await getSessionSid();
  const data = await frappeMethod<Parameters<typeof ProfileView>[0]["initialData"]>(
    "furniture360.api.portal_accounts.get_profile",
    undefined,
    { httpMethod: "GET", sid }
  );

  return (
    <div className="space-y-6">
      <h1 className="font-editorial text-3xl font-semibold text-forest">Dealer Account</h1>
      <ProfileView initialData={data} />
    </div>
  );
}
