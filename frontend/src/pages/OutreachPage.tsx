import React from "react";
import { Link } from "react-router-dom";
import { Badge, DemoBadge, Empty, ErrorNote, formatDate, Loading, PageHeader } from "../components/ui";
import { Draft, useApi } from "../lib/api";

export const OutreachPage: React.FC = () => {
  const { data, error, refetch } = useApi<Draft[]>("/drafts");
  return (
    <>
      <PageHeader title="Drafts">Messages to review and send yourself. This app has no way to send them.</PageHeader>
      <ErrorNote error={error} retry={() => refetch()} />
      {!data && !error && <Loading />}
      {data?.length === 0 && (
        <Empty title="No drafts yet">
          Open one of your <Link to="/opportunities" className="font-semibold text-signal underline">opportunities</Link> to write one.
        </Empty>
      )}
      <ul className="space-y-3">
        {data?.map((d) => (
          <li key={d.id}>
            <Link to={`/opportunities/${d.opportunity_id}#draft`} className="panel block transition hover:border-signal/40">
              <span className="block font-semibold text-ink">{d.subject}</span>
              <span className="block text-sm text-ink-soft">{d.company} · {d.title}</span>
              <span className="mt-2 flex flex-wrap items-center gap-1.5 text-xs text-haze">
                {d.blockers.length ? <Badge tone="warn">{d.blockers.length} to resolve</Badge> : <Badge tone="good">Ready to export</Badge>}
                {d.is_demo && <DemoBadge />}
                Version {d.revision_no}, {formatDate(d.created_at)}
              </span>
            </Link>
          </li>
        ))}
      </ul>
    </>
  );
};
