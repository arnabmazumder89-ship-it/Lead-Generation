import React, { useState, useEffect } from "react";
import { Button } from "./Button";
import { Icon } from "./Icon";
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
      setError("Platforms didn't load. Reload to try again.");
    }
  };

  const togglePlatform = (platformKey: string) => {
    if (!platforms[platformKey]?.configured) {
      setError(
        `${platforms[platformKey]?.name} needs an API key before you can search it.`
      );
      return;
    }

    setError("");
    if (selectedPlatforms.includes(platformKey)) {
      setSelectedPlatforms(selectedPlatforms.filter((p) => p !== platformKey));
    } else {
      setSelectedPlatforms([...selectedPlatforms, platformKey]);
    }
  };

  const handleSearch = async () => {
    if (selectedPlatforms.length === 0) {
      setError("Pick at least one platform to search.");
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
      setError(
        err.response?.data?.detail || "The search failed. Try again in a moment."
      );
    } finally {
      setIsSearching(false);
    }
  };

  return (
    <div className="flex h-full flex-col overflow-hidden">
      <div className="flex-shrink-0 border-b border-line pb-4">
        <p className="eyebrow">Sources</p>
        <h3 className="mt-1 font-display text-lg font-semibold text-ink">
          Search several platforms at once
        </h3>
      </div>

      <div className="mt-4 flex-1 space-y-4 overflow-y-auto px-1">
        {/* Platform selection */}
        {Object.entries(categories).map(([category, platformKeys]) => (
          <div
            key={category}
            className="rounded-lg border border-line bg-card p-4"
          >
            <h4 className="eyebrow">{category}</h4>
            <div className="mt-3 grid grid-cols-2 gap-2">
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
                    aria-pressed={isSelected}
                    className={`rounded-lg border p-2.5 text-left transition-all ${
                      isSelected
                        ? "border-signal bg-signal/5"
                        : "border-line hover:border-moss/40 hover:bg-brand-softer/40"
                    } ${
                      !isConfigured
                        ? "cursor-not-allowed opacity-50"
                        : "cursor-pointer"
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <div className="min-w-0 flex-1">
                        <div className="truncate text-xs font-semibold text-ink">
                          {platform.name}
                        </div>
                        <div className="mt-0.5 font-mono text-[10px] uppercase tracking-wider text-haze">
                          {platform.tier}
                        </div>
                      </div>
                      {isSelected && (
                        <Icon
                          name="check"
                          size={14}
                          className="shrink-0 text-signal"
                        />
                      )}
                    </div>
                    {!isConfigured && (
                      <div className="mt-1 font-mono text-[10px] uppercase tracking-wider text-haze">
                        Needs API key
                      </div>
                    )}
                  </button>
                );
              })}
            </div>
          </div>
        ))}

        {/* Search parameters */}
        <div className="rounded-lg border border-line bg-brand-softer/30 p-4">
          <h4 className="eyebrow">Search parameters</h4>

          <div className="mt-3 space-y-4">
            <div>
              <label className="field-label" htmlFor="platform-query">
                Query
              </label>
              <input
                id="platform-query"
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="automation engineer, CRM"
                className="field-input bg-card"
              />
            </div>

            <div>
              <label className="field-label" htmlFor="platform-criteria">
                Narrow it down — optional
              </label>
              <textarea
                id="platform-criteria"
                value={targetCriteria}
                onChange={(e) => setTargetCriteria(e.target.value)}
                placeholder="SaaS companies, 50–500 employees, North America"
                rows={3}
                className="field-input resize-none bg-card"
              />
              <p className="mt-1.5 text-xs text-haze">
                Industry, company size, location, or seniority all work here.
              </p>
            </div>

            <div>
              <label className="field-label" htmlFor="platform-max">
                Max results per platform
              </label>
              <select
                id="platform-max"
                value={maxResults}
                onChange={(e) => setMaxResults(Number(e.target.value))}
                className="field-input bg-card"
              >
                <option value={25}>25</option>
                <option value={50}>50</option>
                <option value={100}>100</option>
                <option value={200}>200</option>
              </select>
            </div>
          </div>
        </div>

        {/* Selection summary */}
        {selectedPlatforms.length > 0 && (
          <div className="rounded-lg border border-line bg-card p-4">
            <span className="eyebrow">
              {selectedPlatforms.length} selected
            </span>
            <div className="mt-2 flex flex-wrap gap-1.5">
              {selectedPlatforms.map((key) => (
                <span
                  key={key}
                  className="rounded bg-moss/15 px-2 py-0.5 font-mono text-[11px] font-semibold uppercase tracking-wider text-moss"
                >
                  {platforms[key]?.name}
                </span>
              ))}
            </div>
          </div>
        )}

        {error && (
          <div className="flex items-start gap-2 rounded-lg border border-signal/30 bg-signal/5 px-3 py-2.5 text-sm text-signal-deep">
            <Icon name="alert" size={15} className="mt-0.5 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {/* Results */}
        {results && (
          <div className="animate-rise-in rounded-lg border border-line bg-card p-4">
            <div className="flex items-center gap-2">
              <Icon name="check" size={16} className="text-moss" />
              <h4 className="text-sm font-semibold text-ink">Search finished</h4>
            </div>

            <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-4">
              {[
                {
                  label: "Found",
                  value: results.total_leads_found,
                  color: "text-ink",
                },
                {
                  label: "Imported",
                  value: results.total_leads_imported,
                  color: "text-moss",
                },
                {
                  label: "Platforms",
                  value: results.platforms_searched.length,
                  color: "text-ink",
                },
                {
                  label: "Duplicates",
                  value:
                    results.total_leads_found - results.total_leads_imported,
                  color: "text-haze",
                },
              ].map((stat) => (
                <div key={stat.label}>
                  <div
                    className={`font-display text-2xl font-semibold tnum ${stat.color}`}
                  >
                    {stat.value}
                  </div>
                  <div className="mt-0.5 font-mono text-[11px] uppercase tracking-widest text-haze">
                    {stat.label}
                  </div>
                </div>
              ))}
            </div>

            <div className="mt-4 border-t border-line pt-3">
              <h5 className="eyebrow">By platform</h5>
              <ul className="mt-2 divide-y divide-line">
                {Object.entries(results.results_by_platform).map(
                  ([platform, count]: [string, any]) => (
                    <li
                      key={platform}
                      className="flex items-center justify-between py-2"
                    >
                      <span className="text-sm text-ink-soft">
                        {platforms[platform]?.name || platform}
                      </span>
                      <span className="font-mono text-sm font-semibold tnum text-ink">
                        {count}
                      </span>
                    </li>
                  )
                )}
              </ul>
            </div>

            <p className="mt-3 font-mono text-[11px] text-haze">
              Batch {results.import_batch_id}
            </p>
          </div>
        )}
      </div>

      {/* Actions */}
      <div className="mt-4 flex flex-shrink-0 gap-3 border-t border-line pt-4">
        <Button
          variant="primary"
          onClick={handleSearch}
          disabled={isSearching || selectedPlatforms.length === 0}
          className="flex-1"
        >
          {isSearching ? (
            <>
              <span className="h-4 w-4 animate-spin rounded-full border-2 border-white/40 border-t-white" />
              Searching…
            </>
          ) : (
            <>
              <Icon name="search" size={15} />
              Search {selectedPlatforms.length} platform
              {selectedPlatforms.length !== 1 ? "s" : ""}
            </>
          )}
        </Button>
        <Button variant="secondary" onClick={onClose}>
          Close
        </Button>
      </div>
    </div>
  );
};
