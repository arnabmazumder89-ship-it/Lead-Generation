import React, { useEffect, useMemo, useState } from "react";
import { Sidebar } from "../components/Sidebar";
import { Button } from "../components/Button";
import { Modal } from "../components/Modal";
import { LeadForm } from "../components/LeadForm";
import { AIInsightsPanel } from "../components/AIInsightsPanel";
import { AIFeaturesPanel } from "../components/AIFeaturesPanel";
import { WebLeadFinder } from "../components/WebLeadFinder";
import { LeadImportPanel } from "../components/LeadImportPanel";
import {
  useLeads,
  useCreateLead,
  useUpdateLead,
  useDeleteLead,
} from "../hooks/useLeadsQuery";
import { LeadCreate, LeadUpdate, Lead } from "../types/Lead";
import { aiService } from "../services/aiService";

export const LeadsPage: React.FC = () => {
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

  const handleCreateLead = async (leadData: LeadCreate) => {
    try {
      await createLeadMutation.mutateAsync(leadData);
      setIsModalOpen(false);
    } catch (err) {
      // Error handled by mutation
    }
  };

  const handleUpdateStatus = async (id: number, status: string) => {
    const updateData: LeadUpdate = { status: status as any };
    try {
      await updateLeadMutation.mutateAsync({ id, data: updateData });
    } catch (err) {
      // Error handled by mutation
    }
  };

  const handleDeleteLead = async (id: number) => {
    if (confirm("Are you sure you want to delete this lead?")) {
      try {
        await deleteLeadMutation.mutateAsync(id);
      } catch (err) {
        // Error handled by mutation
      }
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
      console.log("AI Search Result:", result);

      if (result.success && result.data) {
        const leadIds = result.data.matching_lead_ids || [];
        const explanation = result.data.explanation || "";

        console.log("Matching Lead IDs:", leadIds);
        console.log("Explanation:", explanation);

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
      alert(
        "Failed to perform AI search. Please check the console for details."
      );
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
    if (searchResults === null) {
      return leads;
    }
    return leads.filter((lead) => searchResults.includes(lead.id));
  }, [leads, searchResults]);

  useEffect(() => {
    setCurrentPage(1);
  }, [leads.length, pageSize]);

  const totalFiltered = filteredLeads.length;
  const totalPages = Math.max(1, Math.ceil(totalFiltered / pageSize));

  useEffect(() => {
    if (currentPage > totalPages) {
      setCurrentPage(totalPages);
    }
  }, [currentPage, totalPages]);

  const startIndex = (currentPage - 1) * pageSize;
  const displayedLeads = filteredLeads.slice(startIndex, startIndex + pageSize);

  if (isLoading) {
    return (
      <div className="flex min-h-screen bg-surface">
        <Sidebar />
        <div className="flex-1 p-10 flex items-center justify-center">
          <div className="text-lg text-ink/60">Loading leads...</div>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex min-h-screen bg-surface">
        <Sidebar />
        <div className="flex-1 p-10">
          <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-xl shadow-sm">
            Error loading leads. Please try again.
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="flex min-h-screen bg-surface">
      <Sidebar />
      <div className="flex-1 p-4 lg:p-10 space-y-8 max-w-full overflow-x-hidden">
        <div className="flex flex-wrap justify-between items-center gap-4">
          <h1 className="text-3xl font-semibold text-ink">
            Leads <span className="text-ink/60 text-xl">({total})</span>
          </h1>
          <div className="flex gap-2">
            <Button
              variant="secondary"
              onClick={() => setShowImportPanel(!showImportPanel)}
            >
              📥 {showImportPanel ? "Hide Import" : "Import Leads"}
            </Button>
            <Button
              variant="secondary"
              onClick={() => setIsWebLeadFinderOpen(true)}
            >
              🌐 Find New Leads
            </Button>
            <Button onClick={() => setIsModalOpen(true)}>+ Create Lead</Button>
          </div>
        </div>

        {/* Lead Import Panel */}
        {showImportPanel && (
          <div className="mb-6">
            <LeadImportPanel />
          </div>
        )}

        {/* AI Search Bar */}
        <div className="bg-white/80 backdrop-blur rounded-2xl shadow-soft border border-brand/15 p-6">
          <div className="flex gap-3 flex-wrap">
            <div className="flex-1 relative">
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                onKeyPress={(e) => e.key === "Enter" && handleAISearch()}
                placeholder="🤖 AI Search: Try 'high-value enterprise leads' or 'new leads from website'"
                className="w-full px-4 py-3 rounded-xl border border-brand/20 bg-white/80 focus:outline-none focus:ring-2 focus:ring-accent focus:border-accent text-ink"
                disabled={isSearching}
              />
              {isSearching && (
                <div className="absolute right-3 top-3">
                  <div className="animate-spin h-5 w-5 border-2 border-accent border-t-transparent rounded-full"></div>
                </div>
              )}
            </div>
            <Button onClick={handleAISearch} disabled={isSearching}>
              {isSearching ? "Searching..." : "Search"}
            </Button>
            {searchResults !== null && (
              <Button variant="secondary" onClick={clearSearch}>
                Clear
              </Button>
            )}
          </div>
          {searchExplanation && (
            <div className="mt-4 p-4 bg-brand-softer/50 border border-brand/20 rounded-xl">
              <p className="text-sm text-ink/80">
                <span className="font-semibold">
                  AI Found {searchResults?.length || 0} leads:
                </span>{" "}
                {searchExplanation}
              </p>
            </div>
          )}
        </div>

        <div className="bg-white/90 backdrop-blur rounded-2xl shadow-card border border-brand/15 overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead className="bg-brand-softer/60">
                <tr>
                  <th className="px-6 py-3 text-left text-xs font-semibold tracking-wide text-ink/70 uppercase">
                    Name
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-semibold tracking-wide text-ink/70 uppercase">
                    Email
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-semibold tracking-wide text-ink/70 uppercase">
                    Phone
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-semibold tracking-wide text-ink/70 uppercase">
                    Source
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-semibold tracking-wide text-ink/70 uppercase">
                    Score
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-semibold tracking-wide text-ink/70 uppercase">
                    Status
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-semibold tracking-wide text-ink/70 uppercase">
                    Assigned
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-semibold tracking-wide text-ink/70 uppercase">
                    Actions
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-brand/10">
                {totalFiltered === 0 && searchResults !== null ? (
                  <tr>
                    <td
                      colSpan={8}
                      className="px-6 py-8 text-center text-ink/60"
                    >
                      <div className="flex flex-col items-center gap-2">
                        <span className="text-lg">
                          🔍 No leads match your search
                        </span>
                        <span className="text-sm">
                          Try a different search query or clear the search
                        </span>
                      </div>
                    </td>
                  </tr>
                ) : totalFiltered === 0 ? (
                  <tr>
                    <td
                      colSpan={8}
                      className="px-6 py-8 text-center text-ink/60"
                    >
                      No leads yet. Create your first lead!
                    </td>
                  </tr>
                ) : null}
                {displayedLeads.map((lead) => (
                  <tr
                    key={lead.id}
                    className="hover:bg-brand-softer/40 transition-colors cursor-pointer"
                    onClick={() => (window.location.href = `/leads/${lead.id}`)}
                  >
                    <td className="px-6 py-4 whitespace-nowrap text-ink font-medium">
                      {lead.name}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-ink/70">
                      {lead.email}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-ink/70">
                      {lead.phone}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-ink/70 capitalize">
                      {lead.source.replace("_", " ")}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      <span
                        className={`font-bold ${
                          lead.lead_score >= 80
                            ? "text-green-600"
                            : lead.lead_score >= 60
                            ? "text-yellow-600"
                            : "text-red-600"
                        }`}
                      >
                        {lead.lead_score}
                      </span>
                    </td>
                    <td
                      className="px-6 py-4 whitespace-nowrap"
                      onClick={(e) => e.stopPropagation()}
                    >
                      <select
                        value={lead.status}
                        onChange={(e) =>
                          handleUpdateStatus(lead.id, e.target.value)
                        }
                        className="px-3 py-2 border border-brand/30 rounded-lg text-sm bg-white/80 focus:outline-none focus:ring-2 focus:ring-accent"
                      >
                        <option value="NEW">NEW</option>
                        <option value="CONTACTED">CONTACTED</option>
                        <option value="QUALIFIED">QUALIFIED</option>
                        <option value="DEMO_BOOKED">DEMO BOOKED</option>
                        <option value="PILOT">PILOT</option>
                        <option value="CONVERTED">CONVERTED</option>
                        <option value="LOST">LOST</option>
                      </select>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-ink/70 text-sm">
                      {lead.assigned_to
                        ? `User #${lead.assigned_to}`
                        : "Unassigned"}
                    </td>
                    <td
                      className="px-6 py-4 whitespace-nowrap space-x-2"
                      onClick={(e) => e.stopPropagation()}
                    >
                      <Button
                        onClick={() => setSelectedLead(lead)}
                        className="text-sm px-3 py-1"
                      >
                        View
                      </Button>
                      <Button
                        variant="danger"
                        onClick={() => handleDeleteLead(lead.id)}
                        className="text-sm px-3 py-1"
                      >
                        Delete
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 px-6 py-4 border-t border-brand/10 bg-white/70">
            <div className="flex items-center gap-3 text-sm text-ink/70">
              <span>Rows per page:</span>
              <select
                value={pageSize}
                onChange={(event) => {
                  setPageSize(Number(event.target.value));
                  setCurrentPage(1);
                }}
                className="px-3 py-1.5 border border-brand/20 rounded-lg bg-white/80 focus:outline-none focus:ring-2 focus:ring-accent"
              >
                {pageSizeOptions.map((option) => (
                  <option key={option} value={option}>
                    {option}
                  </option>
                ))}
              </select>
              <span>
                Showing {totalFiltered === 0 ? 0 : startIndex + 1}–
                {Math.min(startIndex + pageSize, totalFiltered)} of{" "}
                {totalFiltered}
              </span>
            </div>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => setCurrentPage((prev) => Math.max(prev - 1, 1))}
                disabled={currentPage === 1}
                className="px-3 py-1.5 rounded-lg border border-brand/20 bg-white/80 text-sm text-ink/70 disabled:opacity-50 disabled:cursor-not-allowed hover:bg-brand-softer/50"
              >
                Previous
              </button>
              <div className="flex items-center gap-1 text-sm text-ink/70">
                <span>Page</span>
                <span className="font-semibold text-ink">{currentPage}</span>
                <span>of</span>
                <span className="font-semibold text-ink">{totalPages}</span>
              </div>
              <button
                type="button"
                onClick={() =>
                  setCurrentPage((prev) => Math.min(prev + 1, totalPages))
                }
                disabled={currentPage === totalPages || totalFiltered === 0}
                className="px-3 py-1.5 rounded-lg border border-brand/20 bg-white/80 text-sm text-ink/70 disabled:opacity-50 disabled:cursor-not-allowed hover:bg-brand-softer/50"
              >
                Next
              </button>
            </div>
          </div>
        </div>

        <Modal
          isOpen={isModalOpen}
          onClose={() => setIsModalOpen(false)}
          title="Create New Lead"
        >
          <LeadForm
            onSubmit={handleCreateLead}
            onCancel={() => setIsModalOpen(false)}
          />
        </Modal>

        <Modal
          isOpen={!!selectedLead}
          onClose={() => setSelectedLead(null)}
          title={`Lead Details: ${selectedLead?.name || ""}`}
          size="lg"
          height="short"
        >
          {selectedLead && (
            <div className="space-y-6">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-ink/70 mb-1">
                    Email
                  </label>
                  <p className="text-ink">{selectedLead.email}</p>
                </div>
                <div>
                  <label className="block text-sm font-medium text-ink/70 mb-1">
                    Phone
                  </label>
                  <p className="text-ink">{selectedLead.phone || "N/A"}</p>
                </div>
                <div>
                  <label className="block text-sm font-medium text-ink/70 mb-1">
                    Source
                  </label>
                  <p className="text-ink">{selectedLead.source}</p>
                </div>
                <div>
                  <label className="block text-sm font-medium text-ink/70 mb-1">
                    Status
                  </label>
                  <p className="text-ink">{selectedLead.status}</p>
                </div>
                {selectedLead.company_size && (
                  <div>
                    <label className="block text-sm font-medium text-ink/70 mb-1">
                      Company Size
                    </label>
                    <p className="text-ink">{selectedLead.company_size}</p>
                  </div>
                )}
                {selectedLead.lead_score && (
                  <div>
                    <label className="block text-sm font-medium text-ink/70 mb-1">
                      Lead Score
                    </label>
                    <p className="text-ink">{selectedLead.lead_score}/100</p>
                  </div>
                )}
              </div>

              {selectedLead.notes && (
                <div>
                  <label className="block text-sm font-medium text-ink/70 mb-1">
                    Notes
                  </label>
                  <p className="text-ink whitespace-pre-wrap">
                    {selectedLead.notes}
                  </p>
                </div>
              )}

              <div className="border-t border-brand/15 pt-6">
                <h3 className="text-lg font-semibold text-ink mb-4">
                  AI Insights
                </h3>
                <AIInsightsPanel
                  leadId={selectedLead.id}
                  leadName={selectedLead.name}
                />
              </div>

              <div className="border-t border-brand/15 pt-6">
                <h3 className="text-lg font-semibold text-ink mb-4">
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
          title="🌐 Find New Leads with AI"
          size="xl"
          height="tall"
        >
          <WebLeadFinder onClose={() => setIsWebLeadFinderOpen(false)} />
        </Modal>
      </div>
    </div>
  );
};
