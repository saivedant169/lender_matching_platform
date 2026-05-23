import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../api/client";
import type { ProgramOut, RuleOut, RuleTypeInfo } from "../api/types";
import {
  Badge,
  Button,
  Card,
  Checkbox,
  ErrorBanner,
  Field,
  SectionTitle,
  Select,
  Spinner,
  TextInput,
} from "../components/ui";

type RuleTypeMap = Record<string, RuleTypeInfo>;
type FieldValues = Record<string, string | boolean>;

function humanizeKey(key: string): string {
  return key
    .replace(/_/g, " ")
    .replace(/\b\w/g, (c) => c.toUpperCase())
    .replace(/\bPct\b/g, "%");
}

function formatValue(value: unknown): string {
  if (Array.isArray(value)) {
    return value
      .map((v) => (v && typeof v === "object" ? JSON.stringify(v) : String(v)))
      .join(", ");
  }
  if (value && typeof value === "object") return JSON.stringify(value);
  return String(value);
}

function hasNestedParams(params: Record<string, unknown>): boolean {
  return Object.values(params).some(
    (v) =>
      (v !== null && typeof v === "object" && !Array.isArray(v)) ||
      (Array.isArray(v) && v.some((x) => x !== null && typeof x === "object")),
  );
}

function initFields(spec: RuleTypeInfo, params: Record<string, unknown>): FieldValues {
  const fields: FieldValues = {};
  for (const p of spec.params) {
    const v = params[p.name];
    if (p.type === "boolean") fields[p.name] = Boolean(v);
    else if (p.type === "string[]") fields[p.name] = Array.isArray(v) ? v.join(", ") : "";
    else fields[p.name] = v == null ? "" : String(v);
  }
  return fields;
}

function buildParams(spec: RuleTypeInfo, fields: FieldValues): Record<string, unknown> {
  const out: Record<string, unknown> = {};
  for (const p of spec.params) {
    const raw = fields[p.name];
    if (p.type === "boolean") {
      out[p.name] = Boolean(raw);
    } else if (p.type === "string[]") {
      out[p.name] = String(raw ?? "")
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean);
    } else if (p.type === "number") {
      if (raw === "" || raw == null) continue;
      out[p.name] = Number(raw);
    } else {
      if (raw === "" || raw == null) continue;
      out[p.name] = String(raw);
    }
  }
  return out;
}

function ParamsView({ params }: { params: Record<string, unknown> }) {
  const entries = Object.entries(params);
  if (entries.length === 0) {
    return <p className="text-sm text-slate-400">No parameters</p>;
  }
  return (
    <dl className="flex flex-wrap gap-x-6 gap-y-1">
      {entries.map(([key, value]) => (
        <div key={key} className="text-sm">
          <span className="text-slate-500">{humanizeKey(key)}: </span>
          <span className="font-medium text-slate-800">{formatValue(value)}</span>
        </div>
      ))}
    </dl>
  );
}

/** Shared structured inputs for a rule type's parameters. */
function ParamFields({
  spec,
  fields,
  setField,
}: {
  spec: RuleTypeInfo;
  fields: FieldValues;
  setField: (name: string, value: string | boolean) => void;
}) {
  return (
    <div className="grid gap-3 sm:grid-cols-2">
      {spec.params.length === 0 && (
        <p className="text-sm text-slate-400 sm:col-span-2">This rule has no parameters.</p>
      )}
      {spec.params.map((p) =>
        p.type === "boolean" ? (
          <div key={p.name} className="flex items-end pb-2">
            <Checkbox
              label={humanizeKey(p.name)}
              checked={Boolean(fields[p.name])}
              onChange={(v) => setField(p.name, v)}
            />
          </div>
        ) : (
          <Field
            key={p.name}
            label={humanizeKey(p.name)}
            hint={p.type === "string[]" ? "Comma-separated" : p.description || undefined}
          >
            <TextInput
              type={p.type === "number" ? "number" : "text"}
              value={String(fields[p.name] ?? "")}
              onChange={(e) => setField(p.name, e.target.value)}
              placeholder={p.type === "string[]" ? "value, value, value" : undefined}
            />
          </Field>
        ),
      )}
    </div>
  );
}

/** Form to add a new rule (lender-wide when programId is null). */
function RuleForm({
  lenderId,
  programId,
  ruleTypes,
  onClose,
}: {
  lenderId: number;
  programId: number | null;
  ruleTypes: RuleTypeMap;
  onClose: () => void;
}) {
  const queryClient = useQueryClient();
  const options = Object.values(ruleTypes).sort((a, b) => a.label.localeCompare(b.label));
  const [ruleType, setRuleType] = useState(options[0]?.rule_type ?? "");
  const spec = ruleTypes[ruleType];
  const [label, setLabel] = useState("");
  const [hard, setHard] = useState(true);
  const [fields, setFields] = useState<FieldValues>(() =>
    spec ? initFields(spec, {}) : {},
  );

  useEffect(() => {
    if (spec) setFields(initFields(spec, {}));
  }, [ruleType]); // eslint-disable-line react-hooks/exhaustive-deps

  const create = useMutation({
    mutationFn: () =>
      api.createRule(lenderId, {
        rule_type: ruleType,
        params: spec ? buildParams(spec, fields) : {},
        label: label || null,
        hard,
        program_id: programId,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["lender", lenderId] });
      onClose();
    },
  });

  const setField = (name: string, value: string | boolean) =>
    setFields((f) => ({ ...f, [name]: value }));

  return (
    <div className="rounded-lg border border-dashed border-slate-300 bg-slate-50 p-3">
      <div className="grid gap-3 sm:grid-cols-2">
        <Field label="Rule type">
          <Select value={ruleType} onChange={(e) => setRuleType(e.target.value)}>
            {options.map((o) => (
              <option key={o.rule_type} value={o.rule_type}>
                {o.label} ({o.rule_type})
              </option>
            ))}
          </Select>
        </Field>
        <Field label="Label (optional)">
          <TextInput value={label} onChange={(e) => setLabel(e.target.value)} placeholder={spec?.label} />
        </Field>
      </div>
      {spec?.description && <p className="mt-1 mb-2 text-xs text-slate-400">{spec.description}</p>}
      {spec && (
        <div className="mt-1">
          <ParamFields spec={spec} fields={fields} setField={setField} />
        </div>
      )}
      <div className="mt-3 flex items-center gap-4">
        <Checkbox label="Hard (gates eligibility)" checked={hard} onChange={setHard} />
      </div>
      {create.isError && (
        <p className="mt-2 text-xs text-red-600">{(create.error as Error).message}</p>
      )}
      <div className="mt-3 flex gap-2">
        <Button onClick={() => create.mutate()} disabled={create.isPending}>
          {create.isPending ? "Adding…" : "Add rule"}
        </Button>
        <Button variant="secondary" onClick={onClose}>
          Cancel
        </Button>
      </div>
    </div>
  );
}

function RuleCard({
  rule,
  lenderId,
  ruleTypes,
}: {
  rule: RuleOut;
  lenderId: number;
  ruleTypes: RuleTypeMap;
}) {
  const queryClient = useQueryClient();
  const spec = ruleTypes[rule.rule_type];
  const structured = Boolean(spec) && !hasNestedParams(rule.params);
  const displayLabel = rule.label || spec?.label || rule.rule_type;

  const [editing, setEditing] = useState(false);
  const [fields, setFields] = useState<FieldValues>({});
  const [text, setText] = useState("{}");
  const [jsonError, setJsonError] = useState<string | null>(null);

  const invalidate = () => queryClient.invalidateQueries({ queryKey: ["lender", lenderId] });

  const mutation = useMutation({
    mutationFn: (body: { params?: Record<string, unknown>; active?: boolean }) =>
      api.updateRule(rule.id, body),
    onSuccess: () => {
      setEditing(false);
      invalidate();
    },
  });

  const remove = useMutation({
    mutationFn: () => api.deleteRule(rule.id),
    onSuccess: invalidate,
  });

  function startEdit() {
    if (structured && spec) setFields(initFields(spec, rule.params));
    else setText(JSON.stringify(rule.params, null, 2));
    setJsonError(null);
    setEditing(true);
  }

  function save() {
    if (structured && spec) {
      mutation.mutate({ params: buildParams(spec, fields) });
      return;
    }
    try {
      const params = JSON.parse(text);
      setJsonError(null);
      mutation.mutate({ params });
    } catch {
      setJsonError("Invalid JSON");
    }
  }

  const setField = (name: string, value: string | boolean) =>
    setFields((f) => ({ ...f, [name]: value }));

  return (
    <div className="rounded-lg border border-slate-200 p-3">
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-center gap-2">
          <span className="text-sm font-medium text-slate-800">{displayLabel}</span>
          <code className="rounded bg-slate-100 px-1.5 py-0.5 text-xs text-slate-500">{rule.rule_type}</code>
          <Badge tone={rule.hard ? "slate" : "amber"}>{rule.hard ? "hard" : "soft"}</Badge>
        </div>
        <div className="flex items-center gap-3">
          <Checkbox label="Active" checked={rule.active} onChange={(v) => mutation.mutate({ active: v })} />
          {!editing && (
            <>
              <Button variant="secondary" onClick={startEdit}>
                Edit
              </Button>
              <Button
                variant="danger"
                onClick={() => {
                  if (confirm(`Delete rule "${displayLabel}"?`)) remove.mutate();
                }}
              >
                Delete
              </Button>
            </>
          )}
        </div>
      </div>

      {!editing ? (
        <div className="mt-2 rounded bg-slate-50 px-3 py-2">
          <ParamsView params={rule.params} />
        </div>
      ) : (
        <div className="mt-3">
          {structured && spec ? (
            <ParamFields spec={spec} fields={fields} setField={setField} />
          ) : (
            <div>
              <p className="mb-1 text-xs text-slate-400">Nested parameters — edit as JSON.</p>
              <textarea
                className="h-32 w-full rounded-md border border-slate-300 p-2 font-mono text-xs focus:border-slate-500 focus:outline-none focus:ring-1 focus:ring-slate-500"
                value={text}
                onChange={(e) => setText(e.target.value)}
              />
              {jsonError && <p className="mt-1 text-xs text-red-600">{jsonError}</p>}
            </div>
          )}
          {mutation.isError && (
            <p className="mt-2 text-xs text-red-600">{(mutation.error as Error).message}</p>
          )}
          <div className="mt-3 flex gap-2">
            <Button onClick={save} disabled={mutation.isPending}>
              {mutation.isPending ? "Saving…" : "Save"}
            </Button>
            <Button variant="secondary" onClick={() => setEditing(false)}>
              Cancel
            </Button>
          </div>
        </div>
      )}
    </div>
  );
}

/** Form to add a new program to a lender. */
function ProgramForm({ lenderId, onClose }: { lenderId: number; onClose: () => void }) {
  const queryClient = useQueryClient();
  const [name, setName] = useState("");
  const [family, setFamily] = useState("");
  const [tierRank, setTierRank] = useState("1");
  const [rate, setRate] = useState("");
  const [description, setDescription] = useState("");

  const create = useMutation({
    mutationFn: () =>
      api.createProgram(lenderId, {
        name,
        family: family || null,
        tier_rank: Number(tierRank) || 1,
        rate: rate || null,
        description: description || null,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["lender", lenderId] });
      onClose();
    },
  });

  return (
    <Card className="border-dashed p-5">
      <SectionTitle>New program</SectionTitle>
      <div className="grid gap-3 sm:grid-cols-2">
        <Field label="Name">
          <TextInput value={name} onChange={(e) => setName(e.target.value)} placeholder="e.g. Standard · Tier 1" />
        </Field>
        <Field label="Family (optional)">
          <TextInput value={family} onChange={(e) => setFamily(e.target.value)} placeholder="groups tiers" />
        </Field>
        <Field label="Tier rank" hint="Lower = better tier">
          <TextInput type="number" value={tierRank} onChange={(e) => setTierRank(e.target.value)} />
        </Field>
        <Field label="Rate (optional)">
          <TextInput value={rate} onChange={(e) => setRate(e.target.value)} placeholder="e.g. 7.50%" />
        </Field>
        <Field label="Description (optional)">
          <TextInput value={description} onChange={(e) => setDescription(e.target.value)} />
        </Field>
      </div>
      {create.isError && <p className="mt-2 text-xs text-red-600">{(create.error as Error).message}</p>}
      <div className="mt-3 flex gap-2">
        <Button onClick={() => create.mutate()} disabled={!name || create.isPending}>
          {create.isPending ? "Adding…" : "Add program"}
        </Button>
        <Button variant="secondary" onClick={onClose}>
          Cancel
        </Button>
      </div>
    </Card>
  );
}

function ProgramCard({
  program,
  lenderId,
  ruleTypes,
}: {
  program: ProgramOut;
  lenderId: number;
  ruleTypes: RuleTypeMap;
}) {
  const queryClient = useQueryClient();
  const [adding, setAdding] = useState(false);
  const remove = useMutation({
    mutationFn: () => api.deleteProgram(program.id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["lender", lenderId] }),
  });

  return (
    <Card className="p-5">
      <div className="flex items-start justify-between gap-3">
        <div>
          <h3 className="text-base font-semibold text-slate-900">{program.name}</h3>
          <p className="text-xs text-slate-500">
            {program.family ? `${program.family} · ` : ""}Tier {program.tier_rank}
            {program.rate ? ` · ${program.rate}` : ""}
          </p>
        </div>
        <Button
          variant="danger"
          onClick={() => {
            if (confirm(`Delete program "${program.name}" and its rules?`)) remove.mutate();
          }}
        >
          Delete program
        </Button>
      </div>
      {program.description && <p className="mt-2 text-sm text-slate-600">{program.description}</p>}
      <div className="mt-3 space-y-2">
        {program.rules.length === 0 ? (
          <p className="text-sm text-slate-400">No program-specific rules.</p>
        ) : (
          program.rules.map((r) => (
            <RuleCard key={r.id} rule={r} lenderId={lenderId} ruleTypes={ruleTypes} />
          ))
        )}
        {adding ? (
          <RuleForm
            lenderId={lenderId}
            programId={program.id}
            ruleTypes={ruleTypes}
            onClose={() => setAdding(false)}
          />
        ) : (
          <Button variant="secondary" onClick={() => setAdding(true)}>
            + Add rule
          </Button>
        )}
      </div>
    </Card>
  );
}

export default function LenderDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const lenderId = Number(id);
  const queryClient = useQueryClient();

  const { data, isLoading, error } = useQuery({
    queryKey: ["lender", lenderId],
    queryFn: () => api.getLender(lenderId),
  });
  const ruleTypesQuery = useQuery({ queryKey: ["rule-types"], queryFn: api.ruleTypes });

  const [addingLenderRule, setAddingLenderRule] = useState(false);
  const [addingProgram, setAddingProgram] = useState(false);

  const removeLender = useMutation({
    mutationFn: () => api.deleteLender(lenderId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["lenders"] });
      navigate("/lenders");
    },
  });

  if (isLoading) return <Spinner />;
  if (error) return <ErrorBanner message={(error as Error).message} />;
  const lender = data!;
  const ruleTypes: RuleTypeMap = Object.fromEntries(
    (ruleTypesQuery.data ?? []).map((t) => [t.rule_type, t]),
  );

  return (
    <div>
      <Link to="/lenders" className="text-sm text-slate-500 hover:underline">
        ← Lenders
      </Link>
      <div className="mt-1 flex items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">{lender.name}</h1>
          {lender.description && <p className="mt-1 text-sm text-slate-600">{lender.description}</p>}
        </div>
        <Button
          variant="danger"
          onClick={() => {
            if (confirm(`Delete lender "${lender.name}" and all its programs and rules?`))
              removeLender.mutate();
          }}
        >
          Delete lender
        </Button>
      </div>

      <div className="mt-6">
        <SectionTitle>Lender-wide rules (apply to every program)</SectionTitle>
        <Card className="p-5">
          <div className="space-y-2">
            {lender.rules.length === 0 ? (
              <p className="text-sm text-slate-400">No lender-wide rules.</p>
            ) : (
              lender.rules.map((r) => (
                <RuleCard key={r.id} rule={r} lenderId={lenderId} ruleTypes={ruleTypes} />
              ))
            )}
            {addingLenderRule ? (
              <RuleForm
                lenderId={lenderId}
                programId={null}
                ruleTypes={ruleTypes}
                onClose={() => setAddingLenderRule(false)}
              />
            ) : (
              <Button variant="secondary" onClick={() => setAddingLenderRule(true)}>
                + Add lender-wide rule
              </Button>
            )}
          </div>
        </Card>
      </div>

      <div className="mt-8">
        <div className="mb-3 flex items-center justify-between">
          <SectionTitle>Programs ({lender.programs.length})</SectionTitle>
          {!addingProgram && (
            <Button variant="secondary" onClick={() => setAddingProgram(true)}>
              + Add program
            </Button>
          )}
        </div>
        <div className="grid gap-4">
          {addingProgram && (
            <ProgramForm lenderId={lenderId} onClose={() => setAddingProgram(false)} />
          )}
          {lender.programs.map((p) => (
            <ProgramCard key={p.id} program={p} lenderId={lenderId} ruleTypes={ruleTypes} />
          ))}
        </div>
      </div>
    </div>
  );
}
