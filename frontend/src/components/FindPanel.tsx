import React, { useState } from "react";
import { api, Prospect, useApi, useChange } from "../lib/api";
import { Button } from "./Button";
import { Badge, ErrorNote, Field, Panel } from "./ui";

interface Import { boards: number; jobs: number; links: number; duplicates: number; errors: { line: number; message: string }[] }
interface Found { found: number; added: number; failed_engines: string[]; where: string }
type Provider = "hackernews" | "web";

const TEMPLATE = "data:text/csv;charset=utf-8," + encodeURIComponent("company,url,website,title,location,employment_type,description\n");

/** Search and CSV import, plus the list of links they bring in. */
export const FindPanel: React.FC<{ onPick: (p: Prospect) => void }> = ({ onPick }) => {
  const { data, error, refetch } = useApi<{ problems: Record<Provider, string | null>; suggestions: Record<Provider, string[]>; items: Prospect[] }>("/prospects");
  const [query, setQuery] = useState("");
  const [provider, setProvider] = useState<Provider>("hackernews");
  const [fileError, setFileError] = useState("");
  const search = useChange((q: string) => api<Found>("/searches", "POST", { query: q, provider }));
  const upload = useChange((text: string) => api<Import>("/imports/csv", "POST", { text }));
  const dismiss = useChange((id: string) => api(`/prospects/${id}`, "PATCH", { status: "dismissed" }));

  const readFile = async (input: HTMLInputElement) => {
    const file = input.files?.[0];
    if (!file) return;
    setFileError("");
    if (file.size > 2_000_000) setFileError("Choose a CSV file under 2 MB.");
    else upload.mutate(await file.text());
    input.value = ""; // so the same file can be chosen again after a fix
  };

  const problem = data?.problems[provider];
  const off = !data || !!problem || search.isPending;
  return (
    <>
      <div className="mb-6 grid items-start gap-6 lg:grid-cols-2">
        <Panel title="Search">
          {problem && <p className="mb-3 text-sm text-ink-soft">{problem}</p>}
          <ErrorNote error={search.error} />
          <div className="mb-3">
            <Field label="Where">
              <select className="field-input" value={provider} onChange={(e) => { setProvider(e.target.value as Provider); search.reset(); }}>
                <option value="hackernews">Hacker News, this month's hiring thread</option>
                <option value="web">The web, through your SearXNG</option>
              </select>
            </Field>
          </div>
          <form className="flex items-end gap-2" onSubmit={(e) => { e.preventDefault(); search.mutate(query); }}>
            <div className="min-w-0 flex-1">
              <Field label="Search for">
                <input type="search" required minLength={2} maxLength={200} className="field-input" value={query} onChange={(e) => setQuery(e.target.value)} />
              </Field>
            </div>
            <Button type="submit" variant="secondary" disabled={off}>{search.isPending ? "Searching…" : "Search"}</Button>
          </form>
          <p className="field-label mt-4">Ideas from your skills</p>
          <ul className="space-y-1.5">
            {data?.suggestions[provider].map((s) => (
              <li key={s}>
                <button type="button" onClick={() => setQuery(s)} className="text-left text-sm text-signal underline decoration-line underline-offset-4 hover:decoration-signal">{s}</button>
              </li>
            ))}
          </ul>
          <p role="status" className="mt-3 text-sm text-ink-soft">
            {search.data && !search.isPending &&
              `${search.data.found} results from ${search.data.where}, ${search.data.added} new.${search.data.failed_engines.length ? ` No answer from ${search.data.failed_engines.join(", ")}.` : ""}`}
          </p>
        </Panel>

        <Panel title="Import a CSV" aside={<a href={TEMPLATE} download="startup-radar.csv" className="text-sm font-semibold text-signal underline">Download template</a>}>
          <p className="mb-3 text-sm text-ink-soft">
            Each row needs a company and a web address. Rows with a title and description become jobs. Job boards are added turned off.
          </p>
          <ErrorNote error={upload.error} />
          {fileError && <p role="alert" className="mb-3 text-sm text-red-800">{fileError}</p>}
          <Field label="CSV file">
            <input type="file" accept=".csv,text/csv" disabled={upload.isPending} className="block w-full text-sm text-ink-soft" onChange={(e) => readFile(e.target)} />
          </Field>
          <div role="status" className="mt-3 text-sm text-ink-soft">
            {upload.isPending && "Importing…"}
            {upload.data && !upload.isPending && (
              <>
                <p>Added {upload.data.jobs} jobs, {upload.data.boards} job boards and {upload.data.links} links. {upload.data.duplicates} already known.</p>
                {upload.data.errors.length > 0 && (
                  <ul className="mt-2 max-h-40 list-disc overflow-y-auto pl-5 text-red-800">
                    {upload.data.errors.map((e) => <li key={e.line}>Line {e.line}: {e.message}</li>)}
                  </ul>
                )}
              </>
            )}
          </div>
        </Panel>
      </div>

      <div className="mb-6">
        <Panel title="Links to review" aside={!!data?.items.length && <span className="text-sm text-ink-soft">{data.items.length}{data.items.length === 200 && "+"}</span>}>
          <ErrorNote error={error ?? dismiss.error} retry={error ? () => refetch() : undefined} />
          {data?.items.length === 0 && <p className="text-sm text-ink-soft">Nothing to review. Links from searches and imports appear here, unverified.</p>}
          <ul className="max-h-[520px] divide-y divide-line overflow-y-auto">
            {data?.items.map((p) => (
              <li key={p.id} className="flex flex-wrap items-start justify-between gap-3 py-3">
                <div className="min-w-0 flex-1 basis-72">
                  <a href={p.url} target="_blank" rel="noreferrer" className="break-words font-semibold text-ink underline decoration-line underline-offset-4 hover:decoration-signal">{p.title}</a>
                  <p className="mt-0.5 line-clamp-3 break-words text-sm text-ink-soft">{p.snippet || p.company_name}</p>
                  <p className="mt-1 flex flex-wrap items-center gap-2 text-xs text-haze">
                    {p.kind && <Badge tone="good">Job board</Badge>}
                    <span className="break-all">{new URL(p.url).hostname}</span>
                  </p>
                </div>
                <div className="flex gap-1">
                  <Button variant="secondary" onClick={() => onPick(p)}>{p.kind ? "Add board" : "Add job"}</Button>
                  <Button variant="ghost" disabled={dismiss.isPending} onClick={() => dismiss.mutate(p.id)}>Dismiss</Button>
                </div>
              </li>
            ))}
          </ul>
        </Panel>
      </div>
    </>
  );
};
