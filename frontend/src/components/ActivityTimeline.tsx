import React, { useState } from "react";
import { Activity, ActivityType } from "../types/Activity";
import { Button } from "./Button";
import { Icon, IconName } from "./Icon";
import { getErrorMessage } from "../services/errors";
import { useCreateActivity } from "../hooks/useActivityQuery";

interface ActivityTimelineProps {
  leadId: number;
  activities: Activity[];
}

// Human-logged contact is vermilion; system-generated events stay quiet, so
// the rail shows at a glance where someone actually touched the lead.
const ACTIVITY_META: Record<string, { icon: IconName; system?: boolean }> = {
  [ActivityType.NOTE]: { icon: "note" },
  [ActivityType.EMAIL]: { icon: "campaigns" },
  [ActivityType.CALL]: { icon: "phone" },
  [ActivityType.MEETING]: { icon: "handshake" },
  [ActivityType.STATUS_CHANGE]: { icon: "refresh", system: true },
  [ActivityType.ASSIGNMENT]: { icon: "user", system: true },
};

const metaFor = (type: ActivityType) =>
  ACTIVITY_META[type] ?? { icon: "note" as IconName };

const formatDate = (dateString: string) => {
  const date = new Date(dateString);
  const diffMins = Math.floor((Date.now() - date.getTime()) / 60000);
  const diffHours = Math.floor(diffMins / 60);
  const diffDays = Math.floor(diffHours / 24);

  if (diffMins < 1) return "Just now";
  if (diffMins < 60) return `${diffMins}m ago`;
  if (diffHours < 24) return `${diffHours}h ago`;
  if (diffDays < 7) return `${diffDays}d ago`;
  return date.toLocaleDateString();
};

export const ActivityTimeline: React.FC<ActivityTimelineProps> = ({
  leadId,
  activities,
}) => {
  const [showAddNote, setShowAddNote] = useState(false);
  const [noteContent, setNoteContent] = useState("");
  const [activityType, setActivityType] = useState<ActivityType>(
    ActivityType.NOTE
  );
  const createActivity = useCreateActivity();
  const [error, setError] = useState<string | null>(null);

  const handleAddNote = async () => {
    if (!noteContent.trim()) return;
    setError(null);

    try {
      await createActivity.mutateAsync({
        lead_id: leadId,
        activity_type: activityType,
        content: noteContent,
      });
      setNoteContent("");
      setShowAddNote(false);
    } catch (err) {
      // Without this the rejection went nowhere and the panel just stayed open.
      setError(getErrorMessage(err, "Couldn't save that. Try again."));
    }
  };

  return (
    <div>
      <div className="flex items-center justify-between gap-4">
        <div>
          <h2 className="font-display text-lg font-semibold text-ink">
            Activity
          </h2>
          <p className="eyebrow mt-0.5">
            {activities.length} {activities.length === 1 ? "entry" : "entries"}
          </p>
        </div>
        <Button variant="secondary" onClick={() => setShowAddNote(!showAddNote)}>
          <Icon name={showAddNote ? "close" : "plus"} size={15} />
          {showAddNote ? "Cancel" : "Log activity"}
        </Button>
      </div>

      {showAddNote && (
        <div className="mt-5 animate-rise-in space-y-4 rounded-lg border border-line bg-brand-softer/30 p-4">
          <div>
            <label className="field-label" htmlFor="activity-type">
              Type
            </label>
            <select
              id="activity-type"
              value={activityType}
              onChange={(e) => setActivityType(e.target.value as ActivityType)}
              className="field-input bg-card"
            >
              <option value={ActivityType.NOTE}>Note</option>
              <option value={ActivityType.EMAIL}>Email</option>
              <option value={ActivityType.CALL}>Call</option>
              <option value={ActivityType.MEETING}>Meeting</option>
            </select>
          </div>
          <div>
            <label className="field-label" htmlFor="activity-content">
              What happened
            </label>
            <textarea
              id="activity-content"
              value={noteContent}
              onChange={(e) => setNoteContent(e.target.value)}
              placeholder="Left a voicemail about the pilot timeline…"
              className="field-input min-h-[100px] bg-card"
            />
          </div>
          {error && (
            <div
              role="alert"
              className="flex items-start gap-2 rounded-lg border border-signal/30 bg-signal/5 px-4 py-3 text-sm text-signal-deep"
            >
              <Icon name="alert" size={15} className="mt-0.5 shrink-0" />
              <span>{error}</span>
            </div>
          )}
          <div className="flex gap-3">
            <Button
              onClick={handleAddNote}
              disabled={createActivity.isPending || !noteContent.trim()}
            >
              {createActivity.isPending ? "Saving…" : "Save entry"}
            </Button>
          </div>
        </div>
      )}

      {activities.length === 0 ? (
        <div className="flex flex-col items-center gap-2 py-12 text-center">
          <Icon name="note" size={24} className="text-haze" />
          <p className="text-sm font-medium text-ink">Nothing logged yet</p>
          <p className="max-w-xs text-sm text-haze">
            Log a call, email, or note to start the history on this lead.
          </p>
        </div>
      ) : (
        // Vertical rail: the order is the record, so it reads as one thread.
        <ol className="relative mt-6 space-y-5 before:absolute before:bottom-2 before:left-[15px] before:top-2 before:w-px before:bg-line">
          {activities.map((activity) => {
            const meta = metaFor(activity.activity_type);
            return (
              <li key={activity.id} className="relative flex gap-4">
                <span
                  className={`relative z-10 flex h-8 w-8 shrink-0 items-center justify-center rounded-full border ${
                    meta.system
                      ? "border-line bg-canvas text-haze"
                      : "border-signal/30 bg-signal/10 text-signal-deep"
                  }`}
                >
                  <Icon name={meta.icon} size={15} />
                </span>
                <div className="min-w-0 flex-1 pb-1">
                  <div className="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1">
                    <span className="flex items-baseline gap-2">
                      <span className="text-sm font-semibold text-ink">
                        {activity.user?.name || "System"}
                      </span>
                      <span className="eyebrow">
                        {activity.activity_type.toLowerCase().replace("_", " ")}
                      </span>
                    </span>
                    <span className="font-mono text-[11px] tnum text-haze">
                      {formatDate(activity.created_at)}
                    </span>
                  </div>
                  <p className="mt-1 whitespace-pre-wrap text-sm text-ink-soft">
                    {activity.content}
                  </p>
                </div>
              </li>
            );
          })}
        </ol>
      )}
    </div>
  );
};
