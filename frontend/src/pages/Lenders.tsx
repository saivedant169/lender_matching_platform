import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { api } from "../api/client";
import { Badge, Card, ErrorBanner, Spinner } from "../components/ui";

export default function Lenders() {
  const { data, isLoading, error } = useQuery({
    queryKey: ["lenders"],
    queryFn: api.listLenders,
  });

  return (
    <div>
      <div className="mb-2 flex items-center justify-between">
        <h1 className="text-2xl font-bold text-slate-900">Lenders &amp; Policies</h1>
      </div>
      <p className="mb-6 text-sm text-slate-500">
        Each lender's credit policy is modeled as programs (tiers) and typed rules. Open a
        lender to view and edit the rules that gate it.
      </p>

      {isLoading && <Spinner />}
      {error && <ErrorBanner message={(error as Error).message} />}

      <div className="grid gap-4 sm:grid-cols-2">
        {data?.map((l) => (
          <Link key={l.id} to={`/lenders/${l.id}`}>
            <Card className="h-full p-5 transition hover:border-slate-400 hover:shadow-md">
              <div className="flex items-center justify-between">
                <h3 className="text-base font-semibold text-slate-900">{l.name}</h3>
                {l.active ? <Badge tone="green">Active</Badge> : <Badge tone="slate">Inactive</Badge>}
              </div>
              {l.description && <p className="mt-2 text-sm text-slate-600">{l.description}</p>}
              {l.source_document && (
                <p className="mt-3 text-xs text-slate-400">Source: {l.source_document}</p>
              )}
            </Card>
          </Link>
        ))}
      </div>
    </div>
  );
}
