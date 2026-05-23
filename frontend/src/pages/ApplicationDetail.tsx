import type { ReactNode } from "react";
import { Link, useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../api/client";
import type { ApplicationOut } from "../api/types";
import { Badge, Button, Card, ErrorBanner, SectionTitle, Spinner } from "../components/ui";
import { RunResults } from "../components/MatchResults";

function Row({ label, value }: { label: string; value: ReactNode }) {
  return (
    <div className="flex justify-between gap-4 py-1.5 text-sm">
      <span className="text-slate-500">{label}</span>
      <span className="text-right font-medium text-slate-800">{value}</span>
    </div>
  );
}

function ApplicationSummaryCards({ app }: { app: ApplicationOut }) {
  const b = app.business;
  const l = app.loan_request;
  const g = app.guarantors[0];
  const c = app.business_credit;
  return (
    <div className="grid gap-4 sm:grid-cols-2">
      <Card className="p-5">
        <SectionTitle>Business</SectionTitle>
        <Row label="Legal name" value={b?.legal_name ?? "—"} />
        <Row label="Industry" value={b?.industry ?? "—"} />
        <Row label="State" value={b?.state ?? "—"} />
        <Row label="Years in business" value={b?.years_in_business ?? "—"} />
        <Row label="Type" value={b?.business_type ?? "—"} />
        <Row label="Annual revenue" value={b?.annual_revenue != null ? `$${b.annual_revenue.toLocaleString()}` : "—"} />
      </Card>
      <Card className="p-5">
        <SectionTitle>Loan request</SectionTitle>
        <Row label="Amount" value={l ? `$${l.amount.toLocaleString()}` : "—"} />
        <Row label="Term" value={l ? `${l.term_months} mo` : "—"} />
        <Row label="Equipment" value={l ? `${l.equipment_type}${l.equipment_year ? ` (${l.equipment_year})` : ""}` : "—"} />
        <Row label="Down payment" value={l ? `$${l.down_payment.toLocaleString()}` : "—"} />
        <Row label="Private party" value={l?.is_private_party ? "Yes" : "No"} />
      </Card>
      <Card className="p-5">
        <SectionTitle>Primary guarantor</SectionTitle>
        <Row label="FICO" value={g?.fico ?? "—"} />
        <Row label="Homeowner" value={g?.is_homeowner ? "Yes" : "No"} />
        <Row label="US citizen" value={g?.is_us_citizen ? "Yes" : "No"} />
        <Row label="Bankruptcy" value={g?.has_bankruptcy ? `Yes (${g.bankruptcy_discharge_years ?? "?"} yrs)` : "No"} />
      </Card>
      <Card className="p-5">
        <SectionTitle>Business credit</SectionTitle>
        <Row label="PayNet" value={c?.paynet_score ?? "—"} />
        <Row label="TransUnion" value={c?.transunion_score ?? "—"} />
        <Row label="Comparable credit" value={c?.comparable_credit_amount != null ? `$${c.comparable_credit_amount.toLocaleString()}` : "—"} />
      </Card>
    </div>
  );
}

export default function ApplicationDetail() {
  const { id } = useParams();
  const appId = Number(id);
  const queryClient = useQueryClient();

  const appQuery = useQuery({ queryKey: ["application", appId], queryFn: () => api.getApplication(appId) });
  const runsQuery = useQuery({ queryKey: ["runs", appId], queryFn: () => api.listRuns(appId) });
  const latestRunId = runsQuery.data?.[0]?.id;
  const runQuery = useQuery({
    queryKey: ["run", latestRunId],
    queryFn: () => api.getRun(latestRunId!),
    enabled: latestRunId != null,
  });

  const underwrite = useMutation({
    mutationFn: () => api.underwrite(appId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["runs", appId] });
      queryClient.invalidateQueries({ queryKey: ["application", appId] });
    },
  });

  if (appQuery.isLoading) return <Spinner />;
  if (appQuery.error) return <ErrorBanner message={(appQuery.error as Error).message} />;
  const app = appQuery.data!;
  const run = underwrite.data ?? runQuery.data;

  return (
    <div>
      <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
        <div>
          <Link to="/" className="text-sm text-slate-500 hover:underline">
            ← Applications
          </Link>
          <h1 className="mt-1 text-2xl font-bold text-slate-900">
            {app.business?.legal_name || `Application ${app.id}`}
          </h1>
          <div className="mt-1 flex items-center gap-2">
            <Badge tone={app.status === "completed" ? "green" : "slate"}>{app.status}</Badge>
            {app.external_ref && <span className="text-sm text-slate-400">{app.external_ref}</span>}
          </div>
        </div>
        <Button onClick={() => underwrite.mutate()} disabled={underwrite.isPending}>
          {underwrite.isPending ? "Running…" : "Run underwriting"}
        </Button>
      </div>

      <ApplicationSummaryCards app={app} />

      {underwrite.isError && (
        <div className="mt-6">
          <ErrorBanner message={(underwrite.error as Error).message} />
        </div>
      )}

      <div className="mt-8">
        <h2 className="mb-4 text-lg font-semibold text-slate-900">Match results</h2>
        {underwrite.isPending && <Spinner label="Evaluating lenders…" />}
        {!underwrite.isPending && run && <RunResults run={run} />}
        {!underwrite.isPending && !run && (
          <Card className="p-8 text-center text-slate-500">
            No runs yet. Click “Run underwriting” to evaluate all lenders.
          </Card>
        )}
      </div>
    </div>
  );
}
