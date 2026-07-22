import React, { useState, useEffect } from "react";
import { Modal } from "./Modal";
import { Button } from "./Button";
import { Icon } from "./Icon";
import { Scraper, ScraperCreate } from "../types/Scraper";
import { useCreateScraper, useUpdateScraper } from "../hooks/useScraperQuery";
import { scraperService } from "../services/scraperService";

interface ScraperBuilderModalProps {
  scraper?: Scraper | null;
  onClose: () => void;
}

export const ScraperBuilderModal: React.FC<ScraperBuilderModalProps> = ({
  scraper,
  onClose,
}) => {
  const createScraper = useCreateScraper();
  const updateScraper = useUpdateScraper();

  const [formData, setFormData] = useState<ScraperCreate>({
    name: "",
    description: "",
    target_url: "",
    scraper_type: "css_selector",
    selectors: {},
    pagination_enabled: false,
    pagination_selector: "",
    max_pages: 1,
    auto_import: true,
    lead_source: "web_scraper",
  });

  const [selectorFields, setSelectorFields] = useState<
    Array<{ field: string; selector: string }>
  >([{ field: "name", selector: "" }]);

  const [testing, setTesting] = useState(false);
  const [testResult, setTestResult] = useState<any>(null);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (scraper) {
      setFormData({
        name: scraper.name,
        description: scraper.description,
        target_url: scraper.target_url,
        scraper_type: scraper.scraper_type,
        selectors: scraper.selectors,
        pagination_enabled: scraper.pagination_enabled,
        pagination_selector: scraper.pagination_selector,
        max_pages: scraper.max_pages,
        auto_import: scraper.auto_import,
        lead_source: scraper.lead_source,
      });

      // Convert selectors object to array for editing
      const fields = Object.entries(scraper.selectors).map(
        ([field, selector]) => ({
          field,
          selector: selector as string,
        })
      );
      setSelectorFields(
        fields.length > 0 ? fields : [{ field: "name", selector: "" }]
      );
    }
  }, [scraper]);

  const handleAddField = () => {
    setSelectorFields([...selectorFields, { field: "", selector: "" }]);
  };

  const handleRemoveField = (index: number) => {
    setSelectorFields(selectorFields.filter((_, i) => i !== index));
  };

  const handleFieldChange = (
    index: number,
    key: "field" | "selector",
    value: string
  ) => {
    const updated = [...selectorFields];
    updated[index][key] = value;
    setSelectorFields(updated);
  };

  const collectSelectors = () =>
    selectorFields.reduce((acc, { field, selector }) => {
      if (field && selector) {
        acc[field] = selector;
      }
      return acc;
    }, {} as Record<string, string>);

  const handleTestSelectors = async () => {
    setError(null);

    if (!formData.target_url) {
      setError("Add a target URL before testing.");
      return;
    }

    const selectors = collectSelectors();
    if (Object.keys(selectors).length === 0) {
      setError("Add at least one field and selector before testing.");
      return;
    }

    setTesting(true);
    setTestResult(null);

    try {
      const result = await scraperService.testSelectors({
        url: formData.target_url,
        selectors,
      });
      setTestResult(result);
    } catch (err: any) {
      setTestResult({
        success: false,
        message:
          err.response?.data?.detail ||
          "The test didn't run. Check the URL and try again.",
      });
    } finally {
      setTesting(false);
    }
  };

  const handleSubmit = async () => {
    setError(null);
    setSaving(true);

    const data: ScraperCreate = {
      ...formData,
      selectors: collectSelectors(),
    };

    try {
      if (scraper) {
        await updateScraper.mutateAsync({ id: scraper.id, data });
      } else {
        await createScraper.mutateAsync(data);
      }
      onClose();
    } catch (err: any) {
      setError(err.response?.data?.detail || "The scraper couldn't be saved.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <Modal
      isOpen={true}
      onClose={onClose}
      eyebrow="Scrapers"
      title={scraper ? "Edit scraper" : "New scraper"}
      size="lg"
      height="tall"
    >
      <div className="space-y-6">
        {error && (
          <div className="flex items-start gap-2 rounded-lg border border-signal/30 bg-signal/5 px-3 py-2.5 text-sm text-signal-deep">
            <Icon name="alert" size={15} className="mt-0.5 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <div className="grid gap-5 sm:grid-cols-2">
          <div>
            <label className="field-label" htmlFor="scraper-name">
              Name
            </label>
            <input
              id="scraper-name"
              type="text"
              value={formData.name}
              onChange={(e) =>
                setFormData({ ...formData, name: e.target.value })
              }
              placeholder="Apollo people scraper"
              className="field-input"
            />
          </div>

          <div>
            <label className="field-label" htmlFor="scraper-url">
              Target URL
            </label>
            <input
              id="scraper-url"
              type="url"
              value={formData.target_url}
              onChange={(e) =>
                setFormData({ ...formData, target_url: e.target.value })
              }
              placeholder="https://example.com/people"
              className="field-input font-mono text-xs"
            />
          </div>
        </div>

        <div>
          <label className="field-label" htmlFor="scraper-description">
            Description — optional
          </label>
          <textarea
            id="scraper-description"
            value={formData.description}
            onChange={(e) =>
              setFormData({ ...formData, description: e.target.value })
            }
            placeholder="What this scraper pulls, and from where."
            rows={2}
            className="field-input resize-none"
          />
        </div>

        {/* Selectors */}
        <div className="rounded-lg border border-line bg-brand-softer/30 p-4">
          <div className="flex items-center justify-between gap-3">
            <div>
              <h3 className="eyebrow">Field map</h3>
              <p className="mt-1 text-xs text-haze">
                Pair each lead field with the CSS selector that holds it.
              </p>
            </div>
            <button
              onClick={handleAddField}
              className="inline-flex shrink-0 items-center gap-1.5 font-mono text-[11px] uppercase tracking-wider text-signal transition hover:text-signal-deep"
            >
              <Icon name="plus" size={13} />
              Add field
            </button>
          </div>

          <div className="mt-4 space-y-2">
            {selectorFields.map((field, index) => (
              <div key={index} className="flex gap-2">
                <input
                  type="text"
                  value={field.field}
                  onChange={(e) =>
                    handleFieldChange(index, "field", e.target.value)
                  }
                  placeholder="name"
                  aria-label={`Field ${index + 1} name`}
                  className="field-input w-1/3 bg-card"
                />
                <input
                  type="text"
                  value={field.selector}
                  onChange={(e) =>
                    handleFieldChange(index, "selector", e.target.value)
                  }
                  placeholder=".person-name"
                  aria-label={`Field ${index + 1} selector`}
                  className="field-input flex-1 bg-card font-mono text-xs"
                />
                <button
                  onClick={() => handleRemoveField(index)}
                  aria-label={`Remove field ${index + 1}`}
                  className="flex h-[42px] w-10 shrink-0 items-center justify-center rounded-lg border border-line bg-card text-haze transition hover:border-signal/40 hover:text-signal-deep"
                >
                  <Icon name="trash" size={15} />
                </button>
              </div>
            ))}
          </div>

          <p className="mt-3 text-xs text-haze">
            Inspect the page in your browser's DevTools and copy the selector.
          </p>
        </div>

        {/* Test */}
        <div>
          <Button
            onClick={handleTestSelectors}
            disabled={testing}
            variant="secondary"
            className="w-full"
          >
            {testing ? (
              <>
                <span className="h-4 w-4 animate-spin rounded-full border-2 border-line border-t-signal" />
                Testing…
              </>
            ) : (
              <>
                <Icon name="play" size={15} />
                Test selectors
              </>
            )}
          </Button>

          {testResult && (
            <div
              className={`mt-3 animate-rise-in rounded-lg border p-4 ${
                testResult.success
                  ? "border-moss/30 bg-moss/10"
                  : "border-signal/30 bg-signal/5"
              }`}
            >
              <div className="flex items-start gap-2">
                <Icon
                  name={testResult.success ? "check" : "alert"}
                  size={15}
                  className={`mt-0.5 shrink-0 ${
                    testResult.success ? "text-moss" : "text-signal-deep"
                  }`}
                />
                <span
                  className={`text-sm font-medium ${
                    testResult.success ? "text-moss" : "text-signal-deep"
                  }`}
                >
                  {testResult.message}
                </span>
              </div>

              {testResult.success && testResult.preview && (
                <div className="mt-3">
                  <p className="eyebrow">First 3 rows</p>
                  <div className="mt-2 space-y-2">
                    {testResult.preview
                      .slice(0, 3)
                      .map((item: any, i: number) => (
                        <pre
                          key={i}
                          className="overflow-x-auto rounded border border-line bg-card p-2.5 font-mono text-[11px] text-ink-soft"
                        >
                          {JSON.stringify(item, null, 2)}
                        </pre>
                      ))}
                  </div>
                </div>
              )}
            </div>
          )}
        </div>

        {/* Pagination */}
        <div className="border-t border-line pt-5">
          <label className="flex cursor-pointer items-center gap-2.5">
            <input
              type="checkbox"
              checked={formData.pagination_enabled}
              onChange={(e) =>
                setFormData({
                  ...formData,
                  pagination_enabled: e.target.checked,
                })
              }
              className="h-4 w-4 rounded border-line accent-signal"
            />
            <span className="text-sm font-medium text-ink">
              Follow pagination
            </span>
          </label>

          {formData.pagination_enabled && (
            <div className="ml-7 mt-4 grid gap-4 sm:grid-cols-2">
              <div>
                <label className="field-label" htmlFor="pagination-selector">
                  Next-page selector
                </label>
                <input
                  id="pagination-selector"
                  type="text"
                  value={formData.pagination_selector}
                  onChange={(e) =>
                    setFormData({
                      ...formData,
                      pagination_selector: e.target.value,
                    })
                  }
                  placeholder=".next-page"
                  className="field-input font-mono text-xs"
                />
              </div>

              <div>
                <label className="field-label" htmlFor="max-pages">
                  Max pages
                </label>
                <input
                  id="max-pages"
                  type="number"
                  value={formData.max_pages}
                  onChange={(e) =>
                    setFormData({
                      ...formData,
                      max_pages: parseInt(e.target.value) || 1,
                    })
                  }
                  min={1}
                  max={100}
                  className="field-input tnum"
                />
              </div>
            </div>
          )}
        </div>

        {/* Import */}
        <div className="border-t border-line pt-5">
          <label className="flex cursor-pointer items-center gap-2.5">
            <input
              type="checkbox"
              checked={formData.auto_import}
              onChange={(e) =>
                setFormData({ ...formData, auto_import: e.target.checked })
              }
              className="h-4 w-4 rounded border-line accent-signal"
            />
            <span className="text-sm font-medium text-ink">
              Import results as leads automatically
            </span>
          </label>

          {formData.auto_import && (
            <div className="ml-7 mt-4 max-w-xs">
              <label className="field-label" htmlFor="lead-source">
                Tag them with source
              </label>
              <input
                id="lead-source"
                type="text"
                value={formData.lead_source}
                onChange={(e) =>
                  setFormData({ ...formData, lead_source: e.target.value })
                }
                placeholder="web_scraper"
                className="field-input font-mono text-xs"
              />
            </div>
          )}
        </div>

        {/* Actions */}
        <div className="flex justify-end gap-3 border-t border-line pt-5">
          <Button variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button onClick={handleSubmit} disabled={saving || !formData.name}>
            {saving
              ? "Saving…"
              : scraper
              ? "Save changes"
              : "Create scraper"}
          </Button>
        </div>
      </div>
    </Modal>
  );
};
