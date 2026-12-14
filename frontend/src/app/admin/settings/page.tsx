import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { frappeMethod, getSessionSid } from "@/lib/frappe";

export const dynamic = "force-dynamic";

export default async function AdminSettingsPage() {
  const sid = await getSessionSid();
  const settings = await frappeMethod<{
    company: string;
    public_price_list: string;
    warehouses: string[] | string;
    gemini_model: string;
    retention_days: number;
    telegram_configured: boolean;
    gemini_configured: boolean;
  }>("furniture360.api.portal_admin.admin_settings", undefined, { httpMethod: "GET", sid });

  const warehouses = Array.isArray(settings.warehouses)
    ? settings.warehouses.join(", ")
    : String(settings.warehouses || "");

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-editorial text-3xl font-semibold text-forest">Commerce Settings</h1>
        <p className="mt-1 text-sm text-charcoal/70">
          Read-only summary of ERPNext commerce configuration. Secrets remain stored privately on
          the server.
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Active Configuration</CardTitle>
        </CardHeader>
        <CardContent>
          <dl className="grid gap-4 text-sm sm:grid-cols-2">
            <div>
              <dt className="text-xs text-charcoal/60">Company</dt>
              <dd className="font-semibold">{settings.company}</dd>
            </div>
            <div>
              <dt className="text-xs text-charcoal/60">Public Retail Price List</dt>
              <dd className="font-semibold">{settings.public_price_list}</dd>
            </div>
            <div>
              <dt className="text-xs text-charcoal/60">Saleable Warehouses</dt>
              <dd className="font-medium">{warehouses}</dd>
            </div>
            <div>
              <dt className="text-xs text-charcoal/60">Gemini Extraction Model</dt>
              <dd className="font-mono text-xs font-semibold">{settings.gemini_model}</dd>
            </div>
            <div>
              <dt className="text-xs text-charcoal/60">Message Retention (Days)</dt>
              <dd className="font-semibold">{settings.retention_days}</dd>
            </div>
            <div className="flex items-center gap-3">
              <Badge tone={settings.telegram_configured ? "forest" : "red"}>
                Telegram Bot: {settings.telegram_configured ? "Configured" : "Missing"}
              </Badge>
              <Badge tone={settings.gemini_configured ? "forest" : "red"}>
                Gemini AI: {settings.gemini_configured ? "Configured" : "Missing"}
              </Badge>
            </div>
          </dl>
        </CardContent>
      </Card>
    </div>
  );
}
