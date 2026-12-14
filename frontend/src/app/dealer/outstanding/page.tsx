import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/states";
import { formatDate, formatINR } from "@/lib/format";
import { frappeMethod, getSessionSid } from "@/lib/frappe";

export const dynamic = "force-dynamic";

interface OutstandingData {
  balances: { currency: string; outstanding: number }[];
  invoices: {
    name: string;
    currency: string;
    outstanding_amount: number;
    due_date: string;
    status: string;
  }[];
  credit_limit: { credit_limit: number } | null;
  payments: {
    name: string;
    posting_date: string;
    paid_amount: number;
    paid_from_account_currency: string;
    mode_of_payment: string;
    reference_no?: string;
  }[];
}

export default async function DealerOutstandingPage() {
  const sid = await getSessionSid();
  const data = await frappeMethod<OutstandingData>(
    "furniture360.api.portal_orders.get_outstanding",
    undefined,
    { httpMethod: "GET", sid }
  );
  const totalOut = data.balances.reduce((acc, b) => acc + b.outstanding, 0);

  return (
    <div className="space-y-6">
      <h1 className="font-editorial text-3xl font-semibold text-forest">
        Outstanding &amp; Credit Summary
      </h1>

      <div className="grid gap-4 sm:grid-cols-2">
        <Card>
          <CardContent className="p-5">
            <p className="text-xs text-charcoal/65">Total Outstanding Receivables</p>
            <p className="mt-2 text-2xl font-bold text-forest">{formatINR(totalOut)}</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-5">
            <p className="text-xs text-charcoal/65">Approved Credit Limit</p>
            <p className="mt-2 text-2xl font-bold text-charcoal">
              {data.credit_limit ? formatINR(data.credit_limit.credit_limit) : "Not configured"}
            </p>
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Unpaid Invoices ({data.invoices.length})</CardTitle>
          </CardHeader>
          <CardContent>
            {data.invoices.length === 0 ? (
              <EmptyState
                title="No unpaid invoices"
                description="Your account has zero pending invoice balances."
              />
            ) : (
              <div className="divide-y divide-charcoal/8">
                {data.invoices.map((inv) => (
                  <div key={inv.name} className="flex items-center justify-between py-3 text-sm">
                    <div>
                      <p className="font-mono text-xs font-semibold text-forest">{inv.name}</p>
                      <p className="text-xs text-charcoal/65">Due {formatDate(inv.due_date)}</p>
                    </div>
                    <div className="flex items-center gap-3">
                      <span className="font-semibold">{formatINR(inv.outstanding_amount, inv.currency)}</span>
                      <a
                        href={`/api/invoices/${encodeURIComponent(inv.name)}/pdf`}
                        className="text-xs font-semibold text-forest underline"
                      >
                        PDF
                      </a>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Recent Payment History ({data.payments.length})</CardTitle>
          </CardHeader>
          <CardContent>
            {data.payments.length === 0 ? (
              <EmptyState
                title="No payments recorded"
                description="Submitted ERPNext payment entries for your account will appear here."
              />
            ) : (
              <div className="divide-y divide-charcoal/8">
                {data.payments.map((pmt) => (
                  <div key={pmt.name} className="flex items-center justify-between py-3 text-sm">
                    <div>
                      <p className="font-mono text-xs font-semibold text-forest">{pmt.name}</p>
                      <p className="text-xs text-charcoal/65">
                        {formatDate(pmt.posting_date)} · {pmt.mode_of_payment || "Payment"}
                        {pmt.reference_no ? ` · Ref ${pmt.reference_no}` : ""}
                      </p>
                    </div>
                    <span className="font-semibold text-forest">
                      {formatINR(pmt.paid_amount, pmt.paid_from_account_currency || "INR")}
                    </span>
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
