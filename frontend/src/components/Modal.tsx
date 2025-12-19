import React from "react";

interface ModalProps {
  isOpen: boolean;
  onClose: () => void;
  title: string;
  children: React.ReactNode;
  size?: "sm" | "md" | "lg" | "xl" | "full";
  height?: "short" | "default" | "tall";
}

export const Modal: React.FC<ModalProps> = ({
  isOpen,
  onClose,
  title,
  children,
  size = "md",
  height = "default",
}) => {
  if (!isOpen) {
    return null;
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

  return (
    <div className="fixed inset-0 z-[120] overflow-y-auto">
      <div
        className="fixed inset-0 bg-ink/60 backdrop-blur"
        onClick={onClose}
        role="presentation"
      />
      <div className="flex min-h-full items-start sm:items-center justify-center p-4 sm:p-6">
        <div
          className={`relative z-[130] bg-white/95 backdrop-blur rounded-2xl shadow-card ${sizeClasses[size]} ${heightClasses[height]} w-full flex flex-col border border-brand/20`}
        >
          <div className="flex-shrink-0 flex justify-between items-center p-4 sm:p-6 sm:pb-4 pb-3 border-b">
            <h2 className="text-xl font-semibold text-ink">{title}</h2>
            <button
              onClick={onClose}
              className="text-ink/40 hover:text-ink/80 transition text-2xl leading-none -mt-1"
              aria-label="Close modal"
            >
              ×
            </button>
          </div>
          <div className="flex-1 overflow-y-auto p-4 sm:p-6 sm:pt-4 pt-3 pb-6 sm:pb-7">
            {children}
          </div>
        </div>
      </div>
    </div>
  );
};
