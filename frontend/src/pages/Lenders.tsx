import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../api/client";
import { Badge, Button, Card, ErrorBanner, Field, SectionTitle, Spinner, TextInput } from "../components/ui";

function slugify(value: string): string {
  return value
    .toLowerCase()
    .trim()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "");
}

function LenderForm({ onClose }: { onClose: () => void }) {
  const queryClient = useQueryClient();
  const navigate = useNavigate();
  const [name, setName] = useState("");
  const [slug, setSlug] = useState("");
  const [description, setDescription] = useState("");

  const create = useMutation({
    mutationFn: () =>
      api.createLender({
        name,
        slug: slug || slugify(name),
        description: description || null,
      }),
    onSuccess: (lender) => {
      queryClient.invalidateQueries({ queryKey: ["lenders"] });
      navigate(`/lenders/${lender.id}`);
    },
  });

  return (
    <Card className="mb-6 border-dashed p-5">
      <SectionTitle>New lender</SectionTitle>
      <div className="grid gap-3 sm:grid-cols-2">
        <Field label="Name">
          <TextInput value={name} onChange={(e) => setName(e.target.value)} placeholder="e.g. Summit Equipment Finance" />
        </Field>
        <Field label="Slug (optional)" hint="Auto-generated from name if blank">
          <TextInput value={slug} onChange={(e) => setSlug(e.target.value)} placeholder={name ? slugify(name) : "summit-equipment"} />
        </Field>
        <Field label="Description (optional)">
          <TextInput value={description} onChange={(e) => setDescription(e.target.value)} />
        </Field>
      </div>
      {create.isError && <p className="mt-2 text-xs text-red-600">{(create.error as Error).message}</p>}
      <div className="mt-3 flex gap-2">
        <Button onClick={() => create.mutate()} disabled={!name || create.isPending}>
          {create.isPending ? "Creating…" : "Create lender"}
        </Button>
        <Button variant="secondary" onClick={onClose}>
          Cancel
        </Button>
      </div>
    </Card>
  );
}

export default function Lenders() {
  const [adding, setAdding] = useState(false);
  const { data, isLoading, error } = useQuery({
    queryKey: ["lenders"],
    queryFn: api.listLenders,
  });

  return (
    <div>
      <div className="mb-2 flex items-center justify-between">
        <h1 className="text-2xl font-bold text-slate-900">Lenders &amp; Policies</h1>
        {!adding && <Button onClick={() => setAdding(true)}>+ New lender</Button>}
      </div>
      <p className="mb-6 text-sm text-slate-500">
        Each lender's credit policy is modeled as programs (tiers) and typed rules. Open a
        lender to view, add and edit the rules that gate it.
      </p>

      {adding && <LenderForm onClose={() => setAdding(false)} />}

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
