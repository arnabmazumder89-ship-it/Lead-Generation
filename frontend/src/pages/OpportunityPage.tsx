import React from "react";
import { Link, useParams } from "react-router-dom";
import { Button } from "../components/Button";
import { DraftEditor } from "../components/DraftEditor";
import { Badge, Check, DemoBadge, ErrorNote, formatDate, Loading, PageHeader, Panel, StatusBadge } from "../components/ui";
import { api, Detail, useApi, useChange } from "../lib/api";

const COMPONENTS: Record<string, string> = {
  skill_match: "Skills",
  geographic_fit: "Country",
  engagement_fit: "Hours and contract",
  seniority_fit: "Seniority",
  signal_strength: "Source quality",
  freshness: "Freshness",
};
const TRUST: Record<string, string> = {
  first_party: "Read directly from the source",
  owner_supplied: "Pasted in by you, not verified",
  aggregator: "Read from a job site, not the company itself",
  demo: "Demo data",
};

const Score: React.FC<{ match: NonNullable<Detail["match"]> }> = ({ match }) => (
  <Panel title="Fit score" aside={<span className="font-display text-3xl font-semibold tnum text-ink">{match.score}</span>}>
    <dl className="space-y-3">
      {Object.entries(match.weights).map(([key, weight]) => {
        const value = match.components[key];
        return (
          <div key={key}>
            <div className="flex justify-between text-sm">
              <dt className="text-ink">{COMPONENTS[key]}</dt>
              <dd className="tnum text-ink-soft">{(value * weight * 100).toFixed(1).replace(/\.0$/, "")} of {Math.round(weight * 100)}</dd>
            </div>
            <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-brand-softer" aria-hidden="true">
              <div className="h-full rounded-full bg-signal" style={{ width: `${value * 100}%` }} />
            </div>
          </div>
        );
      })}
    </dl>
    {match.missing.length > 0 && (
      <ul className="mt-4 list-disc space-y-1 border-t border-line pl-5 pt-3 text-sm text-ink-soft">
        {match.missing.map((m) => <li key={m}>{m}</li>)}
      </ul>
    )}
  </Panel>
);

const CompanyPanel: React.FC<{ o: Detail }> = ({ o }) => {
  const change = useChange((body: { do_not_contact?: boolean; hidden?: boolean }) => api(`/companies/${o.company_id}`, "PATCH", body));
  return (
    <Panel title="Company">
      <ErrorNote error={change.error} />
      <div className="space-y-2">
        <Check checked={o.do_not_contact} onChange={(v) => change.mutate({ do_not_contact: v })}>Do not contact this company</Check>
        <Check checked={o.company_hidden} onChange={(v) => change.mutate({ hidden: v })}>Hide its jobs from the list</Check>
      </div>
    </Panel>
  );
};

export const OpportunityPage: React.FC = () => {
  const { id } = useParams();
  const { data: o, error, refetch } = useApi<Detail>(`/opportunities/${id}`);
  const status = useChange((s: string) => api(`/opportunities/${id}`, "PATCH", { status: s }));
  const write = useChange((use_model: boolean) => api(`/opportunities/${id}/draft`, "POST", { use_model }));

  if (error && !o) return <ErrorNote error={error} retry={() => refetch()} />;
  if (!o) return <Loading />;

  return (
    <>
      <Link to="/opportunities" className="mb-3 inline-block text-sm font-semibold text-signal underline">All opportunities</Link>
      <PageHeader
        title={o.title}
        actions={
          <>
            <a href={o.url} target="_blank" rel="noreferrer" className="inline-flex items-center rounded-lg border border-line bg-card px-4 py-2.5 text-sm font-semibold text-ink hover:border-moss/50">
              Open job page
            </a>
            {o.status !== "closed" && (
              <Button variant="ghost" disabled={status.isPending} onClick={() => status.mutate(o.status === "open" ? "dismissed" : "open")}>
                {o.status === "open" ? "Dismiss" : "Restore"}
              </Button>
            )}
          </>
        }
      >
        {[o.company, o.location, o.employment_type].filter(Boolean).join(" · ")}
      </PageHeader>
      <div className="mb-6 flex flex-wrap gap-1.5">
        <StatusBadge kind="geo" value={o.geography} />
        <StatusBadge kind="eng" value={o.engagement} />
        {o.status !== "open" && <Badge>{o.status}</Badge>}
        {o.stale && <Badge tone="warn">Not checked recently</Badge>}
        {o.is_demo && <DemoBadge />}
        {o.ai_training && <Badge tone="warn">AI-training gig</Badge>}
        {o.is_pitch && <Badge>Your pitch, not an application</Badge>}
        {o.pay && <Badge>{[o.pay.min, o.pay.max].filter(Boolean).join("–")} {o.pay.currency} {o.pay.unit}</Badge>}
      </div>
      <ErrorNote error={error ?? status.error} />

      <div className="grid items-start gap-6 lg:grid-cols-[minmax(0,3fr)_minmax(0,2fr)]">
        <div className="space-y-6">
          <Panel title="Evidence">
            <p className="mb-3 text-sm text-ink-soft">{TRUST[o.trust_level]}. Last checked {formatDate(o.last_verified_at)}.{o.source_kind === "himalayas" && <> Source: <a href={o.url} target="_blank" rel="noreferrer" className="font-semibold text-signal underline">this job on Himalayas</a>.</>}</p>
            {["geography", "engagement"].map((purpose) => {
              const rows = o.evidence.filter((e) => e.purpose === purpose);
              return (
                <div key={purpose} className="mb-4">
                  <h3 className="field-label">{purpose === "geography" ? "Country" : "Hours and contract"}</h3>
                  {rows.length === 0 && <p className="text-sm text-ink-soft">The posting doesn't say.</p>}
                  <ul className="space-y-2">
                    {rows.map((e) => (
                      <li key={e.id} className="border-l-2 border-signal/40 pl-3 text-sm">
                        <span className="text-ink-soft">{e.note}</span>
                        <q className="block text-ink">{e.excerpt}</q>
                      </li>
                    ))}
                  </ul>
                </div>
              );
            })}
            <h3 className="field-label">Skills named</h3>
            <ul className="flex flex-wrap gap-1.5">
              {o.match?.requirements.map((r) => (
                <li key={r.skill}>
                  <Badge tone={r.matched ? "good" : "plain"}>
                    {r.skill}{r.must_have ? "" : " (optional)"}{r.matched ? ", on your CV" : ", gap"}
                  </Badge>
                </li>
              ))}
            </ul>
          </Panel>

          <div id="draft">
            <Panel title="Draft">
              <ErrorNote error={write.error} />
              {o.draft ? (
                <DraftEditor key={o.draft.content_hash} draft={o.draft} />
              ) : (
                <p className="text-sm text-ink-soft">Uses only the skills you have confirmed.</p>
              )}
              <div className="mt-4 flex flex-wrap items-center gap-2 border-t border-line pt-4">
                <Button variant="secondary" disabled={write.isPending || o.excluded} onClick={() => write.mutate(false)}>
                  {o.draft ? "New template version" : "Write from template"}
                </Button>
                <Button variant="secondary" disabled={write.isPending || o.excluded} onClick={() => write.mutate(true)}>
                  Write with local AI
                </Button>
                <span role="status" className="text-xs text-haze">
                  {write.isPending ? "Writing… the local model can take a few minutes." : o.excluded ? "This job excludes you, so there is nothing to draft." : ""}
                </span>
              </div>
            </Panel>
          </div>

          <Panel title="Full posting">
            <div className="max-h-[480px] overflow-y-auto whitespace-pre-wrap text-sm leading-relaxed text-ink-soft" tabIndex={0}>{o.description}</div>
          </Panel>
        </div>
        <div className="space-y-6">
          {o.match && <Score match={o.match} />}
          <CompanyPanel o={o} />
        </div>
      </div>
    </>
  );
};
