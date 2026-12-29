import React from "react";
import { Link } from "react-router-dom";
import { Button } from "../components/Button";
import { StatReadout } from "../components/StatReadout";
import { Badge, ErrorNote, formatDate, Loading, PageHeader, Panel } from "../components/ui";
import { api, Profile, useApi, useChange } from "../lib/api";

interface Summary { open: number; eligible: number; needs_review: number; excluded: number; drafts: number; has_demo: boolean }
interface Audit { id: string; action: string; details: Record<string, unknown> | null; occurred_at: string }

const Step: React.FC<{ done: boolean; to: string; children: React.ReactNode }> = ({ done, to, children }) => (
  <li className="flex items-center justify-between gap-3 py-2.5 text-sm">
    <Link to={to} className="font-medium text-ink underline decoration-line underline-offset-4 hover:decoration-signal">{children}</Link>
    <Badge tone={done ? "good" : "plain"}>{done ? "Done" : "To do"}</Badge>
  </li>
);

export const OverviewPage: React.FC = () => {
  const summary = useApi<Summary>("/summary");
  const profile = useApi<Profile>("/profile");
  const audit = useApi<Audit[]>("/audit");
  const demo = useChange((method: "POST" | "DELETE") => api("/demo", method));

  if (summary.error) return <ErrorNote error={summary.error} retry={() => summary.refetch()} />;
  if (!summary.data) return <Loading />;
  const s = summary.data;
  const claims = profile.data?.cv?.claims ?? [];

  return (
    <>
      <PageHeader
        title="Overview"
        actions={
          <Button variant="secondary" disabled={demo.isPending} onClick={() => demo.mutate(s.has_demo ? "DELETE" : "POST")}>
            {s.has_demo ? "Remove demo jobs" : "Load demo jobs"}
          </Button>
        }
      >
        Flexible work you can do from India, checked against your CV.
        {s.has_demo && " These counts include demo jobs."}
      </PageHeader>
      <ErrorNote error={demo.error} />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatReadout label="Confirmed fit" value={s.eligible} accent="signal" hint="Country and hours confirmed" />
        <StatReadout label="Needs review" value={s.needs_review} hint="Something is not stated" />
        <StatReadout label="Excluded" value={s.excluded} hint="Wrong country or hours" />
        <StatReadout label="Drafts" value={s.drafts} hint="Never sent from here" />
      </div>

      <div className="mt-6 grid items-start gap-6 lg:grid-cols-2">
        <Panel title="Getting started">
          <ol className="divide-y divide-line">
            <Step done={!!profile.data?.cv} to="/profile">Add your CV</Step>
            <Step done={claims.some((c) => c.status === "confirmed")} to="/profile">Confirm the skills it found</Step>
            <Step done={s.open > 0} to="/discover">Add a job board or a single job</Step>
            <Step done={s.drafts > 0} to="/opportunities">Open a match and write a draft</Step>
          </ol>
        </Panel>
        <Panel title="Recent activity">
          <ErrorNote error={audit.error} retry={() => audit.refetch()} />
          {audit.data?.length === 0 && <p className="text-sm text-ink-soft">Nothing yet.</p>}
          <ul className="divide-y divide-line">
            {audit.data?.slice(0, 8).map((e) => (
              <li key={e.id} className="flex flex-wrap justify-between gap-x-3 py-2 text-sm">
                <span className="text-ink">{e.action.replace(/[._]/g, " ")}</span>
                <time className="text-haze" dateTime={e.occurred_at}>{formatDate(e.occurred_at)}</time>
              </li>
            ))}
          </ul>
        </Panel>
      </div>
    </>
  );
};
