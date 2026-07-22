import React from "react";

// The signature device of the "Signal" system: a three-bar strength meter
// that reads a lead's quality as A / B / C. Today it derives from lead_score;
// when the backend lead-discovery redesign lands, pass `tier` directly.
export type Tier = "A" | "B" | "C";

export const scoreToTier = (score: number): Tier => {
  if (score >= 80) return "A";
  if (score >= 60) return "B";
  return "C";
};

interface TierInfo {
  label: string;
  bars: number;
  color: string;
  chipBg: string;
  chipText: string;
}

export const TIER_INFO: Record<Tier, TierInfo> = {
  A: {
    label: "hot",
    bars: 3,
    color: "#EC5B29",
    chipBg: "rgba(236,91,41,0.12)",
    chipText: "#C8461C",
  },
  B: {
    label: "warm",
    bars: 2,
    color: "#4C7A5B",
    chipBg: "rgba(76,122,91,0.14)",
    chipText: "#3C6249",
  },
  C: {
    label: "cold",
    bars: 1,
    color: "#9AA39D",
    chipBg: "rgba(138,150,145,0.16)",
    chipText: "#6C756F",
  },
};

interface TierMeterProps {
  score?: number;
  tier?: Tier;
  showLabel?: boolean;
  size?: "sm" | "md";
  animate?: boolean;
  className?: string;
}

export const TierMeter: React.FC<TierMeterProps> = ({
  score,
  tier,
  showLabel = true,
  size = "sm",
  animate = false,
  className = "",
}) => {
  const resolved: Tier = tier ?? scoreToTier(score ?? 0);
  const info = TIER_INFO[resolved];
  const barW = size === "md" ? 5 : 4;
  const heights = size === "md" ? [10, 15, 20] : [8, 12, 16];

  return (
    <span className={`inline-flex items-center gap-2 ${className}`}>
      <span
        className="inline-flex items-end gap-[3px]"
        style={{ height: heights[2] }}
        role="img"
        aria-label={`Tier ${resolved} — ${info.label}`}
      >
        {[0, 1, 2].map((i) => {
          const filled = i < info.bars;
          return (
            <span
              key={i}
              className={animate ? "animate-meter-grow" : ""}
              style={{
                width: barW,
                height: heights[i],
                borderRadius: 2,
                transformOrigin: "bottom",
                animationDelay: animate ? `${i * 80}ms` : undefined,
                background: filled ? info.color : "rgba(23,32,27,0.10)",
              }}
            />
          );
        })}
      </span>
      {showLabel && (
        <span
          className="font-mono text-[11px] font-semibold uppercase tracking-widest px-1.5 py-0.5 rounded"
          style={{ background: info.chipBg, color: info.chipText }}
        >
          {resolved}
        </span>
      )}
    </span>
  );
};
