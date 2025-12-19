import React, { useState, useEffect } from "react";
import { Modal } from "./Modal";
import { Button } from "./Button";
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

  const handleTestSelectors = async () => {
    if (!formData.target_url) {
      alert("Please enter a target URL first");
      return;
    }

    const selectors = selectorFields.reduce((acc, { field, selector }) => {
      if (field && selector) {
        acc[field] = selector;
      }
      return acc;
    }, {} as Record<string, string>);

    if (Object.keys(selectors).length === 0) {
      alert("Please add at least one selector");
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
    } catch (error: any) {
      setTestResult({
        success: false,
        message: error.response?.data?.detail || "Test failed",
      });
    } finally {
      setTesting(false);
    }
  };

  const handleSubmit = async () => {
    // Convert selector fields to object
    const selectors = selectorFields.reduce((acc, { field, selector }) => {
      if (field && selector) {
        acc[field] = selector;
      }
      return acc;
    }, {} as Record<string, string>);

    const data: ScraperCreate = {
      ...formData,
      selectors,
    };

    try {
      if (scraper) {
        await updateScraper.mutateAsync({ id: scraper.id, data });
      } else {
        await createScraper.mutateAsync(data);
      }
      onClose();
    } catch (error: any) {
      alert(error.response?.data?.detail || "Failed to save scraper");
    }
  };

  return (
    <Modal
      isOpen={true}
      onClose={onClose}
      title={scraper ? "Edit Scraper" : "New Scraper"}
    >
      <div className="space-y-6 max-h-[70vh] overflow-y-auto px-1">
        {/* Basic Info */}
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            Scraper Name
          </label>
          <input
            type="text"
            value={formData.name}
            onChange={(e) => setFormData({ ...formData, name: e.target.value })}
            placeholder="e.g., Apollo People Scraper"
            className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500"
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            Description (Optional)
          </label>
          <textarea
            value={formData.description}
            onChange={(e) =>
              setFormData({ ...formData, description: e.target.value })
            }
            placeholder="What does this scraper do?"
            rows={2}
            className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500"
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">
            Target URL
          </label>
          <input
            type="url"
            value={formData.target_url}
            onChange={(e) =>
              setFormData({ ...formData, target_url: e.target.value })
            }
            placeholder="https://example.com/people"
            className="w-full px-3 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500"
          />
        </div>

        {/* CSS Selectors */}
        <div>
          <div className="flex items-center justify-between mb-2">
            <label className="block text-sm font-medium text-gray-700">
              CSS Selectors
            </label>
            <button
              onClick={handleAddField}
              className="text-sm text-blue-600 hover:text-blue-700"
            >
              + Add Field
            </button>
          </div>

          <div className="space-y-2 bg-gray-50 p-3 rounded-md">
            {selectorFields.map((field, index) => (
              <div key={index} className="flex gap-2">
                <input
                  type="text"
                  value={field.field}
                  onChange={(e) =>
                    handleFieldChange(index, "field", e.target.value)
                  }
                  placeholder="Field (e.g., name, email)"
                  className="w-1/3 px-3 py-2 border border-gray-300 rounded-md text-sm"
                />
                <input
                  type="text"
                  value={field.selector}
                  onChange={(e) =>
                    handleFieldChange(index, "selector", e.target.value)
                  }
                  placeholder="CSS Selector (e.g., .person-name)"
                  className="flex-1 px-3 py-2 border border-gray-300 rounded-md text-sm font-mono"
                />
                <button
                  onClick={() => handleRemoveField(index)}
                  className="px-3 py-2 text-red-600 hover:bg-red-50 rounded-md"
                >
                  🗑️
                </button>
              </div>
            ))}
          </div>

          <div className="mt-2 text-xs text-gray-600">
            💡 Tip: Use browser DevTools to inspect elements and copy CSS
            selectors
          </div>
        </div>

        {/* Test Button */}
        <div>
          <Button
            onClick={handleTestSelectors}
            disabled={testing}
            variant="secondary"
            className="w-full"
          >
            {testing ? "Testing..." : "🧪 Test Selectors"}
          </Button>

          {testResult && (
            <div
              className={`mt-3 p-4 rounded-md ${
                testResult.success
                  ? "bg-green-50 border border-green-200"
                  : "bg-red-50 border border-red-200"
              }`}
            >
              <div
                className={`font-medium mb-2 ${
                  testResult.success ? "text-green-900" : "text-red-900"
                }`}
              >
                {testResult.message}
              </div>
              {testResult.success && testResult.preview && (
                <div className="text-sm space-y-2">
                  <div className="font-medium text-gray-700">
                    Preview (first 3 results):
                  </div>
                  {testResult.preview
                    .slice(0, 3)
                    .map((item: any, i: number) => (
                      <div
                        key={i}
                        className="bg-white p-2 rounded border text-xs"
                      >
                        {JSON.stringify(item, null, 2)}
                      </div>
                    ))}
                </div>
              )}
            </div>
          )}
        </div>

        {/* Pagination */}
        <div className="border-t pt-4">
          <label className="flex items-center gap-2 mb-3">
            <input
              type="checkbox"
              checked={formData.pagination_enabled}
              onChange={(e) =>
                setFormData({
                  ...formData,
                  pagination_enabled: e.target.checked,
                })
              }
              className="rounded"
            />
            <span className="text-sm font-medium text-gray-700">
              Enable Pagination
            </span>
          </label>

          {formData.pagination_enabled && (
            <div className="space-y-3 ml-6">
              <div>
                <label className="block text-sm text-gray-700 mb-1">
                  Next Page Selector
                </label>
                <input
                  type="text"
                  value={formData.pagination_selector}
                  onChange={(e) =>
                    setFormData({
                      ...formData,
                      pagination_selector: e.target.value,
                    })
                  }
                  placeholder=".next-page"
                  className="w-full px-3 py-2 border border-gray-300 rounded-md text-sm"
                />
              </div>

              <div>
                <label className="block text-sm text-gray-700 mb-1">
                  Max Pages
                </label>
                <input
                  type="number"
                  value={formData.max_pages}
                  onChange={(e) =>
                    setFormData({
                      ...formData,
                      max_pages: parseInt(e.target.value),
                    })
                  }
                  min={1}
                  max={100}
                  className="w-32 px-3 py-2 border border-gray-300 rounded-md text-sm"
                />
              </div>
            </div>
          )}
        </div>

        {/* Import Settings */}
        <div className="border-t pt-4">
          <label className="flex items-center gap-2 mb-3">
            <input
              type="checkbox"
              checked={formData.auto_import}
              onChange={(e) =>
                setFormData({ ...formData, auto_import: e.target.checked })
              }
              className="rounded"
            />
            <span className="text-sm font-medium text-gray-700">
              Auto-import results as leads
            </span>
          </label>

          {formData.auto_import && (
            <div className="ml-6">
              <label className="block text-sm text-gray-700 mb-1">
                Lead Source Tag
              </label>
              <input
                type="text"
                value={formData.lead_source}
                onChange={(e) =>
                  setFormData({ ...formData, lead_source: e.target.value })
                }
                placeholder="web_scraper"
                className="w-64 px-3 py-2 border border-gray-300 rounded-md text-sm"
              />
            </div>
          )}
        </div>
      </div>

      {/* Actions */}
      <div className="flex justify-end gap-3 mt-6 pt-4 border-t">
        <Button variant="secondary" onClick={onClose}>
          Cancel
        </Button>
        <Button onClick={handleSubmit}>
          {scraper ? "Update Scraper" : "Create Scraper"}
        </Button>
      </div>
    </Modal>
  );
};
