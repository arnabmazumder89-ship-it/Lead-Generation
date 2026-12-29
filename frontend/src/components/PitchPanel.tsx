import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { api, Prospect, useChange } from "../lib/api";
import { Button } from "./Button";
import { Badge, ErrorNote, Panel } from "./ui";

const FIRST = 10;

/** Remote companies that need the owner's skills but didn't advertise contract work. */
export const PitchPanel: React.FC<{ items: Prospect[]; total: number; problem: string | null }> = ({ items, total, problem }) => {
  const navigate = useNavigate();
  const [all, setAll] = useState(false);
  const find = useChange(() => api<{ found: number; added: number }>("/pitches/find", "POST"));
  const write = useChange((id: string) => api<{ id: string }>(`/prospects/${id}/pitch`, "POST"));
  const dismiss = useChange((id: string) => api(`/prospects/${id}`, "PATCH", { status: "dismissed" }));

  return (
    <div className="mb-6">
      <Panel
        title="Worth a pitch"
        aside={<Button variant="secondary" disabled={!!problem || find.isPending} onClick={() => find.mutate()}>{find.isPending ? "Reading posts…" : "Find companies"}</Button>}
      >
        <p className="mb-3 text-sm text-ink-soft">
          Remote companies on Hacker News that need your confirmed skills. They didn't ask for a part-time contractor, so you'd be offering. Start with your best few.
        </p>
        <ErrorNote error={find.error ?? write.error ?? dismiss.error} />
        <p role="status" className="text-sm text-ink-soft">
          {find.isPending && "Reading three months of posts. This takes about half a minute."}
          {find.data && !find.isPending && `${find.data.found} companies fit, ${find.data.added} new.`}
        </p>
        <ol className="divide-y divide-line">
          {(all ? items : items.slice(0, FIRST)).map((p) => (
            <li key={p.id} className="flex flex-wrap items-start justify-between gap-3 py-3">
              <div className="min-w-0 flex-1 basis-72">
                <a href={p.url} target="_blank" rel="noreferrer" className="break-words font-semibold text-ink underline decoration-line underline-offset-4 hover:decoration-signal">{p.title}</a>
                <p className="mt-0.5 text-sm text-ink-soft">Needs {p.pitch?.skills.join(", ")}</p>
                <p className="mt-1 flex flex-wrap items-center gap-2 text-xs text-haze">
                  {p.geography?.startsWith("confirmed") ? <Badge tone="good">Looks open to India</Badge> : <Badge tone="warn">Country not clear</Badge>}
                  {p.pitch?.early && <Badge>May be early-stage</Badge>}
                  {p.posted_at && <time dateTime={p.posted_at}>Posted {new Date(p.posted_at).toLocaleDateString(undefined, { dateStyle: "medium" })}</time>}
                </p>
              </div>
              <div className="flex gap-1">
                <Button variant="secondary" disabled={!!problem || write.isPending} onClick={() => write.mutate(p.id, { onSuccess: ({ id }) => navigate(`/opportunities/${id}`) })}>
                  {write.isPending && write.variables === p.id ? "Writing…" : "Write a pitch"}
                </Button>
                <Button variant="ghost" disabled={dismiss.isPending} onClick={() => dismiss.mutate(p.id)}>Dismiss</Button>
              </div>
            </li>
          ))}
        </ol>
        {items.length > FIRST && (
          <Button variant="ghost" onClick={() => setAll(!all)}>{all ? "Show fewer" : `Show ${items.length} of ${total}`}</Button>
        )}
      </Panel>
    </div>
  );
};
