import React from "react";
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
    <div className="bg-white/90 backdrop-blur rounded-2xl shadow-card border border-brand/15 p-6">
      <h2 className="text-xl font-semibold text-ink mb-4">Import History</h2>
      {batches.length === 0 ? (
        <p className="text-ink/60 text-center py-8">No bulk imports yet</p>
      ) : (
        <div className="space-y-3">
          {batches.map((batch) => (
            <div
              key={batch.import_batch_id}
              className="border border-brand/20 rounded-lg p-4 hover:bg-brand-softer/30 transition-colors"
            >
              <div className="flex justify-between items-start mb-2">
                <div>
                  <h3 className="font-semibold text-ink">
                    {batch.source.replace("_", " ").toUpperCase()}
                  </h3>
                  <p className="text-sm text-ink/60">
                    Batch ID: {batch.import_batch_id}
                  </p>
                </div>
                <span className="px-3 py-1 bg-accent/20 text-accent rounded-lg text-sm font-medium">
                  {batch.total_leads} leads
                </span>
              </div>
              <div className="text-xs text-ink/70">
                Imported: {new Date(batch.latest_import).toLocaleString()}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
