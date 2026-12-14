import { Badge, statusTone } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { formatDate } from "@/lib/format";
import { frappeMethod, getSessionSid } from "@/lib/frappe";

export const dynamic = "force-dynamic";

interface TelegramOverview {
  registered_customers: {
    name: string;
    customer_name: string;
    customer_group: string;
    disabled: number;
  }[];
  registered_count: number;
  recent_entries: {
    name: string;
    customer?: string;
    input_type?: string;
    processing_status: string;
    sales_order?: string;
    creation: string;
  }[];
  updates_summary: Record<string, number>;
  pending_confirmations: number;
  generated_orders: number;
  failed_updates: {
    name: string;
    status: string;
    attempts: number;
    error_code?: string;
    entry?: string;
    modified: string;
  }[];
}

export default async function AdminTelegramPage() {
  const sid = await getSessionSid();
  const data = await frappeMethod<TelegramOverview>(
    "furniture360.api.portal_admin.telegram_overview",
    undefined,
    { httpMethod: "GET", sid }
  );

  return (
    <div className="space-y-8">
      <div>
        <h1 className="font-editorial text-3xl font-semibold text-forest">
          Telegram Commerce Monitor
        </h1>
        <p className="mt-1 text-sm text-charcoal/70">
          Read-only operational telemetry from the active Telegram polling listener and inbox/outbox
          records. Credentials and private chat payloads are never exposed.
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardContent className="p-5">
            <p className="text-xs text-charcoal/65">Registered Telegram Customers</p>
            <p className="mt-2 text-2xl font-bold text-forest">{data.registered_count}</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-5">
            <p className="text-xs text-charcoal/65">Generated Sales Orders</p>
            <p className="mt-2 text-2xl font-bold text-charcoal">{data.generated_orders}</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-5">
            <p className="text-xs text-charcoal/65">Pending Confirmations</p>
            <p className="mt-2 text-2xl font-bold text-charcoal">{data.pending_confirmations}</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-5">
            <p className="text-xs text-charcoal/65">Update Queue (Sent / Received)</p>
            <p className="mt-2 text-2xl font-bold text-charcoal">
              {data.updates_summary.Sent ?? 0} / {data.updates_summary.Received ?? 0}
            </p>
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Recent Telegram Order Requests</CardTitle>
          </CardHeader>
          <CardContent className="divide-y divide-charcoal/8">
            {data.recent_entries.length === 0 ? (
              <p className="text-sm text-charcoal/65">No Telegram requests recorded.</p>
            ) : (
              data.recent_entries.map((entry) => (
                <div key={entry.name} className="flex items-center justify-between py-3 text-xs">
                  <div>
                    <p className="font-mono font-semibold text-forest">{entry.name}</p>
                    <p className="text-charcoal/65">
                      {entry.customer || "Unverified"} · {entry.input_type || "Text"} ·{" "}
                      {formatDate(entry.creation)}
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    {entry.sales_order ? (
                      <span className="font-mono text-charcoal">{entry.sales_order}</span>
                    ) : null}
                    <Badge tone={statusTone(entry.processing_status)}>
                      {entry.processing_status}
                    </Badge>
                  </div>
                </div>
              ))
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Failed / Retried Updates ({data.failed_updates.length})</CardTitle>
          </CardHeader>
          <CardContent className="divide-y divide-charcoal/8">
            {data.failed_updates.length === 0 ? (
              <p className="text-sm text-charcoal/65">No delivery or processing errors recorded.</p>
            ) : (
              data.failed_updates.map((upd) => (
                <div key={upd.name} className="flex items-center justify-between py-3 text-xs">
                  <div>
                    <p className="font-mono font-semibold text-charcoal">{upd.name}</p>
                    <p className="text-charcoal/65">
                      Error: {upd.error_code} · Attempts: {upd.attempts}
                    </p>
                  </div>
                  <Badge tone={statusTone(upd.status)}>{upd.status}</Badge>
                </div>
              ))
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
