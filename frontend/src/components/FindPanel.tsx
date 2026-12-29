import React, { useState } from "react";
import { Link } from "react-router-dom";
import { api, Prospect, useApi, useChange } from "../lib/api";
import { Button } from "./Button";
import { PitchPanel } from "./PitchPanel";
import { Badge, ErrorNote, Field, formatDate, Panel } from "./ui";

interface Import { boards: number; jobs: number; links: number; duplicates: number; errors: { line: number; message: string }[] }
interface Found { found: number; added: number; failed_engines: string[]; where: string }
type Provider = "himalayas" | "hackernews" | "web";
const NAMES: Record<string, string> = { himalayas: "Himalayas", hackernews: "Hacker News" };
interface Daily { id: string; provider: string; query: string; last_run_at: string | null; added: number; error: string | null }
interface Leads { problems: Record<Provider, string | null>; suggestions: Record<Provider, string[]>; total: number; items: Prospect[]; pitch_total: number; pitches: Prospect[]; daily: Daily[] }

const TEMPLATE = "data:text/csv;charset=utf-8," + encodeURIComponent("company,url,website,title,location,employment_type,description\n");

/** Search and CSV import, plus the list of links they bring in. */
export const FindPanel: React.FC<{ onPick: (p: Prospect) => void }> = ({ onPick }) => {
  const { data, error, refetch } = useApi<Leads>("/prospects",
    (d) => (d && !d.problems.hackernews && d.daily.some((s) => !s.last_run_at) ? 3000 : false));
  const [query, setQuery] = useState("");
  const [provider, setProvider] = useState<Provider>("himalayas");
  const [fileError, setFileError] = useState("");
  const search = useChange((q: string) => api<Found>("/searches", "POST", { query: q, provider }));
  const save = useChange((queries: string[]) => api("/saved-searches", "POST", { provider, queries }));
  const runDaily = useChange(() => api("/saved-searches/run", "POST"));
  const forget = useChange((id: string) => api(`/saved-searches/${id}`, "DELETE"));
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
                <option value="himalayas">Himalayas, contract and part-time jobs</option>
                <option value="hackernews">Hacker News, last three months of hiring posts</option>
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
          {provider !== "web" && !!data && (
            <div className="mt-3 flex flex-wrap gap-2">
              <Button variant="secondary" disabled={save.isPending} onClick={() => save.mutate(data.suggestions[provider])}>Search all of these daily</Button>
              {query.trim().length > 1 && (
                <Button variant="ghost" disabled={save.isPending} onClick={() => save.mutate([query])}>Search “{query.trim().slice(0, 30)}” daily</Button>
              )}
            </div>
          )}
          <p role="status" className="mt-3 text-sm text-ink-soft">
            {search.data && !search.isPending &&
              `${search.data.found} results from ${search.data.where}, ${search.data.added} new.${search.data.failed_engines.length ? ` No answer from ${search.data.failed_engines.join(", ")}.` : ""}`}
            {search.data && !search.isPending && provider === "himalayas" && <> They're saved in <Link to="/opportunities" className="font-semibold text-signal underline">Opportunities</Link>, from <a href="https://himalayas.app" target="_blank" rel="noreferrer" className="underline">Himalayas</a>.</>}
          </p>
        </Panel>

        <div className="grid min-w-0 gap-6">
        <Panel title="Daily searches" aside={!!data?.daily.length && <Button variant="ghost" disabled={!!data.problems.hackernews || runDaily.isPending} onClick={() => runDaily.mutate()}>Run now</Button>}>
          <p className="mb-3 text-sm text-ink-soft">
            Repeated once a day while the app is running. Job boards you turned on are read daily too, and saved jobs are rechecked.
          </p>
          <ErrorNote error={save.error ?? runDaily.error ?? forget.error} />
          {data?.daily.length === 0 && <p className="text-sm text-ink-soft">None yet. Use “Search all of these daily” to start.</p>}
          <ul className="divide-y divide-line">
            {data?.daily.map((d) => (
              <li key={d.id} className="flex items-center justify-between gap-3 py-1.5 text-sm">
                <div className="min-w-0">
                  <p className="break-words font-semibold text-ink">{d.query} <span className="font-normal text-ink-soft">on {NAMES[d.provider]}</span></p>
                  <p className={d.error ? "text-red-800" : "text-ink-soft"}>
                    {!d.last_run_at ? "Waiting to run" : d.error ?? `${d.added} new, ${formatDate(d.last_run_at)}`}
                  </p>
                </div>
                <Button variant="ghost" disabled={forget.isPending} onClick={() => forget.mutate(d.id)}>Remove<span className="sr-only"> {d.query}</span></Button>
              </li>
            ))}
          </ul>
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
      </div>

      {data && <PitchPanel items={data.pitches} total={data.pitch_total} problem={data.problems.hackernews} />}

      <div className="mb-6">
        <Panel title="Links to review" aside={!!data?.items.length && <span className="text-sm text-ink-soft">{data.total > data.items.length ? `Best ${data.items.length} of ${data.total}` : data.total}</span>}>
          <ErrorNote error={error ?? dismiss.error} retry={error ? () => refetch() : undefined} />
          {data?.items.length === 0 && <p className="text-sm text-ink-soft">Nothing to review. Links from searches and imports appear here, unverified.</p>}
          <ul className="max-h-[520px] divide-y divide-line overflow-y-auto">
            {data?.items.map((p) => (
              <li key={p.id} className="flex flex-wrap items-start justify-between gap-3 py-3">
                <div className="min-w-0 flex-1 basis-72">
                  <a href={p.url} target="_blank" rel="noreferrer" className="break-words font-semibold text-ink underline decoration-line underline-offset-4 hover:decoration-signal">{p.title}</a>
                  <p className="mt-0.5 line-clamp-3 break-words text-sm text-ink-soft">{p.snippet || p.company_name}</p>
                  <p className="mt-1 flex flex-wrap items-center gap-2 text-xs text-haze">
                    {p.kind && <Badge>Job board</Badge>}
                    {p.geography?.startsWith("confirmed") && <Badge tone="good">Looks open to India</Badge>}
                    {p.geography === "restricted" && <Badge tone="bad">Probably not open to India</Badge>}
                    {p.engagement === "compatible" && <Badge tone="good">Looks part-time or contract</Badge>}
                    {p.engagement === "incompatible" && <Badge tone="bad">Probably too many hours</Badge>}
                    {p.posted_at && <time dateTime={p.posted_at}>Posted {new Date(p.posted_at).toLocaleDateString(undefined, { dateStyle: "medium" })}</time>}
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
