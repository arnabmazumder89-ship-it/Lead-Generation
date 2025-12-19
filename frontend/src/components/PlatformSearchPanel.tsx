import React, { useState, useEffect } from "react";
import { Button } from "./Button";
import { platformService, Platform } from "../services/platformService";

interface PlatformSearchPanelProps {
  onClose: () => void;
}

export const PlatformSearchPanel: React.FC<PlatformSearchPanelProps> = ({
  onClose,
}) => {
  const [platforms, setPlatforms] = useState<Record<string, Platform>>({});
  const [categories, setCategories] = useState<Record<string, string[]>>({});
  const [selectedPlatforms, setSelectedPlatforms] = useState<string[]>([]);
  const [searchQuery, setSearchQuery] = useState("automation engineer crm");
  const [targetCriteria, setTargetCriteria] = useState("");
  const [maxResults, setMaxResults] = useState(50);
  const [isSearching, setIsSearching] = useState(false);
  const [results, setResults] = useState<any>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    loadPlatforms();
  }, []);

  const loadPlatforms = async () => {
    try {
      const data = await platformService.listPlatforms();
      setPlatforms(data.platforms);
      setCategories(data.categories);

      // Auto-select configured platforms
      const configured = Object.keys(data.platforms).filter(
        (key) => data.platforms[key].configured
      );
      setSelectedPlatforms(configured.slice(0, 3)); // Start with first 3
    } catch (err) {
      setError("Failed to load platforms");
    }
  };

  const togglePlatform = (platformKey: string) => {
    if (!platforms[platformKey]?.configured) {
      setError(
        `${platforms[platformKey]?.name} is not configured. Please set up API keys.`
      );
      return;
    }

    if (selectedPlatforms.includes(platformKey)) {
      setSelectedPlatforms(selectedPlatforms.filter((p) => p !== platformKey));
    } else {
      setSelectedPlatforms([...selectedPlatforms, platformKey]);
    }
  };

  const handleSearch = async () => {
    if (selectedPlatforms.length === 0) {
      setError("Please select at least one platform");
      return;
    }

    setIsSearching(true);
    setError("");
    setResults(null);

    try {
      const response = await platformService.searchPlatforms({
        platforms: selectedPlatforms,
        query: searchQuery,
        max_results_per_platform: maxResults,
        auto_import: true,
        target_criteria: targetCriteria || undefined,
      });

      setResults(response);
    } catch (err: any) {
      setError(err.response?.data?.detail || "Failed to search platforms");
    } finally {
      setIsSearching(false);
    }
  };

  return (
    <div className="h-full flex flex-col overflow-hidden">
      {/* Header - Fixed */}
      <div className="flex-shrink-0 pb-4 border-b">
        <div className="flex items-start justify-between">
          <div>
            <h3 className="text-xl font-semibold text-gray-900">
              🚀 Multi-Platform Lead Search
            </h3>
            <p className="text-xs text-gray-600 mt-1">
              Search multiple platforms simultaneously
            </p>
          </div>
          <button
            onClick={onClose}
            className="text-gray-400 hover:text-gray-600 -mt-1"
          >
            <svg
              className="w-5 h-5"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M6 18L18 6M6 6l12 12"
              />
            </svg>
          </button>
        </div>
      </div>

      {/* Scrollable Content */}
      <div className="flex-1 overflow-y-auto px-1 space-y-4 mt-4">
        {/* Platform Selection by Category */}
        {Object.entries(categories).map(([category, platformKeys]) => (
          <div key={category} className="border rounded-lg p-3">
            <h4 className="font-semibold text-gray-900 mb-2 text-sm">
              {category}
            </h4>
            <div className="grid grid-cols-2 gap-2">
              {platformKeys.map((key) => {
                const platform = platforms[key];
                if (!platform) return null;

                const isSelected = selectedPlatforms.includes(key);
                const isConfigured = platform.configured;

                return (
                  <button
                    key={key}
                    onClick={() => togglePlatform(key)}
                    disabled={!isConfigured}
                    className={`
                      p-2 rounded-md border text-left transition-all text-sm
                      ${
                        isSelected
                          ? "border-blue-500 bg-blue-50"
                          : "border-gray-200 hover:border-gray-300"
                      }
                      ${
                        !isConfigured
                          ? "opacity-50 cursor-not-allowed"
                          : "cursor-pointer"
                      }
                    `}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <div className="flex-1 min-w-0">
                        <div className="font-medium text-gray-900 truncate text-xs">
                          {platform.name}
                        </div>
                        <div className="text-xs text-gray-500">
                          {platform.tier}
                        </div>
                      </div>
                      {isSelected && (
                        <svg
                          className="w-4 h-4 text-blue-500 flex-shrink-0"
                          fill="currentColor"
                          viewBox="0 0 20 20"
                        >
                          <path
                            fillRule="evenodd"
                            d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z"
                            clipRule="evenodd"
                          />
                        </svg>
                      )}
                    </div>
                    {!isConfigured && (
                      <div className="text-xs text-red-500 mt-1">
                        ⚙️ Not configured
                      </div>
                    )}
                  </button>
                );
              })}
            </div>
          </div>
        ))}

        {/* Search Configuration */}
        <div className="border rounded-lg p-3 bg-gray-50">
          <h4 className="font-semibold text-gray-900 mb-2 text-sm">
            Search Parameters
          </h4>

          <div className="space-y-3">
            <div>
              <label className="block text-xs font-medium text-gray-700 mb-1">
                Search Query
              </label>
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="e.g., automation engineer, CRM"
                className="w-full px-3 py-2 text-sm border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-gray-700 mb-1">
                Target Criteria (Optional)
                <span className="text-gray-500 font-normal ml-1">
                  - Refine your search
                </span>
              </label>
              <textarea
                value={targetCriteria}
                onChange={(e) => setTargetCriteria(e.target.value)}
                placeholder="e.g., Companies with 50-500 employees in SaaS industry, located in North America"
                rows={3}
                className="w-full px-3 py-2 text-sm border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent resize-none"
              />
              <p className="text-xs text-gray-500 mt-1">
                💡 Specify industry, company size, location, job level, or other
                criteria
              </p>
            </div>

            <div>
              <label className="block text-xs font-medium text-gray-700 mb-1">
                Max Results Per Platform
              </label>
              <select
                value={maxResults}
                onChange={(e) => setMaxResults(Number(e.target.value))}
                className="w-full px-3 py-2 text-sm border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              >
                <option value={25}>25</option>
                <option value={50}>50</option>
                <option value={100}>100</option>
                <option value={200}>200</option>
              </select>
            </div>
          </div>
        </div>

        {/* Selected Platforms Summary */}
        {selectedPlatforms.length > 0 && (
          <div className="bg-blue-50 border border-blue-200 rounded-lg p-3">
            <div className="flex items-center gap-2 mb-2">
              <svg
                className="w-4 h-4 text-blue-500 flex-shrink-0"
                fill="currentColor"
                viewBox="0 0 20 20"
              >
                <path
                  fillRule="evenodd"
                  d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z"
                  clipRule="evenodd"
                />
              </svg>
              <span className="font-medium text-blue-900 text-sm">
                {selectedPlatforms.length} platform
                {selectedPlatforms.length !== 1 ? "s" : ""} selected
              </span>
            </div>
            <div className="flex flex-wrap gap-1.5">
              {selectedPlatforms.map((key) => (
                <span
                  key={key}
                  className="px-2 py-0.5 bg-blue-100 text-blue-800 rounded-full text-xs"
                >
                  {platforms[key]?.name}
                </span>
              ))}
            </div>
          </div>
        )}

        {/* Error Display */}
        {error && (
          <div className="bg-red-50 border border-red-200 rounded-lg p-3">
            <div className="flex items-start gap-2 text-red-800 text-sm">
              <svg
                className="w-4 h-4 mt-0.5 flex-shrink-0"
                fill="currentColor"
                viewBox="0 0 20 20"
              >
                <path
                  fillRule="evenodd"
                  d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z"
                  clipRule="evenodd"
                />
              </svg>
              <span>{error}</span>
            </div>
          </div>
        )}

        {/* Results Display */}
        {results && (
          <div className="border rounded-lg p-3 bg-green-50 border-green-200">
            <h4 className="font-semibold text-green-900 mb-3 text-sm">
              ✅ Search Results
            </h4>

            <div className="grid grid-cols-2 gap-2 mb-3">
              <div className="bg-white p-2 rounded-md">
                <div className="text-xl font-bold text-blue-600">
                  {results.total_leads_found}
                </div>
                <div className="text-xs text-gray-600">Leads Found</div>
              </div>
              <div className="bg-white p-2 rounded-md">
                <div className="text-xl font-bold text-green-600">
                  {results.total_leads_imported}
                </div>
                <div className="text-xs text-gray-600">Imported</div>
              </div>
              <div className="bg-white p-2 rounded-md">
                <div className="text-xl font-bold text-purple-600">
                  {results.platforms_searched.length}
                </div>
                <div className="text-xs text-gray-600">Platforms</div>
              </div>
              <div className="bg-white p-2 rounded-md">
                <div className="text-xl font-bold text-orange-600">
                  {results.total_leads_found - results.total_leads_imported}
                </div>
                <div className="text-xs text-gray-600">Duplicates</div>
              </div>
            </div>

            <div className="space-y-1.5">
              <h5 className="font-medium text-gray-900 text-xs">
                Results by Platform:
              </h5>
              {Object.entries(results.results_by_platform).map(
                ([platform, count]: [string, any]) => (
                  <div
                    key={platform}
                    className="flex justify-between items-center bg-white p-2 rounded text-sm"
                  >
                    <span className="font-medium text-sm">
                      {platforms[platform]?.name || platform}
                    </span>
                    <span className="px-2 py-0.5 bg-blue-100 text-blue-800 rounded-full text-xs font-medium">
                      {count} leads
                    </span>
                  </div>
                )
              )}
            </div>

            <div className="mt-3 p-2 bg-white rounded-md text-xs text-gray-600">
              <strong>Batch ID:</strong> {results.import_batch_id}
            </div>
          </div>
        )}
      </div>

      {/* Action Buttons - Fixed at bottom */}
      <div className="flex-shrink-0 flex gap-2 pt-4 border-t mt-4">
        <Button
          variant="primary"
          onClick={handleSearch}
          disabled={isSearching || selectedPlatforms.length === 0}
          className="flex-1"
        >
          {isSearching ? (
            <>
              <svg
                className="animate-spin h-4 w-4 mr-2 inline"
                viewBox="0 0 24 24"
              >
                <circle
                  className="opacity-25"
                  cx="12"
                  cy="12"
                  r="10"
                  stroke="currentColor"
                  strokeWidth="4"
                  fill="none"
                />
                <path
                  className="opacity-75"
                  fill="currentColor"
                  d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
                />
              </svg>
              Searching...
            </>
          ) : (
            `🔍 Search ${selectedPlatforms.length} Platform${
              selectedPlatforms.length !== 1 ? "s" : ""
            }`
          )}
        </Button>
        <Button variant="secondary" onClick={onClose} className="px-6">
          Close
        </Button>
      </div>
    </div>
  );
};
