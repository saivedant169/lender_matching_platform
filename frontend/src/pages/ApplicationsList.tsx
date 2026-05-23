import { Link, useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { api } from "../api/client";
import { Badge, Button, Card, ErrorBanner, Spinner } from "../components/ui";

function statusTone(status: string): "green" | "amber" | "red" | "slate" {
  if (status === "completed") return "green";
  if (status === "failed") return "red";
  if (status === "processing") return "amber";
  return "slate";
}

export default function ApplicationsList() {
  const navigate = useNavigate();
  const { data, isLoading, error } = useQuery({
    queryKey: ["applications"],
    queryFn: api.listApplications,
  });

  return (
    <div>
      <div className="mb-6 flex items-center justify-between">
        <h1 className="text-2xl font-bold text-slate-900">Applications</h1>
        <Button onClick={() => navigate("/applications/new")}>+ New application</Button>
      </div>

      {isLoading && <Spinner />}
      {error && <ErrorBanner message={(error as Error).message} />}

      {data && data.length === 0 && (
        <Card className="p-10 text-center text-slate-500">
          No applications yet. Create one to run underwriting against all lenders.
        </Card>
      )}

      {data && data.length > 0 && (
        <Card className="overflow-hidden">
          <table className="w-full text-sm">
            <thead className="bg-slate-50 text-left text-xs uppercase tracking-wide text-slate-500">
              <tr>
                <th className="px-4 py-3">#</th>
                <th className="px-4 py-3">Business</th>
                <th className="px-4 py-3">Industry</th>
                <th className="px-4 py-3">State</th>
                <th className="px-4 py-3">Amount</th>
                <th className="px-4 py-3">Created</th>
                <th className="px-4 py-3">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {data.map((a) => (
                <tr
                  key={a.id}
                  className="cursor-pointer hover:bg-slate-50"
                  onClick={() => navigate(`/applications/${a.id}`)}
                >
                  <td className="px-4 py-3 text-slate-400">{a.id}</td>
                  <td className="px-4 py-3 font-medium text-slate-900">
                    <Link to={`/applications/${a.id}`} className="hover:underline">
                      {a.business_name || a.external_ref || `Application ${a.id}`}
                    </Link>
                  </td>
                  <td className="px-4 py-3 text-slate-600">{a.industry ?? "—"}</td>
                  <td className="px-4 py-3 text-slate-600">{a.state ?? "—"}</td>
                  <td className="px-4 py-3 text-slate-600">
                    {a.amount != null ? `$${a.amount.toLocaleString()}` : "—"}
                  </td>
                  <td className="px-4 py-3 text-slate-500">
                    {a.created_at ? new Date(a.created_at).toLocaleDateString() : "—"}
                  </td>
                  <td className="px-4 py-3">
                    <Badge tone={statusTone(a.status)}>{a.status}</Badge>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
    </div>
  );
}
