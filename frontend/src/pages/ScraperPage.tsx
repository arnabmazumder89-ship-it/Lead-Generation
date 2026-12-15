import React, { useState } from "react";
import {
  useScrapers,
  useDeleteScraper,
  useRunScraper,
} from "../hooks/useScraperQuery";
import { Button } from "../components/Button";
import { Icon } from "../components/Icon";
import { Scraper } from "../types/Scraper";
import { ScraperBuilderModal } from "../components/ScraperBuilderModal";
import { getErrorMessage } from "../services/errors";

export const ScraperPage: React.FC = () => {
  const { data: scrapersData, isLoading } = useScrapers();
  const deleteScraper = useDeleteScraper();
  const runScraper = useRunScraper();

  const [showBuilder, setShowBuilder] = useState(false);
  const [editingScraper, setEditingScraper] = useState<Scraper | null>(null);
  const [runningScraperId, setRunningScraperId] = useState<number | null>(null);
  const [runNotice, setRunNotice] = useState<{
    tone: "success" | "warning" | "error";
    text: string;
  } | null>(null);

  const handleCreateNew = () => {
    setEditingScraper(null);
    setShowBuilder(true);
  };
  const handleEdit = (scraper: Scraper) => {
    setEditingScraper(scraper);
    setShowBuilder(true);
  };
  const handleDelete = async (id: number) => {
    if (!window.confirm("Delete this scraper? This can't be undone.")) return;
    setRunNotice(null);
    try {
      await deleteScraper.mutateAsync(id);
    } catch (error) {
      setRunNotice({
        tone: "error",
        text: getErrorMessage(error, "Couldn't delete that scraper."),
      });
    }
  };

  const handleRun = async (id: number) => {
    setRunningScraperId(id);
    setRunNotice(null);
    try {
      const run = await runScraper.mutateAsync({ scraperId: id });
      // A "partial" run — page 1 fine, page 2 rate-limited, or a pagination
      // selector that stopped matching — used to report as a clean success
      // because any 2xx did.
      const partial = run?.status === "partial";
      setRunNotice({
        tone: partial ? "warning" : "success",
        text: partial
          ? `Finished with warnings: ${run.pages_scraped} page(s), ${run.leads_found} found, ${run.leads_imported} imported. ${run.error_message ?? ""}`
          : `Done: ${run?.pages_scraped ?? 0} page(s), ${run?.leads_found ?? 0} found, ${run?.leads_imported ?? 0} imported.`,
      });
    } catch (error) {
      setRunNotice({
        tone: "error",
        text: getErrorMessage(error, "The scraper run failed."),
      });
    } finally {
      setRunningScraperId(null);
    }
  };

  const scrapers = scrapersData?.scrapers || [];

  const stat = (value: number, label: string, accent = "text-ink") => (
    <div>
      <div className={`font-mono text-xl font-semibold tnum ${accent}`}>
        {value}
      </div>
      <div className="font-mono text-[10px] uppercase tracking-widest text-haze">
        {label}
      </div>
    </div>
  );

  return (
    <>
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="eyebrow">
            Scrapers
          </p>
          <h1 className="mt-2 font-display text-3xl font-semibold tracking-tight text-ink">
            Web scrapers
          </h1>
          <p className="mt-2 text-sm text-ink-soft">
            Pull leads from any site on a repeatable recipe.
          </p>
        </div>
        <Button onClick={handleCreateNew}>
          <Icon name="plus" size={16} />
          New scraper
        </Button>
      </header>

      {runNotice && (
        <div
          role="alert"
          className={`mt-6 flex items-start gap-2 rounded-lg border px-4 py-3 text-sm ${
            runNotice.tone === "error"
              ? "border-signal/30 bg-signal/5 text-signal-deep"
              : runNotice.tone === "warning"
              ? "border-line bg-brand-softer/50 text-ink-soft"
              : "border-moss/30 bg-moss/5 text-moss"
          }`}
        >
          <Icon
            name={runNotice.tone === "success" ? "check" : "alert"}
            size={15}
            className="mt-0.5 shrink-0"
          />
          <span>{runNotice.text}</span>
        </div>
      )}

      {isLoading ? (
        <div className="mt-16 flex flex-col items-center gap-3 text-haze">
          <span className="h-6 w-6 animate-spin rounded-full border-2 border-line border-t-signal" />
          <span className="font-mono text-xs uppercase tracking-widest">
            Loading scrapers…
          </span>
        </div>
      ) : scrapers.length === 0 ? (
        <div className="mt-6 flex flex-col items-center gap-3 rounded-xl border border-dashed border-line bg-card px-6 py-16 text-center">
          <span className="flex h-12 w-12 items-center justify-center rounded-xl bg-brand-softer text-moss">
            <Icon name="scrapers" size={24} />
          </span>
          <h3 className="font-display text-lg font-semibold text-ink">
            No scrapers yet
          </h3>
          <p className="max-w-sm text-sm text-haze">
            Build your first scraper to start extracting leads from a website
            automatically.
          </p>
          <Button onClick={handleCreateNew} className="mt-1">
            <Icon name="plus" size={16} />
            Create your first scraper
          </Button>
        </div>
      ) : (
        <div className="mt-6 grid grid-cols-1 gap-5 md:grid-cols-2 lg:grid-cols-3">
          {scrapers.map((scraper) => (
            <div
              key={scraper.id}
              className="flex flex-col rounded-xl border border-line bg-card p-6 shadow-soft transition-all hover:-translate-y-0.5 hover:shadow-card"
            >
              <div className="flex items-start justify-between gap-3">
                <div className="min-w-0 flex-1">
                  <h3 className="truncate font-display text-base font-semibold text-ink">
                    {scraper.name}
                  </h3>
                  <p className="mt-0.5 line-clamp-2 text-sm text-ink-soft">
                    {scraper.description || "No description"}
                  </p>
                  <div className="mt-2 flex items-center gap-1.5 font-mono text-[11px] text-haze">
                    <Icon name="globe" size={13} />
                    <span className="truncate">{scraper.target_url}</span>
                  </div>
                </div>
                <span
                  className={`shrink-0 rounded-md px-2 py-0.5 font-mono text-[10px] font-semibold uppercase tracking-wider ${
                    scraper.is_active
                      ? "bg-moss/15 text-moss"
                      : "bg-haze/15 text-haze"
                  }`}
                >
                  {scraper.is_active ? "Active" : "Idle"}
                </span>
              </div>

              <div className="my-5 grid grid-cols-3 gap-4 border-y border-line py-4">
                {stat(scraper.total_runs, "Runs")}
                {stat(scraper.total_leads_found, "Found", "text-moss")}
                {stat(
                  scraper.total_leads_imported,
                  "Imported",
                  "text-signal-deep"
                )}
              </div>

              <div className="mt-auto flex gap-2">
                <Button
                  onClick={() => handleRun(scraper.id)}
                  disabled={runningScraperId === scraper.id}
                  className="flex-1"
                >
                  {runningScraperId === scraper.id ? (
                    "Running…"
                  ) : (
                    <>
                      <Icon name="target" size={15} />
                      Run
                    </>
                  )}
                </Button>
                <button
                  onClick={() => handleEdit(scraper)}
                  className="flex h-9 w-9 items-center justify-center rounded-lg border border-line text-ink-soft transition hover:border-moss/40 hover:text-ink"
                  aria-label="Edit scraper"
                >
                  <Icon name="settings" size={16} />
                </button>
                <button
                  onClick={() => handleDelete(scraper.id)}
                  className="flex h-9 w-9 items-center justify-center rounded-lg border border-signal/25 text-signal-deep transition hover:bg-signal/10"
                  aria-label="Delete scraper"
                >
                  <Icon name="logout" size={16} />
                </button>
              </div>

              {scraper.last_run && (
                <div className="mt-3 font-mono text-[11px] text-haze">
                  Last run · {new Date(scraper.last_run).toLocaleString()}
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {showBuilder && (
        <ScraperBuilderModal
          scraper={editingScraper}
          onClose={() => {
            setShowBuilder(false);
            setEditingScraper(null);
          }}
        />
      )}
    </>
  );
};
