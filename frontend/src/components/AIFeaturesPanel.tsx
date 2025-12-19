import React, { useState } from "react";
import { advancedAIService } from "../services/advancedAIService";
import { Button } from "./Button";

interface AIFeaturesProps {
  leadId?: number;
}

export const AIFeaturesPanel: React.FC<AIFeaturesProps> = ({ leadId }) => {
  const [activeFeature, setActiveFeature] = useState<string | null>(null);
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

  const handleEnrichLead = async () => {
    if (!leadId) return;

    setLoading(true);
    setError("");
    try {
      const response = await advancedAIService.enrichLead(leadId);
      if (response.success) {
        setResult(response.data);
      } else {
        setError(response.message || "Failed to enrich lead");
      }
    } catch (err) {
      setError("Error enriching lead");
    } finally {
      setLoading(false);
    }
  };

  const handleGenerateContent = async () => {
    if (!topic) return;

    setLoading(true);
    setError("");
    try {
      const response = await advancedAIService.generateContent({
        content_type: contentType,
        topic: topic,
      });
      if (response.success) {
        setResult(response.data);
      } else {
        setError(response.message || "Failed to generate content");
      }
    } catch (err) {
      setError("Error generating content");
    } finally {
      setLoading(false);
    }
  };

  const handleGenerateEmailSequence = async () => {
    if (!leadId || !campaignGoal) return;

    setLoading(true);
    setError("");
    try {
      const response = await advancedAIService.generateEmailSequence({
        leadId,
        campaignGoal,
        numEmails,
      });
      if (response.success) {
        setResult(response.data);
      } else {
        setError(response.message || "Failed to generate sequence");
      }
    } catch (err) {
      setError("Error generating email sequence");
    } finally {
      setLoading(false);
    }
  };

  const handleObjectionHandling = async () => {
    if (!objection) return;

    setLoading(true);
    setError("");
    try {
      const response = await advancedAIService.handleObjection(
        objection,
        leadId
      );
      if (response.success) {
        setResult(response.data);
      } else {
        setError(response.message || "Failed to handle objection");
      }
    } catch (err) {
      setError("Error handling objection");
    } finally {
      setLoading(false);
    }
  };

  const handleSentimentAnalysis = async () => {
    if (!sentimentText) return;

    setLoading(true);
    setError("");
    try {
      const response = await advancedAIService.analyzeSentiment(sentimentText);
      if (response.success) {
        setResult(response.data);
      } else {
        setError(response.message || "Failed to analyze sentiment");
      }
    } catch (err) {
      setError("Error analyzing sentiment");
    } finally {
      setLoading(false);
    }
  };

  const handleCompetitiveIntel = async () => {
    if (!competitorName || !yourProduct) return;

    setLoading(true);
    setError("");
    try {
      const response = await advancedAIService.getCompetitiveIntel(
        competitorName,
        yourProduct
      );
      if (response.success) {
        setResult(response.data);
      } else {
        setError(response.message || "Failed to generate intelligence");
      }
    } catch (err) {
      setError("Error generating competitive intelligence");
    } finally {
      setLoading(false);
    }
  };

  const toggleClasses = (feature: string) =>
    `px-4 py-2 rounded-xl text-sm font-medium border transition-all ${
      activeFeature === feature
        ? "bg-gradient-to-r from-accent to-brand text-white shadow-soft border-transparent"
        : "bg-white/70 border-brand/20 text-ink/70 hover:text-ink hover:border-brand/40"
    }`;

  return (
    <div className="space-y-6">
      <h3 className="text-xl font-semibold text-ink">
        🤖 Advanced AI Features
      </h3>

      {/* Feature Selector */}
      <div className="flex flex-wrap gap-2">
        {leadId && (
          <>
            <button
              onClick={() => {
                setActiveFeature("enrich");
                setResult(null);
              }}
              className={toggleClasses("enrich")}
            >
              🔍 Enrich Lead
            </button>
            <button
              onClick={() => {
                setActiveFeature("sequence");
                setResult(null);
              }}
              className={toggleClasses("sequence")}
            >
              📧 Email Sequence
            </button>
          </>
        )}
        <button
          onClick={() => {
            setActiveFeature("content");
            setResult(null);
          }}
          className={toggleClasses("content")}
        >
          ✍️ Generate Content
        </button>
        <button
          onClick={() => {
            setActiveFeature("objection");
            setResult(null);
          }}
          className={toggleClasses("objection")}
        >
          💬 Handle Objection
        </button>
        <button
          onClick={() => {
            setActiveFeature("sentiment");
            setResult(null);
          }}
          className={toggleClasses("sentiment")}
        >
          😊 Sentiment Analysis
        </button>
        <button
          onClick={() => {
            setActiveFeature("competitive");
            setResult(null);
          }}
          className={toggleClasses("competitive")}
        >
          ⚔️ Competitive Intel
        </button>
      </div>

      {/* Feature Forms */}
      {activeFeature === "enrich" && leadId && (
        <div className="bg-white/85 backdrop-blur rounded-2xl shadow-soft border border-brand/15 p-6">
          <h4 className="font-semibold text-ink mb-4">Enrich Lead with AI</h4>
          <Button onClick={handleEnrichLead} disabled={loading}>
            {loading ? "Enriching..." : "🔍 Enrich Lead"}
          </Button>
        </div>
      )}

      {activeFeature === "content" && (
        <div className="bg-white/85 backdrop-blur rounded-2xl shadow-soft border border-brand/15 p-6 space-y-4">
          <h4 className="font-semibold text-ink">Generate Content</h4>
          <div>
            <label className="block text-sm font-medium text-ink/70 mb-1">
              Content Type
            </label>
            <select
              value={contentType}
              onChange={(e) => setContentType(e.target.value as any)}
              className="w-full px-3 py-2 border border-brand/25 rounded-xl bg-white/80 focus:outline-none focus:ring-2 focus:ring-accent"
            >
              <option value="email">Email</option>
              <option value="blog_post">Blog Post</option>
              <option value="social_media">Social Media</option>
              <option value="case_study">Case Study</option>
              <option value="sales_script">Sales Script</option>
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-ink/70 mb-1">
              Topic
            </label>
            <input
              type="text"
              value={topic}
              onChange={(e) => setTopic(e.target.value)}
              placeholder="e.g., How AI improves sales productivity"
              className="w-full px-3 py-2 border border-brand/25 rounded-xl bg-white/80 focus:outline-none focus:ring-2 focus:ring-accent"
            />
          </div>
          <Button onClick={handleGenerateContent} disabled={loading || !topic}>
            {loading ? "Generating..." : "✍️ Generate"}
          </Button>
        </div>
      )}

      {activeFeature === "sequence" && leadId && (
        <div className="bg-white/85 backdrop-blur rounded-2xl shadow-soft border border-brand/15 p-6 space-y-4">
          <h4 className="font-semibold text-ink">Generate Email Sequence</h4>
          <div>
            <label className="block text-sm font-medium text-ink/70 mb-1">
              Campaign Goal
            </label>
            <input
              type="text"
              value={campaignGoal}
              onChange={(e) => setCampaignGoal(e.target.value)}
              placeholder="e.g., Book demo meeting"
              className="w-full px-3 py-2 border border-brand/25 rounded-xl bg-white/80 focus:outline-none focus:ring-2 focus:ring-accent"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-ink/70 mb-1">
              Number of Emails
            </label>
            <input
              type="number"
              value={numEmails}
              onChange={(e) => setNumEmails(parseInt(e.target.value))}
              min={2}
              max={5}
              className="w-full px-3 py-2 border border-brand/25 rounded-xl bg-white/80 focus:outline-none focus:ring-2 focus:ring-accent"
            />
          </div>
          <Button
            onClick={handleGenerateEmailSequence}
            disabled={loading || !campaignGoal}
          >
            {loading ? "Generating..." : "📧 Generate Sequence"}
          </Button>
        </div>
      )}

      {activeFeature === "objection" && (
        <div className="bg-white/85 backdrop-blur rounded-2xl shadow-soft border border-brand/15 p-6 space-y-4">
          <h4 className="font-semibold text-ink">Handle Objection</h4>
          <div>
            <label className="block text-sm font-medium text-ink/70 mb-1">
              Objection
            </label>
            <textarea
              value={objection}
              onChange={(e) => setObjection(e.target.value)}
              placeholder="e.g., Your price is too high"
              className="w-full px-3 py-2 border border-brand/25 rounded-xl bg-white/80 focus:outline-none focus:ring-2 focus:ring-accent"
              rows={3}
            />
          </div>
          <Button
            onClick={handleObjectionHandling}
            disabled={loading || !objection}
          >
            {loading ? "Analyzing..." : "💬 Get Response Strategy"}
          </Button>
        </div>
      )}

      {activeFeature === "sentiment" && (
        <div className="bg-white/85 backdrop-blur rounded-2xl shadow-soft border border-brand/15 p-6 space-y-4">
          <h4 className="font-semibold text-ink">Analyze Sentiment</h4>
          <div>
            <label className="block text-sm font-medium text-ink/70 mb-1">
              Text to Analyze
            </label>
            <textarea
              value={sentimentText}
              onChange={(e) => setSentimentText(e.target.value)}
              placeholder="Paste email or message here..."
              className="w-full px-3 py-2 border border-brand/25 rounded-xl bg-white/80 focus:outline-none focus:ring-2 focus:ring-accent"
              rows={5}
            />
          </div>
          <Button
            onClick={handleSentimentAnalysis}
            disabled={loading || !sentimentText}
          >
            {loading ? "Analyzing..." : "😊 Analyze Sentiment"}
          </Button>
        </div>
      )}

      {activeFeature === "competitive" && (
        <div className="bg-white/85 backdrop-blur rounded-2xl shadow-soft border border-brand/15 p-6 space-y-4">
          <h4 className="font-semibold text-ink">Competitive Intelligence</h4>
          <div>
            <label className="block text-sm font-medium text-ink/70 mb-1">
              Competitor Name
            </label>
            <input
              type="text"
              value={competitorName}
              onChange={(e) => setCompetitorName(e.target.value)}
              placeholder="e.g., Salesforce"
              className="w-full px-3 py-2 border border-brand/25 rounded-xl bg-white/80 focus:outline-none focus:ring-2 focus:ring-accent"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-ink/70 mb-1">
              Your Product
            </label>
            <input
              type="text"
              value={yourProduct}
              onChange={(e) => setYourProduct(e.target.value)}
              placeholder="e.g., Our CRM Platform"
              className="w-full px-3 py-2 border border-brand/25 rounded-xl bg-white/80 focus:outline-none focus:ring-2 focus:ring-accent"
            />
          </div>
          <Button
            onClick={handleCompetitiveIntel}
            disabled={loading || !competitorName || !yourProduct}
          >
            {loading ? "Analyzing..." : "⚔️ Generate Battle Card"}
          </Button>
        </div>
      )}

      {/* Error Message */}
      {error && (
        <div className="bg-red-50/80 border border-red-200 rounded-xl p-4 shadow-sm">
          <p className="text-sm text-red-700">{error}</p>
        </div>
      )}

      {/* Results */}
      {result && (
        <div className="bg-white/85 backdrop-blur rounded-2xl shadow-soft border border-brand/15 p-6">
          <h4 className="font-semibold text-ink mb-4">Results</h4>
          <pre className="bg-brand-softer/40 border border-brand/20 p-4 rounded-xl overflow-auto max-h-96 text-sm text-ink/80">
            {JSON.stringify(result, null, 2)}
          </pre>
        </div>
      )}
    </div>
  );
};
