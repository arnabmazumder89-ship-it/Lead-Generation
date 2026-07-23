import React, { useState } from "react";
import { aiService, AIResponse } from "../services/aiService";
import { Button } from "./Button";
import { Icon } from "./Icon";

interface AIInsightsPanelProps {
  leadId: number;
  leadName: string;
}

type TabId = "analysis" | "email" | "actions";

const TABS: { id: TabId; label: string }[] = [
  { id: "analysis", label: "Quality" },
  { id: "email", label: "Email" },
  { id: "actions", label: "Next step" },
];

const EMAIL_KINDS: { context: string; label: string }[] = [
  { context: "welcome", label: "Welcome" },
  { context: "follow_up", label: "Follow-up" },
  { context: "demo_confirmation", label: "Demo confirmation" },
];

export const AIInsightsPanel: React.FC<AIInsightsPanelProps> = ({
  leadId,
  leadName,
}) => {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [analysis, setAnalysis] = useState<any>(null);
  const [suggestions, setSuggestions] = useState<any>(null);
  const [generatedEmail, setGeneratedEmail] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);
  const [activeTab, setActiveTab] = useState<TabId>("analysis");

  // One runner for all three calls: same loading, same error surface.
  const run = async (
    call: () => Promise<AIResponse>,
    apply: (data: any) => void,
    fallback: string
  ) => {
    setLoading(true);
    setError(null);
    try {
      const response = await call();
      if (response.success && response.data) {
        apply(response.data);
      } else {
        setError(response.message || fallback);
      }
    } catch {
      setError(fallback);
    } finally {
      setLoading(false);
    }
  };

  const analyzeLeadQuality = () =>
    run(
      () => aiService.analyzeLeadQuality(leadId),
      setAnalysis,
      "The analysis didn't come back. Try again in a moment."
    );

  const generateEmail = (context: string) =>
    run(
      () => aiService.generateEmail(leadId, context),
      (data) => setGeneratedEmail(data.email_body),
      "The draft didn't come back. Try again in a moment."
    );

  const getSuggestions = () =>
    run(
      () => aiService.suggestNextAction(leadId),
      setSuggestions,
      "Suggestions didn't come back. Try again in a moment."
    );

  const copyEmail = async () => {
    if (!generatedEmail) return;
    await navigator.clipboard.writeText(generatedEmail);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const switchTab = (id: TabId) => {
    setActiveTab(id);
    setError(null);
  };

  const output = (text: string) => (
    <pre className="whitespace-pre-wrap break-words font-sans text-sm leading-relaxed text-ink-soft">
      {text}
    </pre>
  );

  return (
    <section className="overflow-hidden rounded-xl border border-line bg-card shadow-soft">
      <div className="border-b border-line px-5 py-4">
        <p className="eyebrow">Assist</p>
        <h2 className="mt-1 font-display text-lg font-semibold leading-tight text-ink">
          What the model sees in {leadName}
        </h2>
      </div>

      {/* Tabs */}
      <div
        className="flex gap-1 border-b border-line px-3 pt-2"
        role="tablist"
        aria-label="AI tools"
      >
        {TABS.map((tab) => {
          const active = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              role="tab"
              aria-selected={active}
              onClick={() => switchTab(tab.id)}
              className={`relative px-3 pb-2.5 pt-1.5 font-mono text-[11px] font-semibold uppercase tracking-widest transition-colors ${
                active ? "text-signal-deep" : "text-haze hover:text-ink"
              }`}
            >
              {tab.label}
              {active && (
                <span className="absolute inset-x-1 -bottom-px h-0.5 rounded-full bg-signal" />
              )}
            </button>
          );
        })}
      </div>

      <div className="p-5">
        {error && (
          <div className="mb-4 flex items-start gap-2 rounded-lg border border-signal/30 bg-signal/5 px-3 py-2.5 text-sm text-signal-deep">
            <Icon name="alert" size={15} className="mt-0.5 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {loading && (
          <div className="flex items-center gap-3 py-8 text-haze">
            <span className="h-4 w-4 animate-spin rounded-full border-2 border-line border-t-signal" />
            <span className="font-mono text-xs uppercase tracking-widest">
              Working…
            </span>
          </div>
        )}

        {!loading && activeTab === "analysis" && (
          <>
            {!analysis ? (
              <div className="py-6 text-center">
                <p className="mx-auto max-w-xs text-sm text-haze">
                  Score this lead on fit and intent, with the reasoning spelled
                  out.
                </p>
                <div className="mt-4 flex justify-center">
                  <Button onClick={analyzeLeadQuality}>
                    <Icon name="sparkle" size={15} />
                    Analyze quality
                  </Button>
                </div>
              </div>
            ) : (
              <div className="space-y-4">
                <div className="rounded-lg border border-line bg-brand-softer/30 p-4">
                  {output(analysis.ai_analysis)}
                </div>
                <Button variant="secondary" onClick={analyzeLeadQuality}>
                  <Icon name="refresh" size={15} />
                  Run again
                </Button>
              </div>
            )}
          </>
        )}

        {!loading && activeTab === "email" && (
          <>
            {!generatedEmail ? (
              <div className="space-y-4">
                <p className="text-sm text-haze">
                  Draft a message built from this lead's record.
                </p>
                <div className="flex flex-col gap-2">
                  {EMAIL_KINDS.map((kind, i) => (
                    <Button
                      key={kind.context}
                      variant={i === 0 ? "primary" : "secondary"}
                      onClick={() => generateEmail(kind.context)}
                      className="justify-start"
                    >
                      <Icon name="mail-open" size={15} />
                      {kind.label}
                    </Button>
                  ))}
                </div>
              </div>
            ) : (
              <div className="space-y-4">
                <div className="flex items-center justify-between gap-3">
                  <span className="eyebrow">Draft</span>
                  <button
                    onClick={copyEmail}
                    className="inline-flex items-center gap-1.5 font-mono text-[11px] uppercase tracking-wider text-signal-deep transition hover:underline"
                  >
                    <Icon name={copied ? "check" : "copy"} size={13} />
                    {copied ? "Copied" : "Copy"}
                  </button>
                </div>
                <div className="rounded-lg border border-line bg-brand-softer/30 p-4">
                  {output(generatedEmail)}
                </div>
                <Button
                  variant="secondary"
                  onClick={() => setGeneratedEmail(null)}
                >
                  <Icon name="chevron-left" size={15} />
                  Other drafts
                </Button>
              </div>
            )}
          </>
        )}

        {!loading && activeTab === "actions" && (
          <>
            {!suggestions ? (
              <div className="py-6 text-center">
                <p className="mx-auto max-w-xs text-sm text-haze">
                  Get a recommended next move based on where this lead sits.
                </p>
                <div className="mt-4 flex justify-center">
                  <Button onClick={getSuggestions}>
                    <Icon name="target" size={15} />
                    Suggest next step
                  </Button>
                </div>
              </div>
            ) : (
              <div className="space-y-4">
                <div className="rounded-lg border border-line bg-brand-softer/30 p-4">
                  {output(suggestions.suggestions)}
                </div>
                <Button variant="secondary" onClick={getSuggestions}>
                  <Icon name="refresh" size={15} />
                  Suggest again
                </Button>
              </div>
            )}
          </>
        )}
      </div>
    </section>
  );
};
