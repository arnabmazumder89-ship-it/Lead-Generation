import React from "react";
import { useParams, useNavigate } from "react-router-dom";
import { Sidebar } from "../components/Sidebar";
import { Button } from "../components/Button";
import { ActivityTimeline } from "../components/ActivityTimeline";
import { AIInsightsPanel } from "../components/AIInsightsPanel";
import { useLeads, useUpdateLead, useDeleteLead } from "../hooks/useLeadsQuery";
import { useLeadActivities } from "../hooks/useActivityQuery";
import { useUsers } from "../hooks/useUserQuery";
import { LeadStatus } from "../types/Lead";

export const LeadDetailPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const leadId = parseInt(id || "0");

  const { data } = useLeads();
  const { data: activities = [], isLoading: activitiesLoading } =
    useLeadActivities(leadId);
  const { data: users = [] } = useUsers();
  const updateLead = useUpdateLead();
  const deleteLead = useDeleteLead();

  const lead = data?.leads.find((l) => l.id === leadId);

  if (!lead) {
    return (
      <div className="flex min-h-screen bg-surface">
        <Sidebar />
        <div className="flex-1 p-10 flex items-center justify-center">
          <div className="text-center">
            <h2 className="text-2xl font-semibold text-ink mb-2">
              Lead Not Found
            </h2>
            <Button onClick={() => navigate("/leads")}>Back to Leads</Button>
          </div>
        </div>
      </div>
    );
  }

  const handleStatusChange = async (status: LeadStatus) => {
    await updateLead.mutateAsync({ id: leadId, data: { status } });
  };

  const handleAssignmentChange = async (assignedTo: number | null) => {
    await updateLead.mutateAsync({
      id: leadId,
      data: { assigned_to: assignedTo === null ? undefined : assignedTo },
    });
  };

  const handleDelete = async () => {
    if (confirm("Are you sure you want to delete this lead?")) {
      await deleteLead.mutateAsync(leadId);
      navigate("/leads");
    }
  };

  const scoreColor =
    lead.lead_score >= 80
      ? "text-green-600"
      : lead.lead_score >= 60
      ? "text-yellow-600"
      : "text-red-600";

  return (
    <div className="flex min-h-screen bg-surface">
      <Sidebar />
      <div className="flex-1 p-4 lg:p-10 space-y-6 max-w-full overflow-x-hidden">
        {/* Header */}
        <div className="flex justify-between items-start">
          <div>
            <div className="flex items-center gap-3 mb-2">
              <button
                onClick={() => navigate("/leads")}
                className="text-ink/60 hover:text-ink"
              >
                ← Back
              </button>
              <h1 className="text-3xl font-semibold text-ink">{lead.name}</h1>
            </div>
            <p className="text-ink/70">{lead.email}</p>
          </div>
          <div className="flex gap-2">
            <Button variant="secondary" onClick={handleDelete}>
              Delete Lead
            </Button>
          </div>
        </div>

        {/* Main Content Grid */}
        <div className="grid lg:grid-cols-3 gap-6">
          {/* Left Column - Lead Details */}
          <div className="lg:col-span-2 space-y-6">
            {/* Basic Information */}
            <div className="bg-white/90 backdrop-blur rounded-2xl shadow-card border border-brand/15 p-6">
              <h2 className="text-xl font-semibold text-ink mb-4">
                Lead Information
              </h2>
              <div className="grid md:grid-cols-2 gap-4">
                <div>
                  <label className="text-sm font-medium text-ink/60">
                    Name
                  </label>
                  <p className="text-ink mt-1">{lead.name}</p>
                </div>
                <div>
                  <label className="text-sm font-medium text-ink/60">
                    Email
                  </label>
                  <p className="text-ink mt-1">{lead.email}</p>
                </div>
                <div>
                  <label className="text-sm font-medium text-ink/60">
                    Phone
                  </label>
                  <p className="text-ink mt-1">{lead.phone}</p>
                </div>
                <div>
                  <label className="text-sm font-medium text-ink/60">
                    Source
                  </label>
                  <p className="text-ink mt-1 capitalize">
                    {lead.source.replace("_", " ")}
                  </p>
                </div>
                <div>
                  <label className="text-sm font-medium text-ink/60">
                    Company Size
                  </label>
                  <p className="text-ink mt-1">{lead.company_size || "N/A"}</p>
                </div>
                <div>
                  <label className="text-sm font-medium text-ink/60">
                    Lead Score
                  </label>
                  <p className={`text-2xl font-bold mt-1 ${scoreColor}`}>
                    {lead.lead_score}
                  </p>
                </div>
                <div>
                  <label className="text-sm font-medium text-ink/60">
                    Status
                  </label>
                  <select
                    value={lead.status}
                    onChange={(e) =>
                      handleStatusChange(e.target.value as LeadStatus)
                    }
                    className="mt-1 w-full px-3 py-2 border border-brand/30 rounded-lg focus:outline-none focus:ring-2 focus:ring-accent"
                  >
                    <option value="NEW">New</option>
                    <option value="CONTACTED">Contacted</option>
                    <option value="QUALIFIED">Qualified</option>
                    <option value="DEMO_BOOKED">Demo Booked</option>
                    <option value="PILOT">Pilot</option>
                    <option value="CONVERTED">Converted</option>
                    <option value="LOST">Lost</option>
                  </select>
                </div>
                <div>
                  <label className="text-sm font-medium text-ink/60">
                    Assigned To
                  </label>
                  <select
                    value={lead.assigned_to || ""}
                    onChange={(e) =>
                      handleAssignmentChange(
                        e.target.value ? parseInt(e.target.value) : null
                      )
                    }
                    className="mt-1 w-full px-3 py-2 border border-brand/30 rounded-lg focus:outline-none focus:ring-2 focus:ring-accent"
                  >
                    <option value="">Unassigned</option>
                    {users.map((user) => (
                      <option key={user.id} value={user.id}>
                        {user.name}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="md:col-span-2">
                  <label className="text-sm font-medium text-ink/60">
                    Created
                  </label>
                  <p className="text-ink mt-1">
                    {new Date(lead.created_at).toLocaleString()}
                  </p>
                </div>
              </div>
            </div>

            {/* Activity Timeline */}
            <div className="bg-white/90 backdrop-blur rounded-2xl shadow-card border border-brand/15 p-6">
              {activitiesLoading ? (
                <p className="text-ink/60">Loading activities...</p>
              ) : (
                <ActivityTimeline leadId={leadId} activities={activities} />
              )}
            </div>
          </div>

          {/* Right Column - AI Insights */}
          <div>
            <AIInsightsPanel leadId={leadId} leadName={lead.name} />
          </div>
        </div>
      </div>
    </div>
  );
};
