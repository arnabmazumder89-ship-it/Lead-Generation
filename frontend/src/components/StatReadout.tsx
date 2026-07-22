import React from "react";
import { Icon, IconName } from "./Icon";

interface StatReadoutProps {
  label: string;
  value: React.ReactNode;
  icon?: IconName;
  hint?: string;
  accent?: "ink" | "signal" | "moss";
  delay?: number;
  children?: React.ReactNode; // e.g. a TierMeter or sparkline
}

const accentText: Record<NonNullable<StatReadoutProps["accent"]>, string> = {
  ink: "text-ink",
  signal: "text-signal",
  moss: "text-moss",
};

// A metric rendered as an instrument readout: mono value, uppercase mono label.
export const StatReadout: React.FC<StatReadoutProps> = ({
  label,
  value,
  icon,
  hint,
  accent = "ink",
  delay = 0,
  children,
}) => (
  <div
    className="group relative rounded-xl border border-line bg-card p-5 shadow-soft transition-all duration-300 hover:-translate-y-0.5 hover:shadow-card animate-rise-in"
    style={{ animationDelay: `${delay}ms` }}
  >
    <div className="flex items-start justify-between">
      <span className="font-mono text-[11px] font-semibold uppercase tracking-widest text-haze">
        {label}
      </span>
      {icon && (
        <span className="text-haze transition-colors group-hover:text-signal">
          <Icon name={icon} size={16} />
        </span>
      )}
    </div>
    <div
      className={`mt-3 font-display text-4xl font-semibold tnum ${accentText[accent]}`}
    >
      {value}
    </div>
    {(hint || children) && (
      <div className="mt-3 flex items-center justify-between gap-2">
        {hint && (
          <span className="font-mono text-[11px] uppercase tracking-wider text-haze">
            {hint}
          </span>
        )}
        {children}
      </div>
    )}
  </div>
);
