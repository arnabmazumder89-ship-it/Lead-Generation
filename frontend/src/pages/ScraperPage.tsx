import React, { useState } from "react";
import { Sidebar } from "../components/Sidebar";
import {
  useScrapers,
  useDeleteScraper,
  useRunScraper,
} from "../hooks/useScraperQuery";
import { Button } from "../components/Button";
import { Scraper } from "../types/Scraper";
import { ScraperBuilderModal } from "../components/ScraperBuilderModal";

export const ScraperPage: React.FC = () => {
  const { data: scrapersData, isLoading } = useScrapers();
  const deleteScraper = useDeleteScraper();
  const runScraper = useRunScraper();

  const [showBuilder, setShowBuilder] = useState(false);
  const [editingScraper, setEditingScraper] = useState<Scraper | null>(null);
  const [runningScraperId, setRunningScraperId] = useState<number | null>(null);

  const handleCreateNew = () => {
    setEditingScraper(null);
    setShowBuilder(true);
  };

  const handleEdit = (scraper: Scraper) => {
    setEditingScraper(scraper);
    setShowBuilder(true);
  };

  const handleDelete = async (id: number) => {
    if (window.confirm("Are you sure you want to delete this scraper?")) {
      await deleteScraper.mutateAsync(id);
    }
  };

  const handleRun = async (id: number) => {
    setRunningScraperId(id);
    try {
      await runScraper.mutateAsync({ scraperId: id });
      alert("Scraper executed successfully!");
    } catch (error: any) {
      alert(error.response?.data?.detail || "Failed to run scraper");
    } finally {
      setRunningScraperId(null);
    }
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="text-gray-500">Loading scrapers...</div>
      </div>
    );
  }

  const scrapers = scrapersData?.scrapers || [];

  return (
    <div className="flex min-h-screen bg-surface">
      <Sidebar />
      <div className="flex-1 p-4 lg:p-8 max-w-full overflow-x-hidden">
        <div className="flex justify-between items-center mb-6">
          <div>
            <h1 className="text-3xl font-bold text-gray-900">Web Scrapers</h1>
            <p className="text-gray-600 mt-1">
              Extract leads from any website automatically
            </p>
          </div>
          <Button onClick={handleCreateNew}>+ New Scraper</Button>
        </div>

        {scrapers.length === 0 ? (
          <div className="bg-white rounded-lg shadow p-12 text-center">
            <div className="text-6xl mb-4">🕷️</div>
            <h3 className="text-xl font-semibold text-gray-900 mb-2">
              No Scrapers Yet
            </h3>
            <p className="text-gray-600 mb-6">
              Create your first web scraper to start extracting leads from
              websites
            </p>
            <Button onClick={handleCreateNew}>Create Your First Scraper</Button>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {scrapers.map((scraper) => (
              <div
                key={scraper.id}
                className="bg-white rounded-lg shadow hover:shadow-lg transition-shadow p-6"
              >
                <div className="flex items-start justify-between mb-4">
                  <div className="flex-1">
                    <h3 className="text-lg font-semibold text-gray-900 mb-1">
                      {scraper.name}
                    </h3>
                    <p className="text-sm text-gray-600 mb-2">
                      {scraper.description || "No description"}
                    </p>
                    <div className="text-xs text-gray-500 truncate">
                      {scraper.target_url}
                    </div>
                  </div>
                  <div
                    className={`px-2 py-1 rounded text-xs font-medium ${
                      scraper.is_active
                        ? "bg-green-100 text-green-800"
                        : "bg-gray-100 text-gray-800"
                    }`}
                  >
                    {scraper.is_active ? "Active" : "Inactive"}
                  </div>
                </div>

                <div className="grid grid-cols-3 gap-4 py-4 border-t border-b mb-4">
                  <div>
                    <div className="text-2xl font-bold text-gray-900">
                      {scraper.total_runs}
                    </div>
                    <div className="text-xs text-gray-600">Runs</div>
                  </div>
                  <div>
                    <div className="text-2xl font-bold text-blue-600">
                      {scraper.total_leads_found}
                    </div>
                    <div className="text-xs text-gray-600">Found</div>
                  </div>
                  <div>
                    <div className="text-2xl font-bold text-green-600">
                      {scraper.total_leads_imported}
                    </div>
                    <div className="text-xs text-gray-600">Imported</div>
                  </div>
                </div>

                <div className="flex gap-2">
                  <button
                    onClick={() => handleRun(scraper.id)}
                    disabled={runningScraperId === scraper.id}
                    className="flex-1 px-3 py-2 bg-blue-600 text-white rounded hover:bg-blue-700 disabled:opacity-50 text-sm font-medium"
                  >
                    {runningScraperId === scraper.id ? "Running..." : "▶ Run"}
                  </button>
                  <button
                    onClick={() => handleEdit(scraper)}
                    className="px-3 py-2 border border-gray-300 rounded hover:bg-gray-50 text-sm"
                  >
                    ✏️
                  </button>
                  <button
                    onClick={() => handleDelete(scraper.id)}
                    className="px-3 py-2 border border-red-300 text-red-600 rounded hover:bg-red-50 text-sm"
                  >
                    🗑️
                  </button>
                </div>

                {scraper.last_run && (
                  <div className="mt-3 text-xs text-gray-500">
                    Last run: {new Date(scraper.last_run).toLocaleString()}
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
      </div>
    </div>
  );
};
