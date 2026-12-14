"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { toast } from "sonner";
import { Badge, statusTone } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Select, Textarea } from "@/components/ui/input";
import { EmptyState } from "@/components/ui/states";
import { formatDate } from "@/lib/format";
import { portalAction } from "@/lib/api-client";
import { supportSchema } from "@/lib/validators";
import type { SupportIssue } from "@/types/portal";
import type { z } from "zod";

type SupportForm = z.infer<typeof supportSchema>;

export function SupportView({
  initialIssues,
  orderRefs,
  invoiceRefs,
}: {
  initialIssues: SupportIssue[];
  orderRefs: string[];
  invoiceRefs: string[];
}) {
  const router = useRouter();
  const [issues, setIssues] = useState<SupportIssue[]>(initialIssues);
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<SupportForm>({
    resolver: zodResolver(supportSchema),
    defaultValues: { category: "Product Enquiry", reference: "", details: "" },
  });

  async function onSubmit(values: SupportForm) {
    try {
      const created = await portalAction<{ issue: string }>("support.create", values);
      toast.success(`Support ticket ${created.issue} registered`);
      reset();
      const updated = await portalAction<SupportIssue[]>("support.list", {});
      setIssues(updated);
      router.refresh();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Could not submit support request");
    }
  }

  return (
    <div className="grid gap-6 lg:grid-cols-12">
      <Card className="lg:col-span-5">
        <CardHeader>
          <CardTitle>Raise Support Enquiry</CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
            <div>
              <label className="mb-1.5 block text-xs font-semibold">Enquiry Category</label>
              <Select {...register("category")}>
                <option value="Product Enquiry">Product Enquiry</option>
                <option value="Delivery Enquiry">Delivery Enquiry</option>
                <option value="Damaged Product">Damaged Product</option>
                <option value="Cancellation Request">Cancellation Request</option>
                <option value="Billing Enquiry">Billing Enquiry</option>
                <option value="Other Enquiry">Other Enquiry</option>
              </Select>
            </div>

            <div>
              <label className="mb-1.5 block text-xs font-semibold">
                Order / Invoice Reference (Optional)
              </label>
              <Select {...register("reference")}>
                <option value="">General enquiry (no specific document)</option>
                {orderRefs.map((ref) => (
                  <option key={ref} value={ref}>
                    Order: {ref}
                  </option>
                ))}
                {invoiceRefs.map((ref) => (
                  <option key={ref} value={ref}>
                    Invoice: {ref}
                  </option>
                ))}
              </Select>
            </div>

            <div>
              <label className="mb-1.5 block text-xs font-semibold">Details *</label>
              <Textarea
                placeholder="Describe your product, delivery, billing, or damage concern..."
                {...register("details")}
              />
              {errors.details ? (
                <p className="mt-1 text-xs text-red-700">{errors.details.message}</p>
              ) : null}
            </div>

            <Button type="submit" className="w-full" disabled={isSubmitting}>
              {isSubmitting ? "Submitting..." : "Submit Support Request"}
            </Button>
          </form>
        </CardContent>
      </Card>

      <div className="lg:col-span-7">
        <Card>
          <CardHeader>
            <CardTitle>Your Support Requests ({issues.length})</CardTitle>
          </CardHeader>
          <CardContent>
            {issues.length === 0 ? (
              <EmptyState
                title="No support tickets yet"
                description="Any product, delivery, damage, billing, or cancellation enquiries you submit will appear here."
              />
            ) : (
              <div className="divide-y divide-charcoal/8">
                {issues.map((issue) => (
                  <div key={issue.name} className="flex items-start justify-between gap-4 py-3.5">
                    <div>
                      <p className="font-mono text-xs font-semibold text-forest">{issue.name}</p>
                      <p className="mt-0.5 text-sm font-medium text-charcoal">{issue.subject}</p>
                      <p className="mt-0.5 text-xs text-charcoal/60">
                        {issue.issue_type || "Support"} · Created {formatDate(issue.creation)}
                      </p>
                    </div>
                    <Badge tone={statusTone(issue.status)}>{issue.status}</Badge>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
