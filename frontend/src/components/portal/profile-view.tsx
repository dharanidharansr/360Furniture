"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Select } from "@/components/ui/input";
import { formatINR } from "@/lib/format";
import { portalAction } from "@/lib/api-client";
import { addressSchema } from "@/lib/validators";
import type { CustomerAddress } from "@/types/portal";
import type { z } from "zod";

type AddressForm = z.infer<typeof addressSchema>;

export function ProfileView({
  initialData,
}: {
  initialData: {
    role: "customer" | "dealer";
    user: string;
    assigned_price_list?: string | null;
    credit_limit?: { credit_limit: number } | null;
    profile: {
      name: string;
      customer_name: string;
      customer_type: string;
      customer_group: string;
      mobile_no?: string;
      email_id?: string;
      preferred_language?: string;
      addresses: CustomerAddress[];
    };
  };
}) {
  const router = useRouter();
  const [phone, setPhone] = useState(initialData.profile.mobile_no || "");
  const [lang, setLang] = useState(initialData.profile.preferred_language || "en");
  const [saving, setSaving] = useState(false);

  const addrForm = useForm<AddressForm>({ resolver: zodResolver(addressSchema) });

  async function saveProfile(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true);
    try {
      await portalAction("profile.update", {
        mobile_no: initialData.role === "customer" ? phone : undefined,
        preferred_language: lang,
      });
      toast.success("Preferences updated");
      router.refresh();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Update failed");
    } finally {
      setSaving(false);
    }
  }

  async function onAddAddress(values: AddressForm) {
    try {
      const res = await portalAction<{ pending_approval?: boolean; issue?: string }>(
        "address.add",
        values
      );
      if (res.pending_approval) {
        toast.success(`Address request ${res.issue} submitted for staff verification`);
      } else {
        toast.success("Delivery address added");
      }
      addrForm.reset();
      router.refresh();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Could not add address");
    }
  }

  return (
    <div className="grid gap-6 lg:grid-cols-12">
      <Card className="lg:col-span-6">
        <CardHeader>
          <CardTitle>Account Profile</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <dl className="grid gap-3 rounded-xl bg-ivory p-4 text-sm sm:grid-cols-2">
            <div>
              <dt className="text-xs text-charcoal/60">Account Name</dt>
              <dd className="font-semibold text-charcoal">{initialData.profile.customer_name}</dd>
            </div>
            <div>
              <dt className="text-xs text-charcoal/60">ERPNext Customer ID</dt>
              <dd className="font-mono text-xs font-semibold text-charcoal">
                {initialData.profile.name}
              </dd>
            </div>
            <div>
              <dt className="text-xs text-charcoal/60">Customer Group</dt>
              <dd className="font-medium text-charcoal">{initialData.profile.customer_group}</dd>
            </div>
            <div>
              <dt className="text-xs text-charcoal/60">Email</dt>
              <dd className="font-medium text-charcoal">{initialData.user}</dd>
            </div>
            {initialData.assigned_price_list ? (
              <div>
                <dt className="text-xs text-charcoal/60">Assigned Price List</dt>
                <dd className="font-semibold text-forest">{initialData.assigned_price_list}</dd>
              </div>
            ) : null}
            {initialData.credit_limit ? (
              <div>
                <dt className="text-xs text-charcoal/60">Approved Credit Limit</dt>
                <dd className="font-semibold text-forest">
                  {formatINR(initialData.credit_limit.credit_limit)}
                </dd>
              </div>
            ) : null}
          </dl>

          <form onSubmit={saveProfile} className="space-y-4">
            {initialData.role === "customer" ? (
              <div>
                <label className="mb-1.5 block text-xs font-semibold">Contact Phone</label>
                <Input value={phone} onChange={(e) => setPhone(e.target.value)} />
              </div>
            ) : (
              <p className="rounded-lg bg-sand/50 p-3 text-xs text-charcoal/75">
                Dealer business phone, commercial group, and price list changes are managed through
                staff verification. Raise a support request if commercial details need updating.
              </p>
            )}

            <div>
              <label className="mb-1.5 block text-xs font-semibold">
                Preferred Language (Synced with Telegram &amp; Portal)
              </label>
              <Select value={lang} onChange={(e) => setLang(e.target.value)}>
                <option value="en">English</option>
                <option value="ta">தமிழ் (Tamil)</option>
                <option value="tanglish">Tanglish</option>
              </Select>
            </div>

            <Button type="submit" disabled={saving}>
              {saving ? "Saving..." : "Save Settings"}
            </Button>
          </form>
        </CardContent>
      </Card>

      <Card className="lg:col-span-6">
        <CardHeader>
          <CardTitle>
            {initialData.role === "dealer"
              ? "Registered Business & Delivery Addresses"
              : "Delivery Addresses"}
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-5">
          {initialData.profile.addresses.length > 0 ? (
            <div className="space-y-2.5">
              {initialData.profile.addresses.map((addr) => (
                <div key={addr.name} className="rounded-lg border border-charcoal/10 bg-ivory p-3 text-xs">
                  <p className="font-semibold text-charcoal">
                    {addr.address_title || addr.name} ({addr.address_type})
                  </p>
                  <p className="mt-0.5 text-charcoal/75">{addr.display}</p>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-xs text-charcoal/65">No saved addresses on your customer master.</p>
          )}

          <form onSubmit={addrForm.handleSubmit(onAddAddress)} className="space-y-3 border-t border-charcoal/10 pt-4">
            <h4 className="text-xs font-semibold uppercase tracking-wider text-charcoal/70">
              {initialData.role === "dealer" ? "Request New Address (Staff Approval)" : "Add New Address"}
            </h4>
            <Input placeholder="Address Label (e.g. Home / Warehouse)" {...addrForm.register("address_title")} />
            <Input placeholder="Street Address" {...addrForm.register("address_line1")} />
            <div className="grid gap-3 sm:grid-cols-3">
              <Input placeholder="City" {...addrForm.register("city")} />
              <Input placeholder="State" {...addrForm.register("state")} />
              <Input placeholder="6-digit Pincode" {...addrForm.register("pincode")} />
            </div>
            {addrForm.formState.errors.pincode ? (
              <p className="text-xs text-red-700">{addrForm.formState.errors.pincode.message}</p>
            ) : null}
            <Button type="submit" variant="outline" disabled={addrForm.formState.isSubmitting}>
              {addrForm.formState.isSubmitting
                ? "Submitting..."
                : initialData.role === "dealer"
                ? "Submit Address Request"
                : "Save Delivery Address"}
            </Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
