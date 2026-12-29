import React from "react";
import { Link, useSearchParams } from "react-router-dom";
import { Button } from "../components/Button";
import { Badge, Check, DemoBadge, Empty, ErrorNote, Field, Loading, PageHeader, StatusBadge } from "../components/ui";
import { api, Row, useApi, useChange } from "../lib/api";

const PAGE = 25;

export const OpportunitiesPage: React.FC = () => {
  // Filters live in the URL, so Back returns to the same list.
  const [params, setParams] = useSearchParams();
  const get = (k: string) => params.get(k) ?? "";
  const set = (key: string, value: string) =>
    setParams((p) => {
      if (value) p.set(key, value);
      else p.delete(key);
      if (key !== "offset") p.delete("offset");
      return p;
    }, { replace: key !== "offset" });
  const offset = Number(get("offset")) || 0;
  const query = new URLSearchParams(params);
  if (!query.has("per_company")) query.set("per_company", "3");
  const { data, error, refetch } = useApi<{ total: number; ai_training: number; more_from_companies: number; items: Row[] }>(`/opportunities?limit=${PAGE}&${query}`);
  const hide = useChange((o: Row) => api(`/companies/${o.company_id}`, "PATCH", { hidden: !o.company_hidden }));

  return (
    <>
      <PageHeader title="Opportunities">Best fit first. The score ranks jobs; it never overrides eligibility.</PageHeader>

      <div className="panel mb-5 grid items-end gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Field label="Search">
          <input type="search" className="field-input" value={get("q")} onChange={(e) => set("q", e.target.value)} placeholder="Title, company or text" />
        </Field>
        <Field label="Country">
          <select className="field-input" value={get("geography")} onChange={(e) => set("geography", e.target.value)}>
            <option value="">Any</option>
            <option value="confirmed">Confirmed for India</option>
            <option value="conditional">Conditions apply</option>
            <option value="unknown">Not stated</option>
            <option value="restricted">Not open to India</option>
          </select>
        </Field>
        <Field label="Status">
          <select className="field-input" value={get("status") || "open"} onChange={(e) => set("status", e.target.value === "open" ? "" : e.target.value)}>
            <option value="open">Open</option>
            <option value="dismissed">Dismissed</option>
            <option value="closed">Closed</option>
          </select>
        </Field>
        <Field label="Posted">
          <select className="field-input" value={get("posted_days")} onChange={(e) => set("posted_days", e.target.value)}>
            <option value="">Any time</option>
            <option value="7">Last 7 days</option>
            <option value="14">Last 14 days</option>
            <option value="30">Last 30 days</option>
          </select>
        </Field>
        <Field label="Hours">
          <select className="field-input" value={get("hours")} onChange={(e) => set("hours", e.target.value)}>
            <option value="">Any</option>
            <option value="no_full_time">Doesn't mention full-time</option>
            <option value="confirmed">Confirmed within your hours</option>
          </select>
        </Field>
        <Field label="Least pay, US$ an hour">
          <input type="number" min={0} max={10000} className="field-input" value={get("min_pay")} onChange={(e) => set("min_pay", e.target.value)} placeholder="Unstated pay still shows" />
        </Field>
        <div className="space-y-2 sm:col-span-2">
          <Check checked={get("per_company") === "0"} onChange={(v) => set("per_company", v ? "0" : "")}>
            Show more than 3 jobs per company{!!data?.more_from_companies && ` (${data.more_from_companies} more)`}
          </Check>
          <Check checked={get("include_ai_training") === "true"} onChange={(v) => set("include_ai_training", v ? "true" : "")}>
            Show AI-training gigs{!!data?.ai_training && ` (${data.ai_training})`}
          </Check>
          <Check checked={get("include_excluded") === "true"} onChange={(v) => set("include_excluded", v ? "true" : "")}>
            Show excluded jobs
          </Check>
          <Check checked={get("include_hidden") === "true"} onChange={(v) => set("include_hidden", v ? "true" : "")}>
            Show hidden companies
          </Check>
        </div>
      </div>

      <ErrorNote error={error ?? hide.error} retry={error ? () => refetch() : undefined} />
      {!data && !error && <Loading />}
      {data?.total === 0 && (
        <Empty title="No jobs match">
          Change the filters, or <Link to="/discover" className="font-semibold text-signal underline">add a job source</Link>.
        </Empty>
      )}
      <ul className="space-y-3">
        {data?.items.map((o) => (
          <li key={o.id} className="panel flex flex-wrap items-center gap-2 transition hover:border-signal/40">
            <Link to={`/opportunities/${o.id}`} className="flex min-w-0 flex-1 basis-64 items-center gap-4">
              <span className="w-12 shrink-0 text-center font-display text-2xl font-semibold tnum text-ink" aria-label={`Fit score ${o.score ?? "not available"}`}>
                {o.score ?? "–"}
              </span>
              <span className="min-w-0 flex-1">
                <span className="block font-semibold text-ink">{o.title}</span>
                <span className="block text-sm text-ink-soft">
                  {[o.company, o.location, o.employment_type].filter(Boolean).join(" · ")}
                </span>
                <span className="mt-2 flex flex-wrap gap-1.5">
                  <StatusBadge kind="geo" value={o.geography} />
                  <StatusBadge kind="eng" value={o.engagement} />
                  {o.stale && <Badge tone="warn">Not checked recently</Badge>}
                  {o.is_pitch && <Badge>Your pitch</Badge>}
                  {o.ai_training && <Badge tone="warn">AI-training gig</Badge>}
                  {o.pay && <Badge>{[o.pay.min, o.pay.max].filter(Boolean).map(Number).join("–")} {o.pay.currency} {o.pay.unit}</Badge>}
                  {o.is_demo && <DemoBadge />}
                </span>
                <span className="mt-1.5 block text-xs text-haze">
                  {[o.published_at && `Posted ${new Date(o.published_at).toLocaleDateString(undefined, { dateStyle: "medium" })}`, o.source_kind === "himalayas" && "From Himalayas"].filter(Boolean).join(" · ")}
                </span>
              </span>
            </Link>
            <Button variant="ghost" disabled={hide.isPending} onClick={() => hide.mutate(o)}>{o.company_hidden ? "Unhide company" : "Hide company"}</Button>
          </li>
        ))}
      </ul>
      {data?.items.some((o) => o.source_kind === "himalayas") && (
        <p className="mt-4 text-sm text-ink-soft">Some jobs come from <a href="https://himalayas.app" target="_blank" rel="noreferrer" className="font-semibold text-signal underline">Himalayas</a>.</p>
      )}
      {data && data.total > PAGE && (
        <nav aria-label="Pages" className="mt-5 flex items-center justify-between text-sm text-ink-soft">
          <Button variant="secondary" disabled={offset === 0} onClick={() => set("offset", String(Math.max(0, offset - PAGE) || ""))}>Previous</Button>
          <span>{offset + 1}–{Math.min(offset + PAGE, data.total)} of {data.total}</span>
          <Button variant="secondary" disabled={offset + PAGE >= data.total} onClick={() => set("offset", String(offset + PAGE))}>Next</Button>
        </nav>
      )}
    </>
  );
};
