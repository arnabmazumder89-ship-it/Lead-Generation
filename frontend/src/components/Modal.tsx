import React, { useEffect, useRef } from "react";
import { Icon } from "./Icon";

const FOCUSABLE =
  'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])';

interface ModalProps {
  isOpen: boolean;
  onClose: () => void;
  title: string;
  eyebrow?: string;
  children: React.ReactNode;
  size?: "sm" | "md" | "lg" | "xl" | "full";
  height?: "short" | "default" | "tall";
}

const sizeClasses = {
  sm: "max-w-lg",
  md: "max-w-2xl",
  lg: "max-w-4xl",
  xl: "max-w-6xl",
  full: "max-w-7xl",
} as const;

const heightClasses = {
  short: "max-h-[72vh] sm:max-h-[70vh]",
  default: "max-h-[82vh] sm:max-h-[78vh]",
  tall: "max-h-[90vh] sm:max-h-[86vh]",
} as const;

export const Modal: React.FC<ModalProps> = ({
  isOpen,
  onClose,
  title,
  eyebrow,
  children,
  size = "md",
  height = "default",
}) => {
  const dialogRef = useRef<HTMLDivElement>(null);
  const titleId = React.useId();

  // Esc closes, Tab stays inside, and focus returns where it came from.
  //
  // The focus trap is what actually keeps the page behind still: `aria-modal`
  // promises the rest of the page is inert, and without moving focus in, keys
  // like PageDown and Space still scrolled whatever had focus underneath.
  // `overscroll-contain` on the overlay covers the wheel/touch equivalent —
  // the old `document.body` lock does nothing on signed-in pages, where
  // AppShell's <main> is the scroll container rather than the document.
  useEffect(() => {
    if (!isOpen) return;

    const previouslyFocused = document.activeElement as HTMLElement | null;
    const previousOverflow = document.body.style.overflow;

    // Focus the dialog itself, so a screen reader announces the title before
    // landing the user on whatever control happens to be first.
    dialogRef.current?.focus();

    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        onClose();
        return;
      }
      if (e.key !== "Tab") return;

      const focusable = Array.from(
        dialogRef.current?.querySelectorAll<HTMLElement>(FOCUSABLE) ?? []
      ).filter((el) => el.offsetParent !== null);
      if (focusable.length === 0) {
        e.preventDefault();
        return;
      }

      const first = focusable[0];
      const last = focusable[focusable.length - 1];
      const active = document.activeElement;

      if (e.shiftKey && (active === first || active === dialogRef.current)) {
        e.preventDefault();
        last.focus();
      } else if (!e.shiftKey && active === last) {
        e.preventDefault();
        first.focus();
      }
    };

    document.addEventListener("keydown", onKeyDown);
    document.body.style.overflow = "hidden";

    return () => {
      document.removeEventListener("keydown", onKeyDown);
      document.body.style.overflow = previousOverflow;
      previouslyFocused?.focus?.();
    };
  }, [isOpen, onClose]);

  if (!isOpen) {
    return null;
  }

  return (
    <div className="fixed inset-0 z-[120] overflow-y-auto overscroll-contain">
      <div
        className="fixed inset-0 bg-chrome/70 backdrop-blur-sm"
        onClick={onClose}
        role="presentation"
      />
      <div className="flex min-h-full items-start justify-center p-4 sm:items-center sm:p-6">
        <div
          ref={dialogRef}
          role="dialog"
          aria-modal="true"
          aria-labelledby={titleId}
          tabIndex={-1}
          className={`relative z-[130] flex w-full flex-col overflow-hidden rounded-2xl border border-line bg-card shadow-chrome animate-rise-in focus:outline-none ${sizeClasses[size]} ${heightClasses[height]}`}
        >
          {/* Vermilion hairline: the dialog reads as the active surface. */}
          <span className="absolute inset-x-0 top-0 h-0.5 bg-signal" />

          <div className="flex flex-shrink-0 items-start justify-between gap-4 border-b border-line px-5 py-4 sm:px-6 sm:py-5">
            <div className="min-w-0">
              {eyebrow && <p className="eyebrow">{eyebrow}</p>}
              <h2
                id={titleId}
                className="font-display text-xl font-semibold tracking-tight text-ink"
              >
                {title}
              </h2>
            </div>
            <button
              onClick={onClose}
              className="-mr-1 flex h-8 w-8 shrink-0 items-center justify-center rounded-lg text-haze transition hover:bg-brand-softer/70 hover:text-ink"
              aria-label="Close"
            >
              <Icon name="close" size={16} strokeWidth={2} />
            </button>
          </div>

          <div className="flex-1 overflow-y-auto overscroll-contain px-5 py-5 sm:px-6 sm:py-6">
            {children}
          </div>
        </div>
      </div>
    </div>
  );
};
