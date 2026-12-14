"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { toast } from "sonner";
import { Badge, statusTone } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input, Select } from "@/components/ui/input";
import { EmptyState } from "@/components/ui/states";
import { formatDate } from "@/lib/format";
import { portalAction } from "@/lib/api-client";
import type { SupportIssue } from "@/types/portal";

export function AdminSupportView({ issues }: { issues: SupportIssue[] }) {
  const router = useRouter();
  const [notes, setNotes] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState<string | null>(null);

  async function updateIssue(issueName: string, status?: string) {
    setBusy(issueName);
    try {
      await portalAction("admin.supportUpdate", {
        issue_name: issueName,
        status,
        reply_note: notes[issueName] || undefined,
      });
      toast.success(`Updated ${issueName}`);
      setNotes((prev) => ({ ...prev, [issueName]: "" }));
      router.refresh();
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Could not update ticket");
    } finally {
      setBusy(null);
    }
  }

  if (!issues.length) {
    return (
      <EmptyState
        title="No support tickets"
        description="Customer and dealer support enquiries will appear here once submitted."
      />
    );
  }

  return (
    <div className="space-y-4">
      {issues.map((issue) => (
        <Card key={issue.name}>
          <CardContent className="space-y-3 p-5">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <p className="font-mono text-xs font-semibold text-forest">{issue.name}</p>
                <h3 className="text-base font-semibold text-charcoal">{issue.subject}</h3>
                <p className="text-xs text-charcoal/65">
                  Customer: {issue.customer || "N/A"} · Type: {issue.issue_type || "Enquiry"} ·{" "}
                  {formatDate(issue.creation)}
                </p>
              </div>
              <div className="flex items-center gap-2">
                <Badge tone={statusTone(issue.status)}>{issue.status}</Badge>
                <Select
                  className="h-8 w-32 text-xs"
                  value={issue.status}
                  disabled={busy === issue.name}
                  onChange={(e) => updateIssue(issue.name, e.target.value)}
                >
                  <option value="Open">Open</option>
                  <option value="Replied">Replied</option>
                  <option value="On Hold">On Hold</option>
                  <option value="Resolved">Resolved</option>
                  <option value="Closed">Closed</option>
                </Select>
              </div>
            </div>

            {issue.description ? (
              <p className="rounded-lg bg-ivory p-3 text-xs text-charcoal/80 whitespace-pre-line">
                {issue.description.replace(/<[^>]*>/g, "")}
              </p>
            ) : null}

            <div className="flex gap-2">
              <Input
                value={notes[issue.name] || ""}
                onChange={(e) => setNotes((prev) => ({ ...prev, [issue.name]: e.target.value }))}
                placeholder="Add staff comment / response..."
                className="h-9 text-xs"
              />
              <Button
                size="sm"
                variant="outline"
                disabled={busy === issue.name || !(notes[issue.name] || "").trim()}
                onClick={() => updateIssue(issue.name, "Replied")}
              >
                Post Reply
              </Button>
            </div>
          </CardContent>
        </Card>
      ))}
    </div>
  );
}
