import React, { useEffect, useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { PageState } from "../components/AppShell";
import { Button } from "../components/Button";
import { Modal } from "../components/Modal";
import { LeadForm } from "../components/LeadForm";
import { AIInsightsPanel } from "../components/AIInsightsPanel";
import { AIFeaturesPanel } from "../components/AIFeaturesPanel";
import { WebLeadFinder } from "../components/WebLeadFinder";
import { LeadImportPanel } from "../components/LeadImportPanel";
import { Icon } from "../components/Icon";
import { TierMeter } from "../components/TierMeter";
import { FreshnessBadge } from "../components/FreshnessBadge";
import {
  useLeads,
  useCreateLead,
  useUpdateLead,
  useDeleteLead,
} from "../hooks/useLeadsQuery";
import { LeadCreate, LeadUpdate, Lead } from "../types/Lead";
import { aiService } from "../services/aiService";
import { getErrorMessage } from "../services/errors";

const statusChip: Record<string, string> = {
  NEW: "bg-brand-softer text-ink-soft",
  CONTACTED: "bg-moss/15 text-moss",
  QUALIFIED: "bg-moss/15 text-moss",
  DEMO_BOOKED: "bg-signal/15 text-signal-deep",
  PILOT: "bg-signal/15 text-signal-deep",
  CONVERTED: "bg-moss text-white",
  LOST: "bg-haze/15 text-haze",
};

export const LeadsPage: React.FC = () => {
  const navigate = useNavigate();
  const { data, isLoading, error } = useLeads();
  const createLeadMutation = useCreateLead();
  const updateLeadMutation = useUpdateLead();
  const deleteLeadMutation = useDeleteLead();

  const leads = data?.leads || [];
  const total = data?.total || 0;

  const [isModalOpen, setIsModalOpen] = useState(false);
  const [selectedLead, setSelectedLead] = useState<Lead | null>(null);
  const [searchQuery, setSearchQuery] = useState("");
  const [isSearching, setIsSearching] = useState(false);
  const [searchResults, setSearchResults] = useState<number[] | null>(null);
  const [searchExplanation, setSearchExplanation] = useState("");
  const [isWebLeadFinderOpen, setIsWebLeadFinderOpen] = useState(false);
  const [showImportPanel, setShowImportPanel] = useState(false);
  const [currentPage, setCurrentPage] = useState(1);
  const [pageSize, setPageSize] = useState(10);
  const pageSizeOptions = [10, 20, 50];
  const [actionError, setActionError] = useState<string | null>(null);

  const handleCreateLead = async (leadData: LeadCreate) => {
    // Let the error reach LeadForm: it shows the message and keeps what the
    // user typed. Swallowing it here made the form look like it succeeded and
    // wipe itself.
    await createLeadMutation.mutateAsync(leadData);
    setIsModalOpen(false);
  };

  const handleUpdateStatus = async (id: number, status: string) => {
    const updateData: LeadUpdate = { status: status as any };
    setActionError(null);
    try {
      await updateLeadMutation.mutateAsync({ id, data: updateData });
    } catch (err) {
      setActionError(getErrorMessage(err, "Couldn't update that lead."));
    }
  };

  const handleDeleteLead = async (id: number) => {
    if (!confirm("Delete this lead? This can't be undone.")) return;
    setActionError(null);
    try {
      await deleteLeadMutation.mutateAsync(id);
    } catch (err) {
      setActionError(getErrorMessage(err, "Couldn't delete that lead."));
    }
  };

  const handleAISearch = async () => {
    if (!searchQuery.trim()) {
      setSearchResults(null);
      setSearchExplanation("");
      return;
    }

    setIsSearching(true);
    try {
      const result = await aiService.searchLeads(searchQuery);
      if (result.success && result.data) {
        const leadIds = result.data.matching_lead_ids || [];
        const explanation = result.data.explanation || "";
        setSearchResults(leadIds);
        setSearchExplanation(explanation);
        setCurrentPage(1);
        if (leadIds.length === 0) {
          alert(`No leads found matching: "${searchQuery}"\n\n${explanation}`);
        }
      } else {
        alert(result.message || "AI search failed");
        setSearchResults(null);
        setSearchExplanation("");
      }
    } catch (error) {
      console.error("AI search error:", error);
      alert("Failed to perform AI search. Please check the console for details.");
      setSearchResults(null);
      setSearchExplanation("");
    } finally {
      setIsSearching(false);
    }
  };

  const clearSearch = () => {
    setSearchQuery("");
    setSearchResults(null);
    setSearchExplanation("");
    setCurrentPage(1);
  };

  const filteredLeads = useMemo(() => {
    if (searchResults === null) return leads;
    return leads.filter((lead) => searchResults.includes(lead.id));
  }, [leads, searchResults]);

  useEffect(() => {
    setCurrentPage(1);
  }, [leads.length, pageSize]);

  const totalFiltered = filteredLeads.length;
  const totalPages = Math.max(1, Math.ceil(totalFiltered / pageSize));

  useEffect(() => {
    if (currentPage > totalPages) setCurrentPage(totalPages);
  }, [currentPage, totalPages]);

  const startIndex = (currentPage - 1) * pageSize;
  const displayedLeads = filteredLeads.slice(startIndex, startIndex + pageSize);

  if (isLoading) {
    return (
      <PageState>
        <span className="h-6 w-6 animate-spin rounded-full border-2 border-line border-t-signal" />
        <span className="font-mono text-xs uppercase tracking-widest">
          Loading leads…
        </span>
      </PageState>
    );
  }

  if (error) {
    return (
      <>
        <div className="rounded-lg border border-signal/25 bg-signal/[0.06] px-4 py-3 text-signal-deep">
          Couldn't load leads. Refresh to try again.
        </div>
      </>
    );
  }

  const thClass =
    "px-6 py-3 text-left font-mono text-[10px] font-semibold uppercase tracking-widest text-haze";

  return (
    <>
      {/* Header */}
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="eyebrow">
            Pipeline
          </p>
          <h1 className="mt-2 flex items-baseline gap-3 font-display text-3xl font-semibold tracking-tight text-ink">
            Leads
            <span className="font-mono text-base font-medium tnum text-haze">
              {total}
            </span>
          </h1>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button
            variant="secondary"
            onClick={() => setShowImportPanel(!showImportPanel)}
          >
            <Icon name="import" size={16} />
            {showImportPanel ? "Hide import" : "Import"}
          </Button>
          <Button variant="secondary" onClick={() => setIsWebLeadFinderOpen(true)}>
            <Icon name="globe" size={16} />
            Find new leads
          </Button>
          <Button onClick={() => setIsModalOpen(true)}>
            <Icon name="plus" size={16} />
            Create lead
          </Button>
        </div>
      </header>

      {actionError && (
        <div
          role="alert"
          className="mt-5 flex items-start gap-2 rounded-lg border border-signal/30 bg-signal/5 px-4 py-3 text-sm text-signal-deep"
        >
          <Icon name="alert" size={15} className="mt-0.5 shrink-0" />
          <span>{actionError}</span>
        </div>
      )}

      {showImportPanel && (
        <div className="mt-6">
          <LeadImportPanel />
        </div>
      )}

      {/* AI search */}
      <div className="mt-6 rounded-xl border border-line bg-card p-4 shadow-soft">
        <div className="flex flex-wrap gap-3">
          <div className="relative flex-1">
            <span className="pointer-events-none absolute left-3.5 top-1/2 -translate-y-1/2 text-haze">
              <Icon name="ai" size={17} />
            </span>
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && handleAISearch()}
              placeholder="Ask AI — “high-value enterprise leads”, “new from website”…"
              className="w-full rounded-lg border border-line bg-canvas py-2.5 pl-10 pr-10 text-sm text-ink transition focus:border-signal focus:outline-none focus:ring-2 focus:ring-signal/20"
              disabled={isSearching}
            />
            {isSearching && (
              <div className="absolute right-3 top-1/2 -translate-y-1/2">
                <div className="h-4 w-4 animate-spin rounded-full border-2 border-line border-t-signal" />
              </div>
            )}
          </div>
          <Button onClick={handleAISearch} disabled={isSearching}>
            {isSearching ? "Searching…" : "Search"}
          </Button>
          {searchResults !== null && (
            <Button variant="ghost" onClick={clearSearch}>
              Clear
            </Button>
          )}
        </div>
        {searchExplanation && (
          <div className="mt-3 rounded-lg border border-moss/20 bg-moss/[0.06] px-4 py-3 text-sm text-ink-soft">
            <span className="font-semibold text-moss">
              {searchResults?.length || 0} matched:
            </span>{" "}
            {searchExplanation}
          </div>
        )}
      </div>

      {/* Table */}
      <div className="mt-6 overflow-hidden rounded-xl border border-line bg-card shadow-card">
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="border-b border-line bg-brand-softer/40">
                <th className={thClass}>Signal</th>
                <th className={thClass}>Name</th>
                <th className={thClass}>Email</th>
                <th className={thClass}>Phone</th>
                <th className={thClass}>Source</th>
                <th className={thClass}>Score</th>
                <th className={thClass}>Status</th>
                <th className={thClass}>Assigned</th>
                <th className={`${thClass} text-right`}>Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line">
              {totalFiltered === 0 && searchResults !== null ? (
                <tr>
                  <td colSpan={9} className="px-6 py-12 text-center">
                    <div className="flex flex-col items-center gap-2">
                      <Icon name="search" size={24} className="text-haze" />
                      <span className="text-sm font-medium text-ink">
                        No leads match your search
                      </span>
                      <span className="text-sm text-haze">
                        Try a different query, or clear the search.
                      </span>
                    </div>
                  </td>
                </tr>
              ) : totalFiltered === 0 ? (
                <tr>
                  <td colSpan={9} className="px-6 py-12 text-center">
                    <div className="flex flex-col items-center gap-2">
                      <Icon name="leads" size={24} className="text-haze" />
                      <span className="text-sm font-medium text-ink">
                        No leads yet
                      </span>
                      <span className="text-sm text-haze">
                        Create one, or run Find new leads to fill the pipeline.
                      </span>
                    </div>
                  </td>
                </tr>
              ) : null}
              {displayedLeads.map((lead) => (
                <tr
                  key={lead.id}
                  className="cursor-pointer transition-colors hover:bg-brand-softer/40"
                  // useNavigate, not window.location: a full reload threw away
                  // the query cache and re-downloaded the whole bundle.
                  onClick={() => navigate(`/leads/${lead.id}`)}
                >
                  <td className="px-6 py-4">
                    <TierMeter score={lead.lead_score} />
                  </td>
                  <td className="whitespace-nowrap px-6 py-4 font-medium text-ink">
                    {/* A real link, so the row is reachable and openable by
                        keyboard — the row's onClick alone is mouse-only. */}
                    <Link
                      to={`/leads/${lead.id}`}
                      onClick={(e) => e.stopPropagation()}
                      className="rounded transition-colors hover:text-signal-deep focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-signal/50"
                    >
                      {lead.name}
                    </Link>
                  </td>
                  <td className="whitespace-nowrap px-6 py-4 font-mono text-xs text-ink-soft">
                    {lead.email}
                  </td>
                  <td className="whitespace-nowrap px-6 py-4 font-mono text-xs text-ink-soft">
                    {lead.phone}
                  </td>
                  <td className="whitespace-nowrap px-6 py-4 text-sm capitalize text-ink-soft">
                    {lead.source.replace("_", " ")}
                  </td>
                  <td className="whitespace-nowrap px-6 py-4">
                    <span className="font-mono text-sm font-semibold tnum text-ink">
                      {lead.lead_score}
                    </span>
                  </td>
                  <td
                    className="whitespace-nowrap px-6 py-4"
                    onClick={(e) => e.stopPropagation()}
                  >
                    <select
                      value={lead.status}
                      onChange={(e) =>
                        handleUpdateStatus(lead.id, e.target.value)
                      }
                      className={`cursor-pointer rounded-md border-0 px-2.5 py-1 text-xs font-semibold uppercase tracking-wide focus:outline-none focus:ring-2 focus:ring-signal/30 ${
                        statusChip[lead.status] || "bg-brand-softer text-ink"
                      }`}
                    >
                      <option value="NEW">New</option>
                      <option value="CONTACTED">Contacted</option>
                      <option value="QUALIFIED">Qualified</option>
                      <option value="DEMO_BOOKED">Demo booked</option>
                      <option value="PILOT">Pilot</option>
                      <option value="CONVERTED">Converted</option>
                      <option value="LOST">Lost</option>
                    </select>
                  </td>
                  <td className="whitespace-nowrap px-6 py-4 text-sm text-ink-soft">
                    {lead.assigned_to ? `#${lead.assigned_to}` : "—"}
                  </td>
                  <td
                    className="whitespace-nowrap px-6 py-4 text-right"
                    onClick={(e) => e.stopPropagation()}
                  >
                    <div className="flex justify-end gap-2">
                      <Button
                        variant="secondary"
                        onClick={() => setSelectedLead(lead)}
                        className="px-3 py-1.5 text-xs"
                      >
                        View
                      </Button>
                      <Button
                        variant="danger"
                        onClick={() => handleDeleteLead(lead.id)}
                        className="px-3 py-1.5 text-xs"
                      >
                        Delete
                      </Button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {/* Pagination */}
        <div className="flex flex-col gap-3 border-t border-line bg-brand-softer/30 px-6 py-4 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center gap-3 font-mono text-xs text-haze">
            <span className="uppercase tracking-wider">Rows</span>
            <select
              value={pageSize}
              onChange={(event) => {
                setPageSize(Number(event.target.value));
                setCurrentPage(1);
              }}
              className="rounded-md border border-line bg-card px-2 py-1 text-ink focus:outline-none focus:ring-2 focus:ring-signal/30"
            >
              {pageSizeOptions.map((option) => (
                <option key={option} value={option}>
                  {option}
                </option>
              ))}
            </select>
            <span className="tnum">
              {totalFiltered === 0 ? 0 : startIndex + 1}–
              {Math.min(startIndex + pageSize, totalFiltered)} of {totalFiltered}
            </span>
          </div>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setCurrentPage((prev) => Math.max(prev - 1, 1))}
              disabled={currentPage === 1}
              className="flex h-8 w-8 items-center justify-center rounded-md border border-line bg-card text-ink-soft transition hover:border-moss/40 disabled:opacity-40"
              aria-label="Previous page"
            >
              <Icon name="chevron-left" size={16} />
            </button>
            <span className="font-mono text-xs text-ink-soft">
              <span className="font-semibold text-ink tnum">{currentPage}</span>
              <span className="text-haze"> / {totalPages}</span>
            </span>
            <button
              type="button"
              onClick={() =>
                setCurrentPage((prev) => Math.min(prev + 1, totalPages))
              }
              disabled={currentPage === totalPages || totalFiltered === 0}
              className="flex h-8 w-8 items-center justify-center rounded-md border border-line bg-card text-ink-soft transition hover:border-moss/40 disabled:opacity-40"
              aria-label="Next page"
            >
              <Icon name="chevron-right" size={16} />
            </button>
          </div>
        </div>
      </div>

      <Modal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        title="Create new lead"
      >
        <LeadForm
          onSubmit={handleCreateLead}
          onCancel={() => setIsModalOpen(false)}
        />
      </Modal>

      <Modal
        isOpen={!!selectedLead}
        onClose={() => setSelectedLead(null)}
        title={`Lead: ${selectedLead?.name || ""}`}
        size="lg"
        height="short"
      >
        {selectedLead && (
          <div className="space-y-6">
            <div className="flex flex-wrap items-center gap-3 rounded-lg border border-line bg-brand-softer/40 px-4 py-3">
              <TierMeter score={selectedLead.lead_score} size="md" />
              <span className="font-mono text-xs uppercase tracking-wider text-haze">
                score {selectedLead.lead_score}/100
              </span>
              <FreshnessBadge
                createdAt={selectedLead.created_at}
                source={selectedLead.source}
                className="ml-auto"
              />
            </div>

            {selectedLead.score_breakdown?.summary && (
              <p className="-mt-2 text-sm text-ink-soft">
                {selectedLead.score_breakdown.summary}
              </p>
            )}
            <div className="grid grid-cols-2 gap-4">
              {[
                ["Email", selectedLead.email],
                ["Phone", selectedLead.phone || "N/A"],
                ["Source", selectedLead.source],
                ["Status", selectedLead.status],
                ...(selectedLead.company_size
                  ? [["Company size", String(selectedLead.company_size)]]
                  : []),
              ].map(([label, value]) => (
                <div key={label}>
                  <label className="mb-1 block font-mono text-[10px] font-semibold uppercase tracking-widest text-haze">
                    {label}
                  </label>
                  <p className="text-ink">{value}</p>
                </div>
              ))}
            </div>

            {selectedLead.notes && (
              <div>
                <label className="mb-1 block font-mono text-[10px] font-semibold uppercase tracking-widest text-haze">
                  Notes
                </label>
                <p className="whitespace-pre-wrap text-ink">
                  {selectedLead.notes}
                </p>
              </div>
            )}

            <div className="border-t border-line pt-6">
              <h3 className="mb-4 font-display text-lg font-semibold text-ink">
                AI Insights
              </h3>
              <AIInsightsPanel
                leadId={selectedLead.id}
                leadName={selectedLead.name}
              />
            </div>

            <div className="border-t border-line pt-6">
              <h3 className="mb-4 font-display text-lg font-semibold text-ink">
                Advanced AI Features
              </h3>
              <AIFeaturesPanel leadId={selectedLead.id} />
            </div>
          </div>
        )}
      </Modal>

      <Modal
        isOpen={isWebLeadFinderOpen}
        onClose={() => setIsWebLeadFinderOpen(false)}
        title="Find new leads with AI"
        size="xl"
        height="tall"
      >
        <WebLeadFinder onClose={() => setIsWebLeadFinderOpen(false)} />
      </Modal>
    </>
  );
};
