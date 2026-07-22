import React from "react";

interface ButtonProps {
  children: React.ReactNode;
  onClick?: () => void;
  type?: "button" | "submit" | "reset";
  variant?: "primary" | "secondary" | "ghost" | "danger";
  disabled?: boolean;
  className?: string;
}

// Signal-system button. Primary is the one vermilion moment on a screen;
// keep secondary/ghost quiet so the primary action stays legible.
export const Button: React.FC<ButtonProps> = ({
  children,
  onClick,
  type = "button",
  variant = "primary",
  disabled = false,
  className = "",
}) => {
  const baseStyles =
    "inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-lg text-sm font-semibold transition-all duration-200 disabled:opacity-50 disabled:cursor-not-allowed focus:outline-none focus-visible:ring-2 focus-visible:ring-offset-2 focus-visible:ring-signal focus-visible:ring-offset-canvas";

  const variantStyles: Record<NonNullable<ButtonProps["variant"]>, string> = {
    primary:
      "bg-signal text-white shadow-signal hover:bg-signal-deep active:translate-y-px",
    secondary:
      "bg-card text-ink border border-line hover:border-moss/50 hover:bg-brand-softer/60",
    ghost:
      "bg-transparent text-ink-soft hover:bg-brand-softer/60 hover:text-ink",
    danger:
      "bg-transparent text-signal-deep border border-signal/30 hover:bg-signal/10",
  };

  return (
    <button
      type={type}
      onClick={onClick}
      disabled={disabled}
      className={`${baseStyles} ${variantStyles[variant]} ${className}`}
    >
      {children}
    </button>
  );
};
