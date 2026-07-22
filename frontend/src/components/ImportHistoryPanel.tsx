import React from "react";
import { Icon } from "./Icon";
import { useLeads } from "../hooks/useLeadsQuery";

interface ImportBatch {
  import_batch_id: string;
  source: string;
  total_leads: number;
  first_import: string;
  latest_import: string;
}

export const ImportHistoryPanel: React.FC = () => {
  const { data } = useLeads();
  const leads = data?.leads || [];

  // Group leads by import_batch_id
  const importBatches = leads.reduce(
    (acc: Record<string, ImportBatch>, lead: any) => {
      if (lead.import_batch_id) {
        const batchId = lead.import_batch_id;
        if (!acc[batchId]) {
          acc[batchId] = {
            import_batch_id: batchId,
            source: lead.source,
            total_leads: 0,
            first_import: lead.created_at,
            latest_import: lead.created_at,
          };
        }
        acc[batchId].total_leads += 1;
        if (new Date(lead.created_at) < new Date(acc[batchId].first_import)) {
          acc[batchId].first_import = lead.created_at;
        }
        if (new Date(lead.created_at) > new Date(acc[batchId].latest_import)) {
          acc[batchId].latest_import = lead.created_at;
        }
      }
      return acc;
    },
    {}
  );

  const batches = Object.values(importBatches).sort(
    (a, b) =>
      new Date(b.latest_import).getTime() - new Date(a.latest_import).getTime()
  );

  return (
    <section className="animate-rise-in rounded-xl border border-line bg-card p-6 shadow-soft">
      <h2 className="font-display text-lg font-semibold text-ink">
        Import history
      </h2>
      <p className="eyebrow mt-0.5">bulk loads, newest first</p>

      {batches.length === 0 ? (
        <div className="flex flex-col items-center gap-2 py-12 text-center">
          <Icon name="import" size={24} className="text-haze" />
          <p className="text-sm font-medium text-ink">No bulk imports yet</p>
          <p className="max-w-xs text-sm text-haze">
            Import a CSV from the Leads screen and each batch shows up here.
          </p>
        </div>
      ) : (
        <ul className="mt-5 space-y-3">
          {batches.map((batch) => (
            <li
              key={batch.import_batch_id}
              className="rounded-lg border border-line p-4 transition-colors hover:bg-brand-softer/30"
            >
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="min-w-0">
                  <h3 className="text-sm font-semibold capitalize text-ink">
                    {batch.source.replace(/_/g, " ")}
                  </h3>
                  <p className="mt-0.5 truncate font-mono text-[11px] text-haze">
                    {batch.import_batch_id}
                  </p>
                </div>
                <span className="shrink-0 rounded bg-signal/15 px-2 py-0.5 font-mono text-[11px] font-semibold uppercase tracking-widest tnum text-signal-deep">
                  {batch.total_leads} leads
                </span>
              </div>
              <p className="mt-3 font-mono text-[11px] uppercase tracking-wider tnum text-haze">
                {new Date(batch.latest_import).toLocaleString()}
              </p>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
};
