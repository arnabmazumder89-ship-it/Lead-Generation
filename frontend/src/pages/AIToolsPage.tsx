import React, { useState } from "react";
import { Sidebar } from "../components/Sidebar";
import { Button } from "../components/Button";
import { Icon, IconName } from "../components/Icon";
import { advancedAIService } from "../services/advancedAIService";

type TabKey = "sequence" | "objection" | "competitive";

const TABS: { key: TabKey; label: string; icon: IconName }[] = [
  { key: "sequence", label: "Email sequences", icon: "campaigns" },
  { key: "objection", label: "Objection handler", icon: "ai" },
  { key: "competitive", label: "Competitive intel", icon: "target" },
];

const inputClass =
  "w-full rounded-lg border border-line bg-canvas px-4 py-2.5 text-ink transition focus:border-signal focus:outline-none focus:ring-2 focus:ring-signal/20";
const labelClass =
  "mb-1.5 block font-mono text-[11px] font-semibold uppercase tracking-widest text-ink-soft";

export const AIToolsPage: React.FC = () => {
  const [activeTab, setActiveTab] = useState<TabKey>("sequence");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<any>(null);

  const [sequenceLeadId, setSequenceLeadId] = useState("");
  const [sequenceLength, setSequenceLength] = useState(3);
  const [objection, setObjection] = useState("");
  const [objectionContext, setObjectionContext] = useState("");
  const [competitor, setCompetitor] = useState("");
  const [yourProduct, setYourProduct] = useState("");

  const run = async (fn: () => Promise<any>) => {
    setLoading(true);
    setResult(null);
    try {
      setResult(await fn());
    } catch (error) {
      console.error("AI tool error:", error);
      setResult({ error: "Something went wrong. Please try again." });
    } finally {
      setLoading(false);
    }
  };

  const handleGenerateSequence = () => {
    if (!sequenceLeadId) return;
    run(() =>
      advancedAIService.generateEmailSequence({
        leadId: parseInt(sequenceLeadId),
        campaignGoal: "Convert lead to customer",
        numEmails: sequenceLength,
      })
    );
  };
  const handleObjection = () => {
    if (!objection) return;
    run(() => advancedAIService.handleObjection(objection, undefined));
  };
  const handleCompetitiveIntel = () => {
    if (!competitor || !yourProduct) return;
    run(() => advancedAIService.getCompetitiveIntel(competitor, yourProduct));
  };

  return (
    <div className="flex min-h-screen bg-canvas">
      <Sidebar />
      <main className="max-w-full flex-1 overflow-x-hidden px-5 py-8 lg:px-10">
        <header>
          <p className="font-mono text-[11px] uppercase tracking-widest text-haze">
            AI Tools
          </p>
          <h1 className="mt-2 font-display text-3xl font-semibold tracking-tight text-ink">
            Sales copilots
          </h1>
          <p className="mt-2 text-sm text-ink-soft">
            Draft sequences, defuse objections, and size up competitors.
          </p>
        </header>

        {/* Tabs */}
        <div className="mt-8 flex flex-wrap gap-1 border-b border-line">
          {TABS.map((tab) => (
            <button
              key={tab.key}
              onClick={() => {
                setActiveTab(tab.key);
                setResult(null);
              }}
              className={`-mb-px flex items-center gap-2 border-b-2 px-4 py-2.5 text-sm font-medium transition-colors ${
                activeTab === tab.key
                  ? "border-signal text-ink"
                  : "border-transparent text-haze hover:text-ink"
              }`}
            >
              <Icon
                name={tab.icon}
                size={16}
                className={activeTab === tab.key ? "text-signal" : ""}
              />
              {tab.label}
            </button>
          ))}
        </div>

        <div className="mt-6 grid gap-6 lg:grid-cols-5">
          {/* Input card */}
          <section className="lg:col-span-2">
            <div className="animate-rise-in rounded-xl border border-line bg-card p-6 shadow-soft">
              {activeTab === "sequence" && (
                <div className="space-y-4">
                  <div>
                    <h2 className="font-display text-lg font-semibold text-ink">
                      Generate email sequence
                    </h2>
                    <p className="mt-1 text-sm text-ink-soft">
                      A personalized multi-touch sequence for one lead.
                    </p>
                  </div>
                  <div>
                    <label className={labelClass}>Lead ID</label>
                    <input
                      type="number"
                      value={sequenceLeadId}
                      onChange={(e) => setSequenceLeadId(e.target.value)}
                      placeholder="e.g. 42"
                      className={inputClass}
                    />
                  </div>
                  <div>
                    <label className={labelClass}>Number of emails</label>
                    <input
                      type="number"
                      value={sequenceLength}
                      onChange={(e) =>
                        setSequenceLength(parseInt(e.target.value) || 1)
                      }
                      min={1}
                      max={10}
                      className={inputClass}
                    />
                  </div>
                  <Button
                    onClick={handleGenerateSequence}
                    disabled={loading || !sequenceLeadId}
                    className="w-full"
                  >
                    {loading ? "Generating…" : "Generate sequence"}
                  </Button>
                </div>
              )}

              {activeTab === "objection" && (
                <div className="space-y-4">
                  <div>
                    <h2 className="font-display text-lg font-semibold text-ink">
                      Objection handler
                    </h2>
                    <p className="mt-1 text-sm text-ink-soft">
                      Turn a stall into a reply worth sending.
                    </p>
                  </div>
                  <div>
                    <label className={labelClass}>Objection</label>
                    <textarea
                      value={objection}
                      onChange={(e) => setObjection(e.target.value)}
                      placeholder="“Your pricing is too high.”"
                      className={`${inputClass} min-h-[110px] resize-y`}
                    />
                  </div>
                  <div>
                    <label className={labelClass}>Context (optional)</label>
                    <textarea
                      value={objectionContext}
                      onChange={(e) => setObjectionContext(e.target.value)}
                      placeholder="Anything about the lead, product, or deal."
                      className={`${inputClass} min-h-[80px] resize-y`}
                    />
                  </div>
                  <Button
                    onClick={handleObjection}
                    disabled={loading || !objection}
                    className="w-full"
                  >
                    {loading ? "Analyzing…" : "Get response"}
                  </Button>
                </div>
              )}

              {activeTab === "competitive" && (
                <div className="space-y-4">
                  <div>
                    <h2 className="font-display text-lg font-semibold text-ink">
                      Competitive intel
                    </h2>
                    <p className="mt-1 text-sm text-ink-soft">
                      Positioning against a named competitor.
                    </p>
                  </div>
                  <div>
                    <label className={labelClass}>Competitor</label>
                    <input
                      type="text"
                      value={competitor}
                      onChange={(e) => setCompetitor(e.target.value)}
                      placeholder="e.g. Salesforce, HubSpot"
                      className={inputClass}
                    />
                  </div>
                  <div>
                    <label className={labelClass}>Your product</label>
                    <input
                      type="text"
                      value={yourProduct}
                      onChange={(e) => setYourProduct(e.target.value)}
                      placeholder="What you sell, in a line."
                      className={inputClass}
                    />
                  </div>
                  <Button
                    onClick={handleCompetitiveIntel}
                    disabled={loading || !competitor || !yourProduct}
                    className="w-full"
                  >
                    {loading ? "Analyzing…" : "Get intel"}
                  </Button>
                </div>
              )}
            </div>
          </section>

          {/* Output card */}
          <section className="lg:col-span-3">
            <div className="flex min-h-[280px] flex-col rounded-xl border border-line bg-card shadow-soft">
              <div className="flex items-center gap-2 border-b border-line px-6 py-4">
                <Icon name="ai" size={18} className="text-signal" />
                <h3 className="font-display text-lg font-semibold text-ink">
                  Output
                </h3>
              </div>
              <div className="flex-1 p-6">
                {loading ? (
                  <div className="flex h-full flex-col items-center justify-center gap-3 text-haze">
                    <span className="h-6 w-6 animate-spin rounded-full border-2 border-line border-t-signal" />
                    <span className="font-mono text-xs uppercase tracking-widest">
                      Thinking…
                    </span>
                  </div>
                ) : result ? (
                  <pre className="overflow-x-auto whitespace-pre-wrap rounded-lg bg-chrome/[0.03] p-4 font-mono text-[13px] leading-relaxed text-ink">
                    {typeof result === "string"
                      ? result
                      : JSON.stringify(result, null, 2)}
                  </pre>
                ) : (
                  <div className="flex h-full flex-col items-center justify-center gap-2 text-center">
                    <Icon name="ai" size={26} className="text-haze" />
                    <p className="text-sm font-medium text-ink">
                      Nothing generated yet
                    </p>
                    <p className="max-w-xs text-sm text-haze">
                      Fill in the form and run it — results appear here.
                    </p>
                  </div>
                )}
              </div>
            </div>
          </section>
        </div>
      </main>
    </div>
  );
};
