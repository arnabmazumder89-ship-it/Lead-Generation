import React, { useState } from "react";
import { advancedAIService } from "../services/advancedAIService";
import { Button } from "./Button";
import { Icon, IconName } from "./Icon";

interface AIFeaturesProps {
  leadId?: number;
}

type FeatureId =
  | "enrich"
  | "sequence"
  | "content"
  | "objection"
  | "sentiment"
  | "competitive";

const FEATURES: {
  id: FeatureId;
  label: string;
  icon: IconName;
  needsLead?: boolean;
}[] = [
  { id: "enrich", label: "Enrich lead", icon: "sparkle", needsLead: true },
  {
    id: "sequence",
    label: "Email sequence",
    icon: "campaigns",
    needsLead: true,
  },
  { id: "content", label: "Write content", icon: "note" },
  { id: "objection", label: "Handle objection", icon: "phone" },
  { id: "sentiment", label: "Read sentiment", icon: "analytics" },
  { id: "competitive", label: "Battle card", icon: "target" },
];

export const AIFeaturesPanel: React.FC<AIFeaturesProps> = ({ leadId }) => {
  const [activeFeature, setActiveFeature] = useState<FeatureId | null>(null);
  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  // Content Generation
  const [contentType, setContentType] = useState<
    "email" | "blog_post" | "social_media" | "case_study" | "sales_script"
  >("email");
  const [topic, setTopic] = useState("");

  // Email Sequence
  const [campaignGoal, setCampaignGoal] = useState("");
  const [numEmails, setNumEmails] = useState(3);

  // Objection Handling
  const [objection, setObjection] = useState("");

  // Sentiment Analysis
  const [sentimentText, setSentimentText] = useState("");

  // Competitive Intel
  const [competitorName, setCompetitorName] = useState("");
  const [yourProduct, setYourProduct] = useState("");

  // One runner for every feature: same loading, same error surface.
  const run = async (call: () => Promise<any>, fallback: string) => {
    setLoading(true);
    setError("");
    try {
      const response = await call();
      if (response.success) {
        setResult(response.data);
      } else {
        setError(response.message || fallback);
      }
    } catch {
      setError(fallback);
    } finally {
      setLoading(false);
    }
  };

  const handleEnrichLead = () => {
    if (!leadId) return;
    run(
      () => advancedAIService.enrichLead(leadId),
      "The enrichment didn't come back. Try again in a moment."
    );
  };

  const handleGenerateContent = () =>
    run(
      () =>
        advancedAIService.generateContent({
          content_type: contentType,
          topic,
        }),
      "The draft didn't come back. Try again in a moment."
    );

  const handleGenerateEmailSequence = () => {
    if (!leadId) return;
    run(
      () =>
        advancedAIService.generateEmailSequence({
          leadId,
          campaignGoal,
          numEmails,
        }),
      "The sequence didn't come back. Try again in a moment."
    );
  };

  const handleObjectionHandling = () =>
    run(
      () => advancedAIService.handleObjection(objection, leadId),
      "No strategy came back. Try again in a moment."
    );

  const handleSentimentAnalysis = () =>
    run(
      () => advancedAIService.analyzeSentiment(sentimentText),
      "The analysis didn't come back. Try again in a moment."
    );

  const handleCompetitiveIntel = () =>
    run(
      () => advancedAIService.getCompetitiveIntel(competitorName, yourProduct),
      "The battle card didn't come back. Try again in a moment."
    );

  const selectFeature = (id: FeatureId) => {
    setActiveFeature(id);
    setResult(null);
    setError("");
  };

  const available = FEATURES.filter((f) => !f.needsLead || leadId);

  return (
    <div className="space-y-5">
      <div>
        <p className="eyebrow">Assist</p>
        <h3 className="mt-1 font-display text-lg font-semibold text-ink">
          Put the model to work
        </h3>
      </div>

      {/* Feature selector */}
      <div className="flex flex-wrap gap-2">
        {available.map((feature) => {
          const isActive = activeFeature === feature.id;
          return (
            <button
              key={feature.id}
              onClick={() => selectFeature(feature.id)}
              aria-pressed={isActive}
              className={`inline-flex items-center gap-2 rounded-lg border px-3 py-2 text-sm font-medium transition-all ${
                isActive
                  ? "border-signal bg-signal/10 text-signal-deep"
                  : "border-line bg-card text-ink-soft hover:border-moss/40 hover:text-ink"
              }`}
            >
              <Icon name={feature.icon} size={15} />
              {feature.label}
            </button>
          );
        })}
      </div>

      {/* Forms */}
      {activeFeature === "enrich" && leadId && (
        <div className="animate-rise-in rounded-xl border border-line bg-card p-5 shadow-soft">
          <h4 className="text-sm font-semibold text-ink">Enrich this lead</h4>
          <p className="mt-1 text-sm text-haze">
            Fill in firmographics and context from what's already on record.
          </p>
          <div className="mt-4">
            <Button onClick={handleEnrichLead} disabled={loading}>
              <Icon name="sparkle" size={15} />
              {loading ? "Enriching…" : "Enrich lead"}
            </Button>
          </div>
        </div>
      )}

      {activeFeature === "content" && (
        <div className="animate-rise-in space-y-4 rounded-xl border border-line bg-card p-5 shadow-soft">
          <h4 className="text-sm font-semibold text-ink">Write content</h4>
          <div>
            <label className="field-label" htmlFor="content-type">
              Format
            </label>
            <select
              id="content-type"
              value={contentType}
              onChange={(e) => setContentType(e.target.value as any)}
              className="field-input"
            >
              <option value="email">Email</option>
              <option value="blog_post">Blog post</option>
              <option value="social_media">Social post</option>
              <option value="case_study">Case study</option>
              <option value="sales_script">Sales script</option>
            </select>
          </div>
          <div>
            <label className="field-label" htmlFor="content-topic">
              Topic
            </label>
            <input
              id="content-topic"
              type="text"
              value={topic}
              onChange={(e) => setTopic(e.target.value)}
              placeholder="How automation cuts follow-up time"
              className="field-input"
            />
          </div>
          <Button onClick={handleGenerateContent} disabled={loading || !topic}>
            <Icon name="note" size={15} />
            {loading ? "Writing…" : "Write it"}
          </Button>
        </div>
      )}

      {activeFeature === "sequence" && leadId && (
        <div className="animate-rise-in space-y-4 rounded-xl border border-line bg-card p-5 shadow-soft">
          <h4 className="text-sm font-semibold text-ink">Email sequence</h4>
          <div>
            <label className="field-label" htmlFor="campaign-goal">
              What the sequence should achieve
            </label>
            <input
              id="campaign-goal"
              type="text"
              value={campaignGoal}
              onChange={(e) => setCampaignGoal(e.target.value)}
              placeholder="Book a 20-minute demo"
              className="field-input"
            />
          </div>
          <div className="max-w-[10rem]">
            <label className="field-label" htmlFor="num-emails">
              How many emails
            </label>
            <input
              id="num-emails"
              type="number"
              value={numEmails}
              onChange={(e) => setNumEmails(parseInt(e.target.value) || 3)}
              min={2}
              max={5}
              className="field-input tnum"
            />
          </div>
          <Button
            onClick={handleGenerateEmailSequence}
            disabled={loading || !campaignGoal}
          >
            <Icon name="campaigns" size={15} />
            {loading ? "Drafting…" : "Draft sequence"}
          </Button>
        </div>
      )}

      {activeFeature === "objection" && (
        <div className="animate-rise-in space-y-4 rounded-xl border border-line bg-card p-5 shadow-soft">
          <h4 className="text-sm font-semibold text-ink">Handle an objection</h4>
          <div>
            <label className="field-label" htmlFor="objection-text">
              What they said
            </label>
            <textarea
              id="objection-text"
              value={objection}
              onChange={(e) => setObjection(e.target.value)}
              placeholder="It's more than we budgeted for this quarter."
              rows={3}
              className="field-input resize-none"
            />
          </div>
          <Button
            onClick={handleObjectionHandling}
            disabled={loading || !objection}
          >
            <Icon name="phone" size={15} />
            {loading ? "Thinking…" : "Suggest a response"}
          </Button>
        </div>
      )}

      {activeFeature === "sentiment" && (
        <div className="animate-rise-in space-y-4 rounded-xl border border-line bg-card p-5 shadow-soft">
          <h4 className="text-sm font-semibold text-ink">Read the sentiment</h4>
          <div>
            <label className="field-label" htmlFor="sentiment-text">
              Paste the message
            </label>
            <textarea
              id="sentiment-text"
              value={sentimentText}
              onChange={(e) => setSentimentText(e.target.value)}
              placeholder="Paste an email or a reply here."
              rows={5}
              className="field-input resize-none"
            />
          </div>
          <Button
            onClick={handleSentimentAnalysis}
            disabled={loading || !sentimentText}
          >
            <Icon name="analytics" size={15} />
            {loading ? "Reading…" : "Read it"}
          </Button>
        </div>
      )}

      {activeFeature === "competitive" && (
        <div className="animate-rise-in space-y-4 rounded-xl border border-line bg-card p-5 shadow-soft">
          <h4 className="text-sm font-semibold text-ink">Battle card</h4>
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="field-label" htmlFor="competitor">
                Competitor
              </label>
              <input
                id="competitor"
                type="text"
                value={competitorName}
                onChange={(e) => setCompetitorName(e.target.value)}
                placeholder="Salesforce"
                className="field-input"
              />
            </div>
            <div>
              <label className="field-label" htmlFor="your-product">
                What you're selling
              </label>
              <input
                id="your-product"
                type="text"
                value={yourProduct}
                onChange={(e) => setYourProduct(e.target.value)}
                placeholder="Our CRM platform"
                className="field-input"
              />
            </div>
          </div>
          <Button
            onClick={handleCompetitiveIntel}
            disabled={loading || !competitorName || !yourProduct}
          >
            <Icon name="target" size={15} />
            {loading ? "Building…" : "Build battle card"}
          </Button>
        </div>
      )}

      {error && (
        <div className="flex items-start gap-2 rounded-lg border border-signal/30 bg-signal/5 px-4 py-3 text-sm text-signal-deep">
          <Icon name="alert" size={15} className="mt-0.5 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {result && (
        <div className="animate-rise-in rounded-xl border border-line bg-card p-5 shadow-soft">
          <h4 className="eyebrow">Result</h4>
          <pre className="mt-3 max-h-96 overflow-auto rounded-lg border border-line bg-brand-softer/30 p-4 font-mono text-xs leading-relaxed text-ink-soft">
            {typeof result === "string" ? result : JSON.stringify(result, null, 2)}
          </pre>
        </div>
      )}
    </div>
  );
};
