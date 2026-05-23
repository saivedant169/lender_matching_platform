import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../api/client";
import type { ProgramOut, RuleOut } from "../api/types";
import { Badge, Button, Card, Checkbox, ErrorBanner, SectionTitle, Spinner } from "../components/ui";

function RuleCard({ rule, lenderId }: { rule: RuleOut; lenderId: number }) {
  const queryClient = useQueryClient();
  const [editing, setEditing] = useState(false);
  const [text, setText] = useState(JSON.stringify(rule.params, null, 2));
  const [jsonError, setJsonError] = useState<string | null>(null);

  const mutation = useMutation({
    mutationFn: (body: { params?: Record<string, unknown>; active?: boolean }) =>
      api.updateRule(rule.id, body),
    onSuccess: () => {
      setEditing(false);
      queryClient.invalidateQueries({ queryKey: ["lender", lenderId] });
    },
  });

  function save() {
    try {
      const params = JSON.parse(text);
      setJsonError(null);
      mutation.mutate({ params });
    } catch {
      setJsonError("Invalid JSON");
    }
  }

  return (
    <div className="rounded-lg border border-slate-200 p-3">
      <div className="flex items-start justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <span className="text-sm font-medium text-slate-800">{rule.label || rule.rule_type}</span>
            <code className="rounded bg-slate-100 px-1.5 py-0.5 text-xs text-slate-500">{rule.rule_type}</code>
            <Badge tone={rule.hard ? "slate" : "amber"}>{rule.hard ? "hard" : "soft"}</Badge>
          </div>
        </div>
        <div className="flex items-center gap-3">
          <Checkbox
            label="Active"
            checked={rule.active}
            onChange={(v) => mutation.mutate({ active: v })}
          />
          {!editing && (
            <Button variant="secondary" onClick={() => setEditing(true)}>
              Edit
            </Button>
          )}
        </div>
      </div>

      {!editing ? (
        <pre className="mt-2 overflow-x-auto rounded bg-slate-50 p-2 text-xs text-slate-600">
          {JSON.stringify(rule.params)}
        </pre>
      ) : (
        <div className="mt-2">
          <textarea
            className="h-32 w-full rounded-md border border-slate-300 p-2 font-mono text-xs focus:border-slate-500 focus:outline-none focus:ring-1 focus:ring-slate-500"
            value={text}
            onChange={(e) => setText(e.target.value)}
          />
          {jsonError && <p className="mt-1 text-xs text-red-600">{jsonError}</p>}
          {mutation.isError && <p className="mt-1 text-xs text-red-600">{(mutation.error as Error).message}</p>}
          <div className="mt-2 flex gap-2">
            <Button onClick={save} disabled={mutation.isPending}>
              {mutation.isPending ? "Saving…" : "Save"}
            </Button>
            <Button
              variant="secondary"
              onClick={() => {
                setEditing(false);
                setText(JSON.stringify(rule.params, null, 2));
                setJsonError(null);
              }}
            >
              Cancel
            </Button>
          </div>
        </div>
      )}
    </div>
  );
}

function ProgramCard({ program, lenderId }: { program: ProgramOut; lenderId: number }) {
  return (
    <Card className="p-5">
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-base font-semibold text-slate-900">{program.name}</h3>
          <p className="text-xs text-slate-500">
            {program.family ? `${program.family} · ` : ""}Tier {program.tier_rank}
            {program.rate ? ` · ${program.rate}` : ""}
          </p>
        </div>
      </div>
      {program.description && <p className="mt-2 text-sm text-slate-600">{program.description}</p>}
      <div className="mt-3 space-y-2">
        {program.rules.length === 0 ? (
          <p className="text-sm text-slate-400">No program-specific rules.</p>
        ) : (
          program.rules.map((r) => <RuleCard key={r.id} rule={r} lenderId={lenderId} />)
        )}
      </div>
    </Card>
  );
}

export default function LenderDetail() {
  const { id } = useParams();
  const lenderId = Number(id);
  const { data, isLoading, error } = useQuery({
    queryKey: ["lender", lenderId],
    queryFn: () => api.getLender(lenderId),
  });

  if (isLoading) return <Spinner />;
  if (error) return <ErrorBanner message={(error as Error).message} />;
  const lender = data!;

  return (
    <div>
      <Link to="/lenders" className="text-sm text-slate-500 hover:underline">
        ← Lenders
      </Link>
      <h1 className="mt-1 text-2xl font-bold text-slate-900">{lender.name}</h1>
      {lender.description && <p className="mt-1 text-sm text-slate-600">{lender.description}</p>}

      <div className="mt-6">
        <SectionTitle>Lender-wide rules (apply to every program)</SectionTitle>
        <Card className="p-5">
          <div className="space-y-2">
            {lender.rules.length === 0 ? (
              <p className="text-sm text-slate-400">No lender-wide rules.</p>
            ) : (
              lender.rules.map((r) => <RuleCard key={r.id} rule={r} lenderId={lenderId} />)
            )}
          </div>
        </Card>
      </div>

      <div className="mt-8">
        <SectionTitle>Programs ({lender.programs.length})</SectionTitle>
        <div className="grid gap-4">
          {lender.programs.map((p) => (
            <ProgramCard key={p.id} program={p} lenderId={lenderId} />
          ))}
        </div>
      </div>
    </div>
  );
}
