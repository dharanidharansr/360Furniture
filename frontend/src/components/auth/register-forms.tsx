"use client";

import { useState } from "react";
import Link from "next/link";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { Building2, UserPlus } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { registerCustomerSchema, registerDealerSchema } from "@/lib/validators";
import type { z } from "zod";

type CustomerForm = z.infer<typeof registerCustomerSchema>;
type DealerForm = z.infer<typeof registerDealerSchema>;

export function RegisterForms({ initialType = "customer" }: { initialType?: "customer" | "dealer" }) {
  const [tab, setTab] = useState<"customer" | "dealer">(initialType);
  const [serverError, setServerError] = useState("");
  const [submittedMsg, setSubmittedMsg] = useState("");

  const custForm = useForm<CustomerForm>({ resolver: zodResolver(registerCustomerSchema) });
  const dealerForm = useForm<DealerForm>({ resolver: zodResolver(registerDealerSchema) });

  async function submitCustomer(values: CustomerForm) {
    setServerError("");
    const res = await fetch("/api/auth/register", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ accountType: "customer", data: values }),
    });
    const payload = (await res.json()) as { data?: { message?: string }; error?: string };
    if (!res.ok) {
      setServerError(payload.error || "Registration failed.");
      return;
    }
    setSubmittedMsg(
      payload.data?.message ||
        "Your registration request has been submitted and is Pending Approval."
    );
    toast.success("Registration submitted for approval");
  }

  async function submitDealer(values: DealerForm) {
    setServerError("");
    const res = await fetch("/api/auth/register", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ accountType: "dealer", data: values }),
    });
    const payload = (await res.json()) as { data?: { message?: string }; error?: string };
    if (!res.ok) {
      setServerError(payload.error || "Dealer request failed.");
      return;
    }
    setSubmittedMsg(
      payload.data?.message ||
        "Your wholesale dealer request has been received and awaits employee approval."
    );
    toast.success("Dealer request submitted");
  }

  return (
    <Card className="mx-auto w-full max-w-xl border-charcoal/15 bg-white">
      <CardHeader>
        <CardTitle className="font-editorial text-2xl text-forest">
          Create a Furniture360 Account
        </CardTitle>
        <div className="mt-3 grid grid-cols-2 gap-2 rounded-lg bg-sand/60 p-1">
          <button
            type="button"
            onClick={() => {
              setTab("customer");
              setServerError("");
              setSubmittedMsg("");
            }}
            className={`flex items-center justify-center gap-2 rounded-md py-2 text-xs font-semibold transition-colors ${
              tab === "customer" ? "bg-forest text-ivory" : "text-charcoal/80 hover:text-charcoal"
            }`}
          >
            <UserPlus className="h-3.5 w-3.5" />
            Retail Customer
          </button>
          <button
            type="button"
            onClick={() => {
              setTab("dealer");
              setServerError("");
              setSubmittedMsg("");
            }}
            className={`flex items-center justify-center gap-2 rounded-md py-2 text-xs font-semibold transition-colors ${
              tab === "dealer" ? "bg-forest text-ivory" : "text-charcoal/80 hover:text-charcoal"
            }`}
          >
            <Building2 className="h-3.5 w-3.5" />
            Wholesale Dealer
          </button>
        </div>
      </CardHeader>

      <CardContent>
        {serverError ? (
          <div className="mb-4 rounded-lg border border-red-300 bg-red-50 p-3 text-xs text-red-800">
            {serverError}
          </div>
        ) : null}

        {submittedMsg ? (
          <div className="space-y-4 rounded-xl border border-forest/25 bg-emerald-50 p-5 text-sm text-forest">
            <p className="font-semibold">Request Submitted</p>
            <p>{submittedMsg}</p>
            <Link href="/login">
              <Button size="sm">Return to Sign In</Button>
            </Link>
          </div>
        ) : tab === "customer" ? (
          <form onSubmit={custForm.handleSubmit(submitCustomer)} className="space-y-4">
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="mb-1 block text-xs font-semibold">Full Name *</label>
                <Input placeholder="Anand Raj" {...custForm.register("full_name")} />
                {custForm.formState.errors.full_name ? (
                  <p className="mt-1 text-xs text-red-700">{custForm.formState.errors.full_name.message}</p>
                ) : null}
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold">Mobile Number *</label>
                <Input placeholder="9876543210" {...custForm.register("mobile_no")} />
                {custForm.formState.errors.mobile_no ? (
                  <p className="mt-1 text-xs text-red-700">{custForm.formState.errors.mobile_no.message}</p>
                ) : null}
              </div>
            </div>
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="mb-1 block text-xs font-semibold">Email *</label>
                <Input type="email" placeholder="you@example.com" {...custForm.register("email")} />
                {custForm.formState.errors.email ? (
                  <p className="mt-1 text-xs text-red-700">{custForm.formState.errors.email.message}</p>
                ) : null}
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold">Strong Password *</label>
                <Input type="password" placeholder="Min 8 chars, mixed" {...custForm.register("password")} />
                {custForm.formState.errors.password ? (
                  <p className="mt-1 text-xs text-red-700">{custForm.formState.errors.password.message}</p>
                ) : null}
              </div>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold">Delivery Street Address (optional)</label>
              <Input placeholder="Door No, Street, Area" {...custForm.register("address_line1")} />
            </div>
            <div className="grid gap-4 sm:grid-cols-3">
              <Input placeholder="City (e.g. Chennai)" {...custForm.register("city")} />
              <Input placeholder="State (e.g. Tamil Nadu)" {...custForm.register("state")} />
              <div>
                <Input placeholder="6-digit Pincode" {...custForm.register("pincode")} />
                {custForm.formState.errors.pincode ? (
                  <p className="mt-1 text-xs text-red-700">{custForm.formState.errors.pincode.message}</p>
                ) : null}
              </div>
            </div>
            <Button type="submit" className="w-full" disabled={custForm.formState.isSubmitting}>
              {custForm.formState.isSubmitting ? "Creating Account..." : "Create Retail Account"}
            </Button>
          </form>
        ) : (
          <form onSubmit={dealerForm.handleSubmit(submitDealer)} className="space-y-4">
            <p className="rounded-lg bg-sand/55 p-3 text-xs text-charcoal/80">
              Wholesale dealer accounts require verification and approval by Furniture360 staff before
              wholesale price lists and bulk ordering are enabled.
            </p>
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="mb-1 block text-xs font-semibold">Company / Business Name *</label>
                <Input placeholder="Kovai Furniture Mart" {...dealerForm.register("company_name")} />
                {dealerForm.formState.errors.company_name ? (
                  <p className="mt-1 text-xs text-red-700">{dealerForm.formState.errors.company_name.message}</p>
                ) : null}
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold">Contact Person *</label>
                <Input placeholder="Senthil Kumar" {...dealerForm.register("contact_name")} />
                {dealerForm.formState.errors.contact_name ? (
                  <p className="mt-1 text-xs text-red-700">{dealerForm.formState.errors.contact_name.message}</p>
                ) : null}
              </div>
            </div>
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="mb-1 block text-xs font-semibold">Business Email *</label>
                <Input type="email" placeholder="orders@dealer.com" {...dealerForm.register("email")} />
                {dealerForm.formState.errors.email ? (
                  <p className="mt-1 text-xs text-red-700">{dealerForm.formState.errors.email.message}</p>
                ) : null}
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold">Business Phone *</label>
                <Input placeholder="9840012345" {...dealerForm.register("mobile_no")} />
                {dealerForm.formState.errors.mobile_no ? (
                  <p className="mt-1 text-xs text-red-700">{dealerForm.formState.errors.mobile_no.message}</p>
                ) : null}
              </div>
            </div>
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="mb-1 block text-xs font-semibold">GSTIN (optional)</label>
                <Input placeholder="33AAAAA0000A1Z5" {...dealerForm.register("gstin")} />
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold">Strong Password *</label>
                <Input type="password" placeholder="Min 8 chars, mixed" {...dealerForm.register("password")} />
                {dealerForm.formState.errors.password ? (
                  <p className="mt-1 text-xs text-red-700">{dealerForm.formState.errors.password.message}</p>
                ) : null}
              </div>
            </div>
            <Input placeholder="Business Address Line" {...dealerForm.register("address_line1")} />
            <div className="grid gap-4 sm:grid-cols-3">
              <Input placeholder="City" {...dealerForm.register("city")} />
              <Input placeholder="State" {...dealerForm.register("state")} />
              <div>
                <Input placeholder="Pincode" {...dealerForm.register("pincode")} />
                {dealerForm.formState.errors.pincode ? (
                  <p className="mt-1 text-xs text-red-700">{dealerForm.formState.errors.pincode.message}</p>
                ) : null}
              </div>
            </div>
            <Button type="submit" className="w-full" disabled={dealerForm.formState.isSubmitting}>
              {dealerForm.formState.isSubmitting ? "Submitting Request..." : "Request Wholesale Account"}
            </Button>
          </form>
        )}

        <p className="mt-5 text-center text-xs text-charcoal/70">
          Already registered?{" "}
          <Link href="/login" className="font-semibold text-forest hover:underline">
            Sign in here
          </Link>
        </p>
      </CardContent>
    </Card>
  );
}
