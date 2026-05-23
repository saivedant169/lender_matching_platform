import type { CriterionResult, MatchRun, MatchResult } from "../api/types";
import { Badge, Card, ScorePill, cn } from "./ui";

function Criterion({ c }: { c: CriterionResult }) {
  return (
    <li className="flex gap-2 py-1.5">
      <span className={cn("mt-0.5 font-bold", c.passed ? "text-emerald-600" : "text-red-600")}>
        {c.passed ? "✓" : "✕"}
      </span>
      <div className="min-w-0">
        <div className="text-sm font-medium text-slate-800">
          {c.label}
          {!c.is_hard && <span className="ml-2 text-xs font-normal text-slate-400">soft</span>}
        </div>
        <div className="text-sm text-slate-600">{c.message}</div>
        {(c.required || c.actual) && (
          <div className="mt-0.5 text-xs text-slate-400">
            {c.required != null && <>required: {c.required}</>}
            {c.required != null && c.actual != null && " · "}
            {c.actual != null && <>actual: {c.actual}</>}
          </div>
        )}
      </div>
    </li>
  );
}

export function ResultCard({ result }: { result: MatchResult }) {
  const failed = result.criteria.filter((c) => !c.passed && c.is_hard);
  return (
    <Card className="p-5">
      <div className="flex items-center gap-4">
        <ScorePill score={result.fit_score} eligible={result.eligible} />
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <h3 className="text-base font-semibold text-slate-900">{result.lender_name}</h3>
            {result.eligible ? <Badge tone="green">Eligible</Badge> : <Badge tone="slate">Not eligible</Badge>}
            {result.best_program_name && <Badge tone="amber">{result.best_program_name}</Badge>}
          </div>
          <p className="text-sm text-slate-500">
            {result.summary}
            {result.rate ? ` · ${result.rate}` : ""}
          </p>
        </div>
      </div>
      <details className="mt-3">
        <summary className="cursor-pointer text-sm font-medium text-slate-600 hover:text-slate-900">
          {result.eligible
            ? `View ${result.criteria.length} criteria checked`
            : `Why not eligible — ${failed.length} failed (view all criteria)`}
        </summary>
        <ul className="mt-2 divide-y divide-slate-100 border-t border-slate-100">
          {result.criteria.map((c, i) => (
            <Criterion key={i} c={c} />
          ))}
        </ul>
      </details>
    </Card>
  );
}

export function RunResults({ run }: { run: MatchRun }) {
  if (run.status !== "completed") {
    return (
      <Card className="p-5 text-sm text-slate-600">
        Run {run.status}
        {run.error ? `: ${run.error}` : ""}
      </Card>
    );
  }
  const eligible = run.results.filter((r) => r.eligible);
  const rest = run.results.filter((r) => !r.eligible);
  return (
    <div className="space-y-5">
      <div>
        <h3 className="mb-2 text-sm font-semibold uppercase tracking-wide text-emerald-600">
          Matched lenders ({eligible.length})
        </h3>
        <div className="space-y-3">
          {eligible.length ? eligible.map((r) => <ResultCard key={r.id} result={r} />) : (
            <p className="text-sm text-slate-500">No eligible lenders for this application.</p>
          )}
        </div>
      </div>
      {rest.length > 0 && (
        <div>
          <h3 className="mb-2 text-sm font-semibold uppercase tracking-wide text-slate-400">
            Unmatched lenders ({rest.length})
          </h3>
          <div className="space-y-3">
            {rest.map((r) => (
              <ResultCard key={r.id} result={r} />
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
