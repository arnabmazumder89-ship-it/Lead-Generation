import React from "react";
import { ApiError } from "../lib/api";

export const PageHeader: React.FC<{ title: string; children?: React.ReactNode; actions?: React.ReactNode }> = ({
  title,
  children,
  actions,
}) => (
  <header className="mb-6 flex flex-wrap items-end justify-between gap-4">
    <div>
      <h1 className="font-display text-3xl font-semibold tracking-tight text-ink">{title}</h1>
      {children && <p className="mt-1 max-w-2xl text-sm text-ink-soft">{children}</p>}
    </div>
    {actions && <div className="flex flex-wrap gap-2">{actions}</div>}
  </header>
);

export const Panel: React.FC<{ title: string; children: React.ReactNode; aside?: React.ReactNode }> = ({
  title,
  children,
  aside,
}) => (
  <section className="panel min-w-0">
    <div className="mb-3 flex items-center justify-between gap-3">
      <h2 className="font-display text-lg font-semibold text-ink">{title}</h2>
      {aside}
    </div>
    {children}
  </section>
);

const TONES = {
  good: "border-signal/30 bg-signal/10 text-signal-deep",
  warn: "border-amber-300 bg-amber-50 text-amber-900",
  bad: "border-red-200 bg-red-50 text-red-800",
  plain: "border-line bg-brand-softer text-ink-soft",
};

export const Badge: React.FC<{ tone?: keyof typeof TONES; children: React.ReactNode }> = ({ tone = "plain", children }) => (
  <span className={`inline-flex items-center whitespace-nowrap rounded-full border px-2.5 py-0.5 text-xs font-medium ${TONES[tone]}`}>
    {children}
  </span>
);

const LABELS: Record<string, [string, keyof typeof TONES]> = {
  confirmed_india: ["Open to India", "good"],
  confirmed_worldwide: ["Open worldwide", "good"],
  conditional: ["Conditions apply", "warn"],
  restricted: ["Not open to India", "bad"],
  "geo-unknown": ["Country unknown", "warn"],
  compatible: ["Fits your hours", "good"],
  incompatible: ["Too many hours", "bad"],
  "eng-unknown": ["Hours unknown", "warn"],
  not_reviewed: ["Not reviewed", "warn"],
  pending: ["Pending", "warn"],
  cleared: ["Cleared", "good"],
  blocked: ["Blocked", "bad"],
  expired: ["Expired", "bad"],
};

export const StatusBadge: React.FC<{ value: string; kind?: "geo" | "eng" }> = ({ value, kind }) => {
  const [label, tone] = LABELS[value === "unknown" ? `${kind}-unknown` : value] ?? [value, "plain" as const];
  return <Badge tone={tone}>{label}</Badge>;
};

export const DemoBadge: React.FC = () => <Badge>Demo data</Badge>;

export const ErrorNote: React.FC<{ error: ApiError | null | undefined; retry?: () => void }> = ({ error, retry }) =>
  error ? (
    <div role="alert" className="mb-4 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800">
      {error.message}{" "}
      {retry && (
        <button onClick={retry} className="font-semibold underline">
          Try again
        </button>
      )}
    </div>
  ) : null;

export const Loading: React.FC = () => (
  <div role="status" aria-label="Loading" className="space-y-3">
    {[0, 1, 2].map((i) => (
      <div key={i} className="h-20 animate-pulse rounded-xl bg-brand-softer" />
    ))}
  </div>
);

export const Empty: React.FC<{ title: string; children?: React.ReactNode }> = ({ title, children }) => (
  <div className="rounded-xl border border-dashed border-line px-6 py-12 text-center">
    <p className="font-display text-lg font-semibold text-ink">{title}</p>
    <div className="mx-auto mt-1 max-w-md text-sm text-ink-soft">{children}</div>
  </div>
);

export const Field: React.FC<{ label: string; hint?: string; children: React.ReactNode }> = ({ label, hint, children }) => (
  <label className="block">
    <span className="field-label">{label}</span>
    {children}
    {hint && <span className="mt-1 block text-xs text-haze">{hint}</span>}
  </label>
);

export const Check: React.FC<{ checked: boolean; onChange: (v: boolean) => void; children: React.ReactNode }> = ({
  checked,
  onChange,
  children,
}) => (
  <label className="flex items-start gap-2.5 text-sm text-ink">
    <input
      type="checkbox"
      checked={checked}
      onChange={(e) => onChange(e.target.checked)}
      className="mt-0.5 h-4 w-4 shrink-0 accent-signal"
    />
    <span>{children}</span>
  </label>
);

export const formatDate = (iso: string) =>
  new Date(iso).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
