import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Button } from "../components/Button";
import { FindPanel } from "../components/FindPanel";
import { Badge, Check, ErrorNote, Field, formatDate, Loading, PageHeader, Panel } from "../components/ui";
import { api, Prospect, Run, Source, useApi, useChange } from "../lib/api";

const KINDS: Record<string, string> = { greenhouse: "Greenhouse", lever: "Lever", lever_eu: "Lever (EU)", ashby: "Ashby", manual: "Manual" };
const ACTIVE = ["queued", "leased", "retry_wait"];
const RUN_LABEL: Record<string, string> = { queued: "Waiting", leased: "Running", retry_wait: "Will retry", succeeded: "Done", failed: "Failed", cancelled: "Cancelled" };

const SourceRow: React.FC<{ s: Source }> = ({ s }) => {
  const [reviewed, setReviewed] = useState(false);
  const toggle = useChange((enabled: boolean) => api(`/sources/${s.id}`, "PATCH", { enabled, terms_reviewed: reviewed }));
  return (
    <li className="py-3">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="font-semibold text-ink">{s.company}</p>
          <p className="text-sm text-ink-soft">{KINDS[s.kind]} · {s.board}</p>
        </div>
        {s.enabled ? (
          <span className="flex items-center gap-2">
            <Badge tone="good">On</Badge>
            <Button variant="ghost" disabled={toggle.isPending} onClick={() => toggle.mutate(false, { onSuccess: () => setReviewed(false) })}>Turn off</Button>
          </span>
        ) : (
          <Button variant="secondary" disabled={!reviewed || toggle.isPending} onClick={() => toggle.mutate(true)}>Turn on</Button>
        )}
      </div>
      {s.disabled_reason && <p className="mt-1 text-sm text-red-800">Turned off: {s.disabled_reason}</p>}
      {!s.enabled && (
        <div className="mt-2">
          <Check checked={reviewed} onChange={setReviewed}>
            I have checked the{" "}
            <a href={s.terms_url} target="_blank" rel="noreferrer" className="font-semibold text-signal underline">source's terms</a>{" "}
            and may use it.
          </Check>
        </div>
      )}
      <ErrorNote error={toggle.error} />
    </li>
  );
};

const EMPTY_JOB = { company_name: "", url: "", title: "", location: "", employment_type: "", description: "" };
const EMPTY_SOURCE = { company_name: "", website: "", kind: "greenhouse", board: "" };

export const DiscoverPage: React.FC = () => {
  const navigate = useNavigate();
  const sources = useApi<{ discovery_enabled: boolean; items: Source[] }>("/sources");
  const runs = useApi<Run[]>("/runs", (data) => (data?.some((r) => ACTIVE.includes(r.status)) ? 3000 : false));
  const [job, setJob] = useState(EMPTY_JOB);
  const [src, setSrc] = useState(EMPTY_SOURCE);
  const start = useChange(() => api<{ queued: number }>("/discoveries", "POST"));
  const cancel = useChange((id: string) => api(`/runs/${id}/cancel`, "POST"));
  const addJob = useChange(() => api<{ id: string }>("/opportunities", "POST", job));
  const addSource = useChange(() => api("/sources", "POST", { ...src, website: src.website || null }));

  /** Fill in the matching form and take the owner to it; they check it before anything is added. */
  const pick = (p: Prospect) => {
    if (p.kind && p.board) setSrc({ company_name: p.company_name || decodeURIComponent(p.board), website: "", kind: p.kind, board: p.board });
    else setJob({ ...EMPTY_JOB, company_name: p.company_name, url: p.url, title: p.title.slice(0, 300), location: p.location, description: p.origin === "Hacker News" ? p.snippet : "" });
    const form = document.getElementById(p.kind ? "add-board" : "add-job");
    form?.scrollIntoView({ block: "center" });
    form?.querySelector("input")?.focus({ preventScroll: true });
  };

  if (sources.error && !sources.data) return <ErrorNote error={sources.error} retry={() => sources.refetch()} />;
  if (!sources.data) return <Loading />;
  const on = sources.data.discovery_enabled;
  const jobField = (key: keyof typeof job, label: string, required = false, type = "text") => (
    <Field label={required ? label : `${label} (optional)`}>
      <input type={type} required={required} className="field-input" value={job[key]} onChange={(e) => setJob({ ...job, [key]: e.target.value })} />
    </Field>
  );

  return (
    <>
      <PageHeader
        title="Discover"
        actions={
          <Button disabled={!on || start.isPending || !sources.data.items.some((s) => s.enabled)} onClick={() => start.mutate()}>
            Check job boards now
          </Button>
        }
      >
        Find companies, then choose which job boards to read.
      </PageHeader>
      {!on && (
        <div className="mb-5 rounded-lg border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-900">
          Internet access is off. To check job boards, set <code>DISCOVERY_ENABLED=true</code> in <code>backend/.env</code> and restart the backend. You can still paste jobs in.
        </div>
      )}
      <ErrorNote error={start.error ?? cancel.error} />
      {start.data && <p role="status" className="mb-4 text-sm text-ink-soft">{start.data.queued ? `Checking ${start.data.queued} job board(s).` : "Every job board you turned on is already being checked."}</p>}

      <FindPanel onPick={pick} />

      <div className="grid items-start gap-6 lg:grid-cols-2">
        <Panel title="Job boards">
          {sources.data.items.length === 0 && <p className="text-sm text-ink-soft">None yet. Add a company below.</p>}
          <ul className="divide-y divide-line">{sources.data.items.map((s) => <SourceRow key={s.id} s={s} />)}</ul>
          <form
            id="add-board"
            className="mt-4 space-y-3 border-t border-line pt-4"
            onSubmit={(e) => {
              e.preventDefault();
              addSource.mutate(undefined, { onSuccess: () => setSrc(EMPTY_SOURCE) });
            }}
          >
            <ErrorNote error={addSource.error} />
            <div className="grid gap-3 sm:grid-cols-2">
              <Field label="Company"><input required className="field-input" value={src.company_name} onChange={(e) => setSrc({ ...src, company_name: e.target.value })} /></Field>
              <Field label="Company website (optional)"><input type="url" placeholder="https://" className="field-input" value={src.website} onChange={(e) => setSrc({ ...src, website: e.target.value })} /></Field>
              <Field label="Job board type">
                <select className="field-input" value={src.kind} onChange={(e) => setSrc({ ...src, kind: e.target.value })}>
                  {["greenhouse", "lever", "lever_eu", "ashby"].map((k) => <option key={k} value={k}>{KINDS[k]}</option>)}
                </select>
              </Field>
              <Field label="Board name" hint="The part after the site name, like jobs.lever.co/NAME">
                <input required className="field-input" value={src.board} onChange={(e) => setSrc({ ...src, board: e.target.value })} />
              </Field>
            </div>
            <Button type="submit" variant="secondary" disabled={addSource.isPending}>Add job board</Button>
          </form>
        </Panel>

        <Panel title="Add one job">
          <form
            id="add-job"
            className="space-y-3"
            onSubmit={(e) => {
              e.preventDefault();
              addJob.mutate(undefined, { onSuccess: ({ id }) => navigate(`/opportunities/${id}`) });
            }}
          >
            <ErrorNote error={addJob.error} />
            <div className="grid gap-3 sm:grid-cols-2">
              {jobField("company_name", "Company", true)}
              {jobField("title", "Job title", true)}
            </div>
            {jobField("url", "Job page address", true, "url")}
            <div className="grid gap-3 sm:grid-cols-2">
              {jobField("location", "Location")}
              {jobField("employment_type", "Contract type")}
            </div>
            <Field label={on ? "Job text (optional)" : "Job text"} hint={on ? "Leave empty to read the page itself, if the site allows it." : undefined}>
              <textarea required={!on} className="field-input min-h-[140px]" maxLength={60000} value={job.description} onChange={(e) => setJob({ ...job, description: e.target.value })} />
            </Field>
            <Button type="submit" variant="secondary" disabled={addJob.isPending}>{addJob.isPending ? "Adding…" : "Add job"}</Button>
          </form>
        </Panel>
      </div>

      <div className="mt-6">
        <Panel title="Recent checks">
          <ErrorNote error={runs.error} retry={() => runs.refetch()} />
          {runs.data?.length === 0 && <p className="text-sm text-ink-soft">No job boards have been checked yet.</p>}
          <ul className="divide-y divide-line">
            {runs.data?.map((r) => (
              <li key={r.id} className="flex flex-wrap items-center justify-between gap-3 py-2.5 text-sm">
                <span className="min-w-0">
                  <span className="font-semibold text-ink">{r.company}</span>{" "}
                  <span className="text-ink-soft">
                    {r.error ?? (r.counts ? `${r.counts.found} found, ${r.counts.created} new, ${r.counts.updated} changed, ${r.counts.closed} closed${r.counts.skipped ? `, ${r.counts.skipped} unreadable` : ""}` : "")}
                    {r.next_attempt_at && ` Next try ${formatDate(r.next_attempt_at)}.`}
                  </span>
                </span>
                <span className="flex items-center gap-3">
                  <Badge tone={r.status === "succeeded" ? "good" : r.status === "failed" ? "bad" : "plain"}>{RUN_LABEL[r.status]}</Badge>
                  <time className="text-haze" dateTime={r.created_at}>{formatDate(r.created_at)}</time>
                  {ACTIVE.includes(r.status) && <button className="font-semibold text-signal underline" onClick={() => cancel.mutate(r.id)}>Cancel</button>}
                </span>
              </li>
            ))}
          </ul>
        </Panel>
      </div>
    </>
  );
};
