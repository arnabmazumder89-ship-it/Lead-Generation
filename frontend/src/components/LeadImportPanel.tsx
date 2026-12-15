import { useState } from "react";
import { Button } from "./Button";
import { Icon } from "./Icon";
import api from "../services/api";
import { parseCsvRows, matchLeadField } from "../lib/csv";
import { useRefreshLeads } from "../hooks/useLeadsQuery";

interface LeadImportResult {
  total: number;
  imported: number;
  skipped: number;
  errors: string[];
  import_batch_id?: string;
}

interface ImportBatch {
  import_batch_id: string;
  source: string;
  total_leads: number;
  imported_at: string;
  tenant_id: number;
}

const SOURCE_TEMPLATES = {
  apollo: {
    name: "Apollo.io",
    fields: [
      "Name",
      "Email",
      "Phone",
      "Title",
      "Company",
      "Company Size",
      "Apollo ID",
    ],
    instructions: "Export your Apollo.io contacts as CSV, then upload it here.",
  },
  linkedin: {
    name: "Sales Navigator",
    fields: [
      "First Name",
      "Last Name",
      "Email",
      "Phone",
      "Title",
      "Company",
      "Company Size",
      "LinkedIn URL",
    ],
    instructions: "Export your saved leads from Sales Navigator as CSV.",
  },
  upwork: {
    name: "Upwork",
    fields: ["Client Name", "Job Title", "Budget", "Job URL"],
    instructions: "Use the RSS feed or a manual CSV export of client details.",
  },
  csv: {
    name: "Generic CSV",
    fields: ["name", "email", "phone", "source", "company_size"],
    instructions:
      "Any CSV works as long as it has name, email, phone, and source columns.",
  },
};

export function LeadImportPanel() {
  const [selectedSource, setSelectedSource] = useState<string>("csv");
  const [importing, setImporting] = useState(false);
  const [importResult, setImportResult] = useState<LeadImportResult | null>(
    null
  );
  const [importHistory, setImportHistory] = useState<ImportBatch[]>([]);
  const [showHistory, setShowHistory] = useState(false);
  const [skippedNotice, setSkippedNotice] = useState<string | null>(null);
  const refreshLeads = useRefreshLeads();

  const handleFileUpload = async (
    event: React.ChangeEvent<HTMLInputElement>
  ) => {
    const file = event.target.files?.[0];
    if (!file) return;

    setImporting(true);
    setImportResult(null);
    setSkippedNotice(null);

    try {
      // A real CSV parse: quoted fields, embedded commas/newlines, CRLF.
      const text = await file.text();
      const rows = parseCsvRows(text);

      const leads = [];
      let skippedRows = 0;

      for (const row of rows) {
        const lead: any = { source: selectedSource, extra_data: {} };
        let first = "";
        let last = "";

        for (const [header, value] of Object.entries(row)) {
          // Keep every column, so nothing is lost on import.
          lead.extra_data[header] = value;
          if (!value) continue;

          switch (matchLeadField(header)) {
            case "name":
              lead.name = value;
              break;
            case "first":
              first = value;
              break;
            case "last":
              last = value;
              break;
            case "email":
              lead.email = value;
              break;
            case "phone":
              lead.phone = value;
              break;
            case "company":
              lead.extra_data.company_name = value;
              break;
            case "company_size": {
              const size = parseInt(value, 10);
              if (!Number.isNaN(size)) lead.company_size = size;
              break;
            }
            case "source_id":
              lead.source_id = value;
              break;
          }
        }

        // Only compose from first/last when there was no single name column.
        if (!lead.name) lead.name = [first, last].filter(Boolean).join(" ");

        if (lead.name && lead.email) {
          // Phone is required by the API but often absent in real exports.
          lead.phone = lead.phone || "N/A";
          leads.push(lead);
        } else {
          skippedRows += 1;
        }
      }

      if (leads.length === 0) {
        setImportResult({
          total: rows.length,
          imported: 0,
          skipped: rows.length,
          errors: [
            rows.length === 0
              ? "That file has no data rows."
              : "No row had both a name and an email. Check the column headers.",
          ],
        });
        return;
      }
      if (skippedRows > 0) {
        setSkippedNotice(
          `${skippedRows} row${skippedRows === 1 ? "" : "s"} had no name or email and were not imported.`
        );
      }

      const { data } = await api.post("/leads/import/bulk", {
        leads,
        skip_duplicates: true,
      });
      setImportResult(data);

      // The import went straight to the API, so the leads list still holds a
      // stale cached copy — without this the table shows nothing until the
      // 5-minute staleTime expires or the page is hard-reloaded.
      if (data?.imported > 0) refreshLeads();

      // Refresh history
      await fetchImportHistory();
    } catch (error: any) {
      setImportResult({
        total: 0,
        imported: 0,
        skipped: 0,
        errors: [
          error?.response?.data?.detail ||
            (error as Error).message ||
            "The file couldn't be imported.",
        ],
      });
    } finally {
      setImporting(false);
      // Let the same file be picked again after a failed run.
      event.target.value = "";
    }
  };

  const fetchImportHistory = async () => {
    try {
      const { data } = await api.get("/leads/import/status");
      setImportHistory(data);
    } catch (error) {
      // Silently fail - history is optional UI feature
    }
  };

  const downloadTemplate = (source: string) => {
    const template = SOURCE_TEMPLATES[source as keyof typeof SOURCE_TEMPLATES];
    const csv = template.fields.join(",") + "\n";
    const blob = new Blob([csv], { type: "text/csv" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${source}_template.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const active =
    SOURCE_TEMPLATES[selectedSource as keyof typeof SOURCE_TEMPLATES];

  return (
    <section className="rounded-xl border border-line bg-card p-6 shadow-soft">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="eyebrow">Import</p>
          <h2 className="mt-1 font-display text-lg font-semibold text-ink">
            Bring in a list
          </h2>
        </div>
        <Button
          variant="secondary"
          onClick={() => {
            setShowHistory(!showHistory);
            if (!showHistory) fetchImportHistory();
          }}
        >
          <Icon name="note" size={15} />
          {showHistory ? "Hide history" : "Show history"}
        </Button>
      </div>

      {/* Source */}
      <div className="mt-6">
        <p className="field-label">Where the list came from</p>
        <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
          {Object.entries(SOURCE_TEMPLATES).map(([key, source]) => {
            const isActive = selectedSource === key;
            return (
              <button
                key={key}
                onClick={() => setSelectedSource(key)}
                aria-pressed={isActive}
                className={`rounded-lg border p-4 text-left transition-all ${
                  isActive
                    ? "border-signal bg-signal/5 shadow-soft"
                    : "border-line bg-card hover:border-moss/40 hover:bg-brand-softer/40"
                }`}
              >
                <div className="text-sm font-semibold text-ink">
                  {source.name}
                </div>
                <div className="mt-1 font-mono text-[11px] uppercase tracking-wider tnum text-haze">
                  {source.fields.length} fields
                </div>
              </button>
            );
          })}
        </div>
      </div>

      {/* Instructions */}
      <div className="mt-5 rounded-lg border border-line bg-brand-softer/30 p-4">
        <div className="flex items-start gap-3">
          <Icon name="note" size={16} className="mt-0.5 shrink-0 text-moss" />
          <div>
            <p className="text-sm text-ink-soft">{active.instructions}</p>
            <button
              onClick={() => downloadTemplate(selectedSource)}
              className="mt-2 inline-flex items-center gap-1.5 font-mono text-[11px] uppercase tracking-wider text-signal-deep transition hover:underline"
            >
              <Icon name="download" size={13} />
              Download template
            </button>
          </div>
        </div>
      </div>

      {/* Upload */}
      <label
        className={`mt-5 flex h-36 w-full cursor-pointer flex-col items-center justify-center rounded-lg border-2 border-dashed transition-colors ${
          importing
            ? "cursor-not-allowed border-line bg-brand-softer/40"
            : "border-line hover:border-signal hover:bg-signal/5"
        }`}
      >
        {importing ? (
          <>
            <span className="h-6 w-6 animate-spin rounded-full border-2 border-line border-t-signal" />
            <p className="mt-3 font-mono text-xs uppercase tracking-widest text-haze">
              Importing…
            </p>
          </>
        ) : (
          <>
            <Icon name="import" size={24} className="text-haze" />
            <p className="mt-3 text-sm font-semibold text-ink">
              Choose a CSV file
            </p>
            <p className="mt-1 font-mono text-[11px] uppercase tracking-wider text-haze">
              or drop it here
            </p>
          </>
        )}
        <input
          type="file"
          className="hidden"
          accept=".csv"
          onChange={handleFileUpload}
          disabled={importing}
        />
      </label>

      {/* Result */}
      {skippedNotice && (
        <div className="mt-5 flex items-start gap-2 rounded-lg border border-line bg-brand-softer/40 px-4 py-3 text-sm text-ink-soft">
          <Icon name="alert" size={15} className="mt-0.5 shrink-0 text-haze" />
          <span>{skippedNotice}</span>
        </div>
      )}

      {importResult && (
        <div className="mt-5 animate-rise-in rounded-lg border border-line p-4">
          <div className="flex items-center gap-2">
            <Icon
              name={importResult.imported > 0 ? "check" : "alert"}
              size={16}
              className={
                importResult.imported > 0 ? "text-moss" : "text-signal-deep"
              }
            />
            <h3 className="text-sm font-semibold text-ink">
              {importResult.imported > 0
                ? "Import finished"
                : "Nothing was imported"}
            </h3>
          </div>

          <div className="mt-4 grid grid-cols-3 gap-4">
            {[
              { label: "Total", value: importResult.total, color: "text-ink" },
              {
                label: "Imported",
                value: importResult.imported,
                color: "text-moss",
              },
              {
                label: "Skipped",
                value: importResult.skipped,
                color: "text-haze",
              },
            ].map((stat) => (
              <div key={stat.label}>
                <div
                  className={`font-display text-2xl font-semibold tnum ${stat.color}`}
                >
                  {stat.value}
                </div>
                <div className="eyebrow mt-0.5">
                  {stat.label}
                </div>
              </div>
            ))}
          </div>

          {importResult.errors.length > 0 && (
            <div className="mt-4 rounded-lg border border-signal/30 bg-signal/5 p-3">
              <h4 className="font-mono text-[11px] font-semibold uppercase tracking-widest text-signal-deep">
                Rows that failed
              </h4>
              <ul className="mt-2 list-inside list-disc space-y-1 text-sm text-ink-soft">
                {importResult.errors.slice(0, 5).map((error, idx) => (
                  <li key={idx}>{error}</li>
                ))}
                {importResult.errors.length > 5 && (
                  <li className="text-haze">
                    and {importResult.errors.length - 5} more
                  </li>
                )}
              </ul>
            </div>
          )}

          {importResult.import_batch_id && (
            <p className="mt-3 font-mono text-[11px] text-haze">
              Batch {importResult.import_batch_id}
            </p>
          )}
        </div>
      )}

      {/* History */}
      {showHistory && (
        <div className="mt-6 border-t border-line pt-5">
          <h3 className="font-display text-base font-semibold text-ink">
            Past imports
          </h3>
          {importHistory.length === 0 ? (
            <p className="mt-3 text-sm text-haze">No imports yet.</p>
          ) : (
            <ul className="mt-3 space-y-2">
              {importHistory.map((batch) => (
                <li
                  key={batch.import_batch_id}
                  className="flex items-center justify-between gap-3 rounded-lg border border-line px-4 py-3"
                >
                  <div className="min-w-0">
                    <div className="text-sm font-semibold capitalize text-ink">
                      {batch.source.replace(/_/g, " ")}
                    </div>
                    <div className="mt-0.5 font-mono text-[11px] uppercase tracking-wider tnum text-haze">
                      {batch.total_leads} leads ·{" "}
                      {new Date(batch.imported_at).toLocaleDateString()}
                    </div>
                  </div>
                  <span className="shrink-0 font-mono text-[11px] text-haze">
                    {batch.import_batch_id.substring(0, 8)}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </section>
  );
}
