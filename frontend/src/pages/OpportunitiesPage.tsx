import React from "react";
import { Link, useSearchParams } from "react-router-dom";
import { Button } from "../components/Button";
import { Badge, Check, DemoBadge, Empty, ErrorNote, Field, Loading, PageHeader, StatusBadge } from "../components/ui";
import { Row, useApi } from "../lib/api";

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
  const { data, error, refetch } = useApi<{ total: number; items: Row[] }>(`/opportunities?limit=${PAGE}&${params}`);

  return (
    <>
      <PageHeader title="Opportunities">Best fit first. The score ranks jobs; it never overrides eligibility or clearance.</PageHeader>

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
        <div className="pb-2.5">
          <Check checked={get("include_excluded") === "true"} onChange={(v) => set("include_excluded", v ? "true" : "")}>
            Show excluded jobs
          </Check>
        </div>
      </div>

      <ErrorNote error={error} retry={() => refetch()} />
      {!data && !error && <Loading />}
      {data?.total === 0 && (
        <Empty title="No jobs match">
          Change the filters, or <Link to="/discover" className="font-semibold text-signal underline">add a job source</Link>.
        </Empty>
      )}
      <ul className="space-y-3">
        {data?.items.map((o) => (
          <li key={o.id}>
            <Link to={`/opportunities/${o.id}`} className="panel flex items-center gap-4 transition hover:border-signal/40">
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
                  {o.is_demo && <DemoBadge />}
                </span>
              </span>
            </Link>
          </li>
        ))}
      </ul>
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
