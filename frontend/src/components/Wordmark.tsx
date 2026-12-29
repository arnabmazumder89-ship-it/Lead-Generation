import React from "react";
import { Icon } from "./Icon";

/** The product lockup: mark, name and descriptor. */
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
        <Icon name="target" size={sm ? 18 : 20} strokeWidth={2} />
      </span>
      <span className="min-w-0 leading-tight text-white">
        <span
          className={`block truncate font-display font-semibold tracking-tight ${
            sm ? "text-[15px]" : "text-base"
          }`}
        >
          Startup Radar
        </span>
        <span className="block truncate font-mono text-[10px] uppercase tracking-widest text-white/60">
          Personal, local
        </span>
      </span>
    </span>
  );
};
