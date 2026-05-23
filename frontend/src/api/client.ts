// Thin typed fetch wrapper around the backend REST API.
import type {
  ApplicationCreate,
  ApplicationOut,
  ApplicationSummary,
  LenderOut,
  LenderSummary,
  MatchRun,
  MatchRunSummary,
  RuleOut,
  RuleTypeInfo,
} from "./types";

const BASE: string = import.meta.env.VITE_API_URL ?? "";

async function http<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!res.ok) {
    let detail = `${res.status} ${res.statusText}`;
    try {
      const body = await res.json();
      if (body?.detail) detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
    } catch {
      /* response had no JSON body */
    }
    throw new Error(detail);
  }
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

export const api = {
  // Applications
  listApplications: () => http<ApplicationSummary[]>("/api/applications"),
  getApplication: (id: number) => http<ApplicationOut>(`/api/applications/${id}`),
  createApplication: (body: ApplicationCreate) =>
    http<ApplicationOut>("/api/applications", { method: "POST", body: JSON.stringify(body) }),
  deleteApplication: (id: number) =>
    http<void>(`/api/applications/${id}`, { method: "DELETE" }),

  // Underwriting
  underwrite: (id: number) =>
    http<MatchRun>(`/api/applications/${id}/underwrite`, { method: "POST" }),
  listRuns: (id: number) => http<MatchRunSummary[]>(`/api/applications/${id}/runs`),
  getRun: (runId: number) => http<MatchRun>(`/api/runs/${runId}`),

  // Lenders & policies
  listLenders: () => http<LenderSummary[]>("/api/lenders"),
  getLender: (id: number) => http<LenderOut>(`/api/lenders/${id}`),
  ruleTypes: () => http<RuleTypeInfo[]>("/api/lenders/rule-types"),
  updateRule: (ruleId: number, body: { params?: Record<string, unknown>; active?: boolean }) =>
    http<RuleOut>(`/api/lenders/rules/${ruleId}`, { method: "PATCH", body: JSON.stringify(body) }),
};
