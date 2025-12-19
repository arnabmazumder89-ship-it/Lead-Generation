import React, { useState } from "react";
import { Activity, ActivityType } from "../types/Activity";
import { Button } from "./Button";
import { useCreateActivity } from "../hooks/useActivityQuery";

interface ActivityTimelineProps {
  leadId: number;
  activities: Activity[];
}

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

  const handleAddNote = async () => {
    if (!noteContent.trim()) return;

    await createActivity.mutateAsync({
      lead_id: leadId,
      activity_type: activityType,
      content: noteContent,
    });

    setNoteContent("");
    setShowAddNote(false);
  };

  const getActivityIcon = (type: ActivityType) => {
    switch (type) {
      case ActivityType.NOTE:
        return "📝";
      case ActivityType.EMAIL:
        return "📧";
      case ActivityType.CALL:
        return "📞";
      case ActivityType.MEETING:
        return "🤝";
      case ActivityType.STATUS_CHANGE:
        return "🔄";
      case ActivityType.ASSIGNMENT:
        return "👤";
      default:
        return "📌";
    }
  };

  const formatDate = (dateString: string) => {
    const date = new Date(dateString);
    const now = new Date();
    const diffMs = now.getTime() - date.getTime();
    const diffMins = Math.floor(diffMs / 60000);
    const diffHours = Math.floor(diffMins / 60);
    const diffDays = Math.floor(diffHours / 24);

    if (diffMins < 1) return "Just now";
    if (diffMins < 60) return `${diffMins}m ago`;
    if (diffHours < 24) return `${diffHours}h ago`;
    if (diffDays < 7) return `${diffDays}d ago`;
    return date.toLocaleDateString();
  };

  return (
    <div className="space-y-4">
      <div className="flex justify-between items-center">
        <h3 className="text-lg font-semibold text-ink">Activity Timeline</h3>
        <Button
          variant="secondary"
          onClick={() => setShowAddNote(!showAddNote)}
        >
          + Add Note
        </Button>
      </div>

      {showAddNote && (
        <div className="bg-brand-softer/30 border border-brand/20 rounded-xl p-4 space-y-3">
          <select
            value={activityType}
            onChange={(e) => setActivityType(e.target.value as ActivityType)}
            className="w-full px-4 py-2 border border-brand/30 rounded-lg focus:outline-none focus:ring-2 focus:ring-accent"
          >
            <option value={ActivityType.NOTE}>Note</option>
            <option value={ActivityType.EMAIL}>Email</option>
            <option value={ActivityType.CALL}>Call</option>
            <option value={ActivityType.MEETING}>Meeting</option>
          </select>
          <textarea
            value={noteContent}
            onChange={(e) => setNoteContent(e.target.value)}
            placeholder="Enter activity details..."
            className="w-full px-4 py-3 border border-brand/30 rounded-lg focus:outline-none focus:ring-2 focus:ring-accent min-h-[100px]"
          />
          <div className="flex gap-2">
            <Button onClick={handleAddNote} disabled={createActivity.isPending}>
              {createActivity.isPending ? "Saving..." : "Save"}
            </Button>
            <Button variant="secondary" onClick={() => setShowAddNote(false)}>
              Cancel
            </Button>
          </div>
        </div>
      )}

      <div className="space-y-3">
        {activities.length === 0 ? (
          <p className="text-ink/60 text-center py-8">No activities yet</p>
        ) : (
          activities.map((activity) => (
            <div
              key={activity.id}
              className="bg-white/70 border border-brand/15 rounded-lg p-4 hover:shadow-md transition-shadow"
            >
              <div className="flex gap-3">
                <div className="text-2xl">
                  {getActivityIcon(activity.activity_type)}
                </div>
                <div className="flex-1">
                  <div className="flex justify-between items-start mb-1">
                    <div className="flex items-center gap-2">
                      <span className="font-medium text-ink">
                        {activity.user?.name || "System"}
                      </span>
                      <span className="text-xs px-2 py-0.5 bg-brand/20 text-ink/70 rounded">
                        {activity.activity_type.toLowerCase()}
                      </span>
                    </div>
                    <span className="text-xs text-ink/60">
                      {formatDate(activity.created_at)}
                    </span>
                  </div>
                  <p className="text-ink/80 whitespace-pre-wrap">
                    {activity.content}
                  </p>
                </div>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
};
