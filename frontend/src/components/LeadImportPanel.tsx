import { useState } from "react";
import { Button } from "./Button";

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
    instructions: "Export from Apollo.io and upload CSV with contact details.",
  },
  linkedin: {
    name: "LinkedIn Sales Navigator",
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
    instructions: "Export saved leads from Sales Navigator as CSV.",
  },
  upwork: {
    name: "Upwork",
    fields: ["Client Name", "Job Title", "Budget", "Job URL"],
    instructions: "Use RSS feed or manual CSV export of client information.",
  },
  csv: {
    name: "Generic CSV",
    fields: ["name", "email", "phone", "source", "company_size"],
    instructions:
      "Upload any CSV with required fields: name, email, phone, source",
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

  const handleFileUpload = async (
    event: React.ChangeEvent<HTMLInputElement>
  ) => {
    const file = event.target.files?.[0];
    if (!file) return;

    setImporting(true);
    setImportResult(null);

    try {
      // Parse CSV
      const text = await file.text();
      const lines = text.split("\n");
      const headers = lines[0].split(",").map((h) => h.trim());

      const leads = [];
      for (let i = 1; i < lines.length; i++) {
        if (!lines[i].trim()) continue;

        const values = lines[i].split(",");
        const lead: any = { source: selectedSource };

        // Map CSV columns based on source
        headers.forEach((header, index) => {
          const value = values[index]?.trim();
          const headerLower = header.toLowerCase();

          if (headerLower.includes("name") || headerLower.includes("first")) {
            lead.name = lead.name ? `${lead.name} ${value}` : value;
          } else if (headerLower.includes("last")) {
            lead.name = `${lead.name || ""} ${value}`.trim();
          } else if (headerLower.includes("email")) {
            lead.email = value;
          } else if (headerLower.includes("phone")) {
            lead.phone = value;
          } else if (
            headerLower.includes("company") &&
            headerLower.includes("size")
          ) {
            lead.company_size = parseInt(value) || null;
          } else if (
            headerLower.includes("id") ||
            headerLower.includes("url")
          ) {
            lead.source_id = value;
          }

          // Store additional fields in metadata
          if (!lead.metadata) lead.metadata = {};
          lead.metadata[header] = value;
        });

        // Validate required fields
        if (lead.name && lead.email && lead.phone) {
          leads.push(lead);
        }
      }

      // Send to API
      const response = await fetch("/api/leads/import/bulk", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${localStorage.getItem("token")}`,
        },
        body: JSON.stringify({
          leads,
          skip_duplicates: true,
        }),
      });

      const result = await response.json();
      setImportResult(result);

      // Refresh history
      await fetchImportHistory();
    } catch (error) {
      setImportResult({
        total: 0,
        imported: 0,
        skipped: 0,
        errors: ["Failed to import: " + (error as Error).message],
      });
    } finally {
      setImporting(false);
    }
  };

  const fetchImportHistory = async () => {
    try {
      const response = await fetch("/api/leads/import/status", {
        headers: {
          Authorization: `Bearer ${localStorage.getItem("token")}`,
        },
      });
      const batches = await response.json();
      setImportHistory(batches);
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
  };

  return (
    <div className="bg-white rounded-lg shadow-lg p-6">
      <div className="flex items-center justify-between mb-6">
        <h2 className="text-2xl font-bold text-gray-900">Import Leads</h2>
        <Button
          variant="secondary"
          onClick={() => {
            setShowHistory(!showHistory);
            if (!showHistory) fetchImportHistory();
          }}
        >
          <span className="mr-2">📄</span>
          {showHistory ? "Hide" : "Show"} History
        </Button>
      </div>

      {/* Source Selection */}
      <div className="mb-6">
        <label className="block text-sm font-medium text-gray-700 mb-2">
          Select Import Source
        </label>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          {Object.entries(SOURCE_TEMPLATES).map(([key, source]) => (
            <button
              key={key}
              onClick={() => setSelectedSource(key)}
              className={`p-4 border-2 rounded-lg transition-all ${
                selectedSource === key
                  ? "border-blue-600 bg-blue-50"
                  : "border-gray-200 hover:border-gray-300"
              }`}
            >
              <div className="font-semibold text-gray-900">{source.name}</div>
              <div className="text-xs text-gray-600 mt-1">
                {source.fields.length} fields
              </div>
            </button>
          ))}
        </div>
      </div>

      {/* Instructions */}
      <div className="mb-6 p-4 bg-blue-50 border border-blue-200 rounded-lg">
        <div className="flex items-start">
          <span className="text-blue-600 text-xl mr-2">ℹ️</span>
          <div>
            <h3 className="font-semibold text-blue-900 mb-1">Instructions</h3>
            <p className="text-sm text-blue-800">
              {
                SOURCE_TEMPLATES[
                  selectedSource as keyof typeof SOURCE_TEMPLATES
                ].instructions
              }
            </p>
            <Button
              variant="secondary"
              className="mt-2 text-sm"
              onClick={() => downloadTemplate(selectedSource)}
            >
              <span className="mr-1">⬇️</span>
              Download CSV Template
            </Button>
          </div>
        </div>
      </div>

      {/* Upload Area */}
      <div className="mb-6">
        <label
          className={`flex flex-col items-center justify-center w-full h-32 border-2 border-dashed rounded-lg cursor-pointer transition-colors ${
            importing
              ? "border-gray-300 bg-gray-50 cursor-not-allowed"
              : "border-gray-300 hover:border-blue-500 hover:bg-blue-50"
          }`}
        >
          <div className="flex flex-col items-center justify-center pt-5 pb-6">
            <span className="text-4xl mb-2">{importing ? "⏳" : "📤"}</span>
            <p className="mb-2 text-sm text-gray-500">
              <span className="font-semibold">
                {importing ? "Importing..." : "Click to upload"}
              </span>{" "}
              or drag and drop
            </p>
            <p className="text-xs text-gray-500">CSV file only</p>
          </div>
          <input
            type="file"
            className="hidden"
            accept=".csv"
            onChange={handleFileUpload}
            disabled={importing}
          />
        </label>
      </div>

      {/* Import Result */}
      {importResult && (
        <div className="mb-6 p-4 border rounded-lg">
          <div className="flex items-center mb-3">
            <span className="text-2xl mr-2">
              {importResult.imported > 0 ? "✅" : "❌"}
            </span>
            <h3 className="font-semibold text-gray-900">Import Complete</h3>
          </div>

          <div className="grid grid-cols-3 gap-4 mb-3">
            <div>
              <div className="text-2xl font-bold text-gray-900">
                {importResult.total}
              </div>
              <div className="text-sm text-gray-600">Total</div>
            </div>
            <div>
              <div className="text-2xl font-bold text-green-600">
                {importResult.imported}
              </div>
              <div className="text-sm text-gray-600">Imported</div>
            </div>
            <div>
              <div className="text-2xl font-bold text-yellow-600">
                {importResult.skipped}
              </div>
              <div className="text-sm text-gray-600">Skipped</div>
            </div>
          </div>

          {importResult.errors.length > 0 && (
            <div className="mt-3 p-3 bg-red-50 border border-red-200 rounded">
              <h4 className="font-semibold text-red-900 text-sm mb-2">
                Errors:
              </h4>
              <ul className="text-sm text-red-800 list-disc list-inside">
                {importResult.errors.slice(0, 5).map((error, idx) => (
                  <li key={idx}>{error}</li>
                ))}
                {importResult.errors.length > 5 && (
                  <li>... and {importResult.errors.length - 5} more</li>
                )}
              </ul>
            </div>
          )}

          {importResult.import_batch_id && (
            <div className="mt-3 text-xs text-gray-600">
              Batch ID:{" "}
              <code className="bg-gray-100 px-2 py-1 rounded">
                {importResult.import_batch_id}
              </code>
            </div>
          )}
        </div>
      )}

      {/* Import History */}
      {showHistory && (
        <div className="border-t pt-6">
          <h3 className="font-semibold text-gray-900 mb-4">Import History</h3>
          {importHistory.length === 0 ? (
            <p className="text-gray-600 text-sm">No imports yet</p>
          ) : (
            <div className="space-y-2">
              {importHistory.map((batch) => (
                <div
                  key={batch.import_batch_id}
                  className="flex items-center justify-between p-3 bg-gray-50 rounded-lg"
                >
                  <div>
                    <div className="font-medium text-gray-900 capitalize">
                      {batch.source}
                    </div>
                    <div className="text-sm text-gray-600">
                      {batch.total_leads} leads •{" "}
                      {new Date(batch.imported_at).toLocaleDateString()}
                    </div>
                  </div>
                  <div className="text-xs text-gray-500 font-mono">
                    {batch.import_batch_id.substring(0, 8)}...
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
