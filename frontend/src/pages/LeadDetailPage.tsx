import React, { useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { PageState } from "../components/AppShell";
import { getErrorMessage } from "../services/errors";
import { Button } from "../components/Button";
import { Icon } from "../components/Icon";
import { TierMeter, scoreToTier, TIER_INFO } from "../components/TierMeter";
import { ScoreBreakdownPanel } from "../components/ScoreBreakdownPanel";
import { FreshnessBadge } from "../components/FreshnessBadge";
import { ActivityTimeline } from "../components/ActivityTimeline";
import { AIInsightsPanel } from "../components/AIInsightsPanel";
import { useLead, useUpdateLead, useDeleteLead } from "../hooks/useLeadsQuery";
import { useLeadActivities } from "../hooks/useActivityQuery";
import { useUsers } from "../hooks/useUserQuery";
import { LeadStatus } from "../types/Lead";

const STATUSES: { value: LeadStatus; label: string }[] = [
  { value: "NEW", label: "New" },
  { value: "CONTACTED", label: "Contacted" },
  { value: "QUALIFIED", label: "Qualified" },
  { value: "DEMO_BOOKED", label: "Demo booked" },
  { value: "PILOT", label: "Pilot" },
  { value: "CONVERTED", label: "Converted" },
  { value: "LOST", label: "Lost" },
];

// A read-only detail cell: mono label over the value, so the record scans
// like a spec sheet rather than a paragraph.
const Field: React.FC<{
  label: string;
  children: React.ReactNode;
  className?: string;
}> = ({ label, children, className = "" }) => (
  <div className={className}>
    <p className="eyebrow">{label}</p>
    <div className="mt-1.5 text-sm text-ink">{children}</div>
  </div>
);

export const LeadDetailPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const leadId = parseInt(id || "0");

  // Fetch the one lead by id. Scanning the first page of useLeads() meant a
  // hard refresh flashed "No lead with that ID" before the list arrived, and
  // any lead past the 100-row page was permanently unreachable.
  const { data: lead, isLoading, isError } = useLead(leadId);
  const { data: activities = [], isLoading: activitiesLoading } =
    useLeadActivities(leadId);
  const { data: users = [] } = useUsers();
  const updateLead = useUpdateLead();
  const deleteLead = useDeleteLead();
  const [actionError, setActionError] = useState<string | null>(null);

  if (isLoading) {
    return (
      <PageState>
        <span className="h-6 w-6 animate-spin rounded-full border-2 border-line border-t-signal" />
        <span className="font-mono text-xs uppercase tracking-widest">
          Loading lead…
        </span>
      </PageState>
    );
  }

  if (isError || !lead) {
    return (
      <PageState>
        <div className="max-w-sm text-center">
          <Icon name="search" size={26} className="mx-auto text-haze" />
          <h2 className="mt-3 font-display text-2xl font-semibold text-ink">
            No lead with that ID
          </h2>
          <p className="mt-1 text-sm text-haze">
            It may have been deleted, or the link is out of date.
          </p>
          <div className="mt-5 flex justify-center">
            <Button onClick={() => navigate("/leads")}>Back to leads</Button>
          </div>
        </div>
      </PageState>
    );
  }

  const handleStatusChange = async (status: LeadStatus) => {
    setActionError(null);
    try {
      await updateLead.mutateAsync({ id: leadId, data: { status } });
    } catch (err) {
      setActionError(getErrorMessage(err, "Couldn't update the status."));
    }
  };

  const handleAssignmentChange = async (assignedTo: number | null) => {
    setActionError(null);
    try {
      // null, not undefined: JSON.stringify drops undefined keys, so the PUT
      // body omitted the field entirely and the lead could never be unassigned.
      await updateLead.mutateAsync({
        id: leadId,
        data: { assigned_to: assignedTo },
      });
    } catch (err) {
      setActionError(getErrorMessage(err, "Couldn't change the assignee."));
    }
  };

  const handleDelete = async () => {
    if (!confirm(`Delete ${lead.name}? This can't be undone.`)) return;
    setActionError(null);
    try {
      await deleteLead.mutateAsync(leadId);
      navigate("/leads");
    } catch (err) {
      setActionError(getErrorMessage(err, "Couldn't delete the lead."));
    }
  };

  const tier = scoreToTier(lead.lead_score);

  return (
    <>
      {actionError && (
        <div
          role="alert"
          className="mb-5 flex items-start gap-2 rounded-lg border border-signal/30 bg-signal/5 px-4 py-3 text-sm text-signal-deep"
        >
          <Icon name="alert" size={15} className="mt-0.5 shrink-0" />
          <span>{actionError}</span>
        </div>
      )}

      {/* Header */}
      <header className="flex flex-wrap items-start justify-between gap-4">
        <div className="min-w-0">
          <button
            onClick={() => navigate("/leads")}
            className="inline-flex items-center gap-1.5 font-mono text-[11px] uppercase tracking-widest text-haze transition hover:text-signal-deep"
          >
            <Icon name="chevron-left" size={13} />
            All leads
          </button>
          <h1 className="mt-2 truncate font-display text-3xl font-semibold tracking-tight text-ink">
            {lead.name}
          </h1>
          <div className="mt-2 flex flex-wrap items-center gap-3">
            <p className="font-mono text-sm text-haze">{lead.email}</p>
            <FreshnessBadge createdAt={lead.created_at} source={lead.source} />
          </div>
        </div>
        <Button variant="danger" onClick={handleDelete}>
          Delete lead
        </Button>
      </header>

      <div className="mt-8 grid gap-6 lg:grid-cols-3">
        <div className="space-y-6 lg:col-span-2">
          {/* Signal strength — the one loud moment on this screen. */}
          <section className="animate-rise-in overflow-hidden rounded-xl border border-line bg-card shadow-soft">
            <div className="flex flex-wrap items-center justify-between gap-4 px-6 py-5">
              <div>
                <p className="eyebrow">Signal strength</p>
                <div className="mt-2 flex items-baseline gap-3">
                  <span
                    className="font-display text-5xl font-semibold tnum"
                    style={{ color: TIER_INFO[tier].color }}
                  >
                    {lead.lead_score}
                  </span>
                  <span className="font-mono text-xs uppercase tracking-widest text-haze">
                    / 100 · {TIER_INFO[tier].label}
                  </span>
                </div>
              </div>
              <TierMeter tier={tier} size="md" animate />
            </div>
            <div className="h-1.5 w-full bg-brand-softer">
              <div
                className="h-full transition-all duration-700"
                style={{
                  width: `${Math.min(100, Math.max(0, lead.lead_score))}%`,
                  background: TIER_INFO[tier].color,
                }}
              />
            </div>
          </section>

          {/* Why this score — the transparent breakdown behind the number. */}
          {lead.score_breakdown && (
            <ScoreBreakdownPanel breakdown={lead.score_breakdown} />
          )}

          {/* Record */}
          <section className="animate-rise-in rounded-xl border border-line bg-card p-6 shadow-soft">
            <h2 className="font-display text-lg font-semibold text-ink">
              Lead record
            </h2>

            <div className="mt-5 grid gap-5 md:grid-cols-2">
              <Field label="Phone">
                {lead.phone || <span className="text-haze">Not provided</span>}
              </Field>
              <Field label="Source">
                <span className="capitalize">
                  {lead.source.replace(/_/g, " ")}
                </span>
              </Field>
              <Field label="Company size">
                {lead.company_size || (
                  <span className="text-haze">Unknown</span>
                )}
              </Field>
              <Field label="Created">
                {new Date(lead.created_at).toLocaleString()}
              </Field>

              <div>
                <label className="field-label" htmlFor="lead-status">
                  Status
                </label>
                <select
                  id="lead-status"
                  value={lead.status}
                  onChange={(e) =>
                    handleStatusChange(e.target.value as LeadStatus)
                  }
                  disabled={updateLead.isPending}
                  className="field-input"
                >
                  {STATUSES.map((s) => (
                    <option key={s.value} value={s.value}>
                      {s.label}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="field-label" htmlFor="lead-owner">
                  Assigned to
                </label>
                <select
                  id="lead-owner"
                  value={lead.assigned_to || ""}
                  onChange={(e) =>
                    handleAssignmentChange(
                      e.target.value ? parseInt(e.target.value) : null
                    )
                  }
                  disabled={updateLead.isPending}
                  className="field-input"
                >
                  <option value="">Unassigned</option>
                  {users.map((user) => (
                    <option key={user.id} value={user.id}>
                      {user.name}
                    </option>
                  ))}
                </select>
              </div>
            </div>
          </section>

          {/* Activity */}
          <section className="animate-rise-in rounded-xl border border-line bg-card p-6 shadow-soft">
            {activitiesLoading ? (
              <div className="flex items-center gap-3 text-haze">
                <span className="h-4 w-4 animate-spin rounded-full border-2 border-line border-t-signal" />
                <span className="font-mono text-xs uppercase tracking-widest">
                  Loading activity…
                </span>
              </div>
            ) : (
              <ActivityTimeline leadId={leadId} activities={activities} />
            )}
          </section>
        </div>

        <div className="animate-rise-in">
          <AIInsightsPanel leadId={leadId} leadName={lead.name} />
        </div>
      </div>
    </>
  );
};
