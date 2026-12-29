import React, { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { Button } from "../components/Button";
import { DraftEditor } from "../components/DraftEditor";
import { Badge, Check, DemoBadge, ErrorNote, Field, formatDate, Loading, PageHeader, Panel, StatusBadge } from "../components/ui";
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

const ClearancePanel: React.FC<{ o: Detail }> = ({ o }) => {
  const [form, setForm] = useState({ state: "cleared", scope: "opportunity", note: "", attest: false, expires: "" });
  const add = useChange(() =>
    api(`/opportunities/${o.id}/clearances`, "POST", {
      state: form.state,
      scope: form.scope,
      note: form.note,
      owner_attestation: form.state === "cleared" && form.attest,
      expires_at: form.state === "cleared" && form.expires ? new Date(`${form.expires}T23:59:59`).toISOString() : null,
    })
  );
  const revoke = useChange((id: string) => api(`/clearances/${id}/revoke`, "POST"));
  const suppress = useChange((v: boolean) => api(`/companies/${o.company_id}`, "PATCH", { do_not_contact: v }));
  const cleared = form.state === "cleared";

  return (
    <Panel title="Employer clearance" aside={<StatusBadge value={o.clearance} />}>
      <p className="mb-4 text-sm text-ink-soft">
        Record a decision you already have. This app can't check your employer's rules. Leave out client names and anything confidential.
      </p>
      <ErrorNote error={add.error ?? revoke.error ?? suppress.error} />
      <form
        className="space-y-3"
        onSubmit={(e) => {
          e.preventDefault();
          add.mutate(undefined, { onSuccess: () => setForm({ ...form, note: "", attest: false }) });
        }}
      >
        <div className="grid gap-3 sm:grid-cols-2">
          <Field label="Decision">
            <select className="field-input" value={form.state} onChange={(e) => setForm({ ...form, state: e.target.value })}>
              <option value="cleared">Cleared</option>
              <option value="pending">Pending</option>
              <option value="blocked">Blocked</option>
            </select>
          </Field>
          <Field label="Applies to">
            <select className="field-input" value={form.scope} onChange={(e) => setForm({ ...form, scope: e.target.value })}>
              <option value="opportunity">This job only</option>
              <option value="company">Whole company</option>
            </select>
          </Field>
        </div>
        {cleared && (
          <Field label="Valid until">
            <input type="date" required className="field-input" value={form.expires} onChange={(e) => setForm({ ...form, expires: e.target.value })} />
          </Field>
        )}
        <Field label="Note (optional)">
          <input className="field-input" maxLength={1000} value={form.note} onChange={(e) => setForm({ ...form, note: e.target.value })} />
        </Field>
        {cleared && (
          <Check checked={form.attest} onChange={(attest) => setForm({ ...form, attest })}>
            I have the approval I need for this work.
          </Check>
        )}
        <Button type="submit" variant="secondary" disabled={add.isPending || (cleared && !form.attest)}>Record decision</Button>
      </form>
      {o.clearance_reviews.length > 0 && (
        <ul className="mt-4 divide-y divide-line border-t border-line text-sm">
          {o.clearance_reviews.map((r) => (
            <li key={r.id} className="flex items-center justify-between gap-3 py-2">
              <span className={r.revoked_at ? "text-haze line-through" : "text-ink"}>
                {r.state} for {r.scope === "company" ? "the company" : "this job"}, {formatDate(r.reviewed_at)}
                {r.expires_at && `, until ${new Date(r.expires_at).toLocaleDateString()}`}
                {r.note && ` (${r.note})`}
              </span>
              {!r.revoked_at && <button className="font-semibold text-signal underline" onClick={() => revoke.mutate(r.id)}>Revoke</button>}
            </li>
          ))}
        </ul>
      )}
      <div className="mt-4 border-t border-line pt-4">
        <Check checked={o.do_not_contact} onChange={(v) => suppress.mutate(v)}>Do not contact this company</Check>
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
        {o.is_pitch && <Badge>Your pitch, not an application</Badge>}
        {o.pay && <Badge>{[o.pay.min, o.pay.max].filter(Boolean).join("–")} {o.pay.currency} {o.pay.unit}</Badge>}
      </div>
      <ErrorNote error={error ?? status.error} />

      <div className="grid items-start gap-6 lg:grid-cols-[minmax(0,3fr)_minmax(0,2fr)]">
        <div className="space-y-6">
          <Panel title="Evidence">
            <p className="mb-3 text-sm text-ink-soft">{TRUST[o.trust_level]}. Last checked {formatDate(o.last_verified_at)}.</p>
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
          <ClearancePanel o={o} />
        </div>
      </div>
    </>
  );
};
