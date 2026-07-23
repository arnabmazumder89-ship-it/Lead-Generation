import React from "react";
import { Icon } from "./Icon";

/**
 * The product lockup: tier-meter mark + name + descriptor.
 *
 * One definition, used by the sidebar and every marketing header, so the
 * identity can't drift between them.
 *
 * The mark is the same ascending-bars glyph as the lead tier meter — the
 * product's whole thesis is that leads arrive unsorted and leave ranked, so
 * the logo is the ranking. The descriptor says what the name doesn't:
 * "Leadgen" already carries "lead", so repeating it would waste the line.
 */
export const Wordmark: React.FC<{
  size?: "sm" | "md";
  className?: string;
}> = ({ size = "md", className = "" }) => {
  const sm = size === "sm";

  return (
    <span className={`flex items-center gap-2.5 ${className}`}>
      <span
        className={`flex shrink-0 items-center justify-center rounded-md bg-signal text-white ${
          sm ? "h-8 w-8" : "h-9 w-9"
        }`}
      >
        <Icon name="signal" size={sm ? 18 : 20} strokeWidth={2} />
      </span>
      <span className="min-w-0 leading-tight text-white">
        <span
          className={`block truncate font-display font-semibold tracking-tight ${
            sm ? "text-[15px]" : "text-base"
          }`}
        >
          Leadgen
        </span>
        <span className="block truncate font-mono text-[10px] uppercase tracking-widest text-white/40">
          Ranked pipeline
        </span>
      </span>
    </span>
  );
};
