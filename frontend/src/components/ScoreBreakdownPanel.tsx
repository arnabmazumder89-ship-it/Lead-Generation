import React from "react";
import { Icon } from "./Icon";
import { ScoreBreakdown } from "../types/Lead";

// Renders the "why is this a good lead" explanation behind the score — the
// pillar-5 differentiator. Every point in lead_score is attributed here to a
// named signal on one of three axes, so the number is never a black box.

const AXES: { key: "reachability" | "fit" | "intent"; label: string; max: number; hint: string }[] = [
  { key: "reachability", label: "Reachability", max: 40, hint: "Can outreach actually land?" },
  { key: "fit", label: "Fit", max: 30, hint: "Is this the kind of business we target?" },
  { key: "intent", label: "Intent", max: 30, hint: "Is it active and worth pursuing?" },
];

const AxisBar: React.FC<{ label: string; value: number; max: number; hint: string }> = ({
  label,
  value,
  max,
  hint,
}) => {
  const pct = Math.round((value / max) * 100);
  return (
    <div>
      <div className="flex items-baseline justify-between">
        <span className="font-mono text-[11px] font-semibold uppercase tracking-wider text-ink-soft">
          {label}
        </span>
        <span className="font-mono text-[11px] tnum text-haze">
          {value}/{max}
        </span>
      </div>
      <div className="mt-1.5 h-2 w-full overflow-hidden rounded-full bg-brand-softer">
        <div
          className="h-full rounded-full bg-signal transition-all duration-700"
          style={{ width: `${pct}%` }}
        />
      </div>
      <p className="mt-1 text-[11px] text-haze">{hint}</p>
    </div>
  );
};

export const ScoreBreakdownPanel: React.FC<{ breakdown: ScoreBreakdown }> = ({ breakdown }) => (
  <section className="animate-rise-in rounded-xl border border-line bg-card p-6 shadow-soft">
    <div className="flex items-center justify-between gap-3">
      <h2 className="font-display text-lg font-semibold text-ink">Why this score</h2>
      <span className="font-mono text-[11px] uppercase tracking-widest text-haze">
        Transparent scoring
      </span>
    </div>

    <p className="mt-2 text-sm text-ink-soft">{breakdown.summary}</p>

    <div className="mt-5 grid gap-4 sm:grid-cols-3">
      {AXES.map((axis) => (
        <AxisBar
          key={axis.key}
          label={axis.label}
          value={breakdown[axis.key]}
          max={axis.max}
          hint={axis.hint}
        />
      ))}
    </div>

    <ul className="mt-5 space-y-1.5 border-t border-line pt-4">
      {breakdown.reasons.map((reason) => (
        <li
          key={`${reason.axis}-${reason.label}`}
          className="flex items-center justify-between gap-3 text-sm"
        >
          <span className="flex items-center gap-2 text-ink-soft">
            {reason.good ? (
              <Icon name="check" size={13} className="shrink-0 text-moss" />
            ) : (
              <span className="inline-block h-[13px] w-[13px] shrink-0 text-center font-mono text-haze leading-[13px]">
                –
              </span>
            )}
            {reason.label}
          </span>
          <span
            className={`shrink-0 font-mono text-[11px] tnum ${
              reason.good ? "text-moss" : "text-haze"
            }`}
          >
            {/* Show the actual contribution, not the good/bad flag: a weak
                source still adds points to its axis, so printing "0" here would
                make the reason list fail to add up to the axis bars. */}
            {reason.points > 0 ? `+${reason.points}` : "0"}
          </span>
        </li>
      ))}
    </ul>
  </section>
);
