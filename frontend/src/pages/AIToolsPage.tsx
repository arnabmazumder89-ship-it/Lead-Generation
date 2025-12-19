import React, { useState } from "react";
import { Sidebar } from "../components/Sidebar";
import { Button } from "../components/Button";
import { advancedAIService } from "../services/advancedAIService";

export const AIToolsPage: React.FC = () => {
  const [activeTab, setActiveTab] = useState<
    "sequence" | "objection" | "competitive"
  >("sequence");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<any>(null);

  // Email Sequence State
  const [sequenceLeadId, setSequenceLeadId] = useState("");
  const [sequenceLength, setSequenceLength] = useState(3);

  // Objection Handler State
  const [objection, setObjection] = useState("");
  const [objectionContext, setObjectionContext] = useState("");

  // Competitive Intel State
  const [competitor, setCompetitor] = useState("");
  const [yourProduct, setYourProduct] = useState("");

  const handleGenerateSequence = async () => {
    if (!sequenceLeadId) return;
    setLoading(true);
    setResult(null);
    try {
      const response = await advancedAIService.generateEmailSequence({
        leadId: parseInt(sequenceLeadId),
        campaignGoal: "Convert lead to customer",
        numEmails: sequenceLength,
      });
      setResult(response);
    } catch (error) {
      console.error("Error generating sequence:", error);
    } finally {
      setLoading(false);
    }
  };

  const handleObjection = async () => {
    if (!objection) return;
    setLoading(true);
    setResult(null);
    try {
      const response = await advancedAIService.handleObjection(
        objection,
        undefined // leadId is optional, context is in the objection text itself
      );
      setResult(response);
    } catch (error) {
      console.error("Error handling objection:", error);
    } finally {
      setLoading(false);
    }
  };

  const handleCompetitiveIntel = async () => {
    if (!competitor || !yourProduct) return;
    setLoading(true);
    setResult(null);
    try {
      const response = await advancedAIService.getCompetitiveIntel(
        competitor,
        yourProduct
      );
      setResult(response);
    } catch (error) {
      console.error("Error getting competitive intel:", error);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex min-h-screen bg-surface">
      <Sidebar />
      <div className="flex-1 p-4 lg:p-10 space-y-6 max-w-full overflow-x-hidden">
        <div>
          <h1 className="text-3xl font-semibold text-ink">AI Tools</h1>
          <p className="text-ink/70 mt-2">
            Advanced AI-powered tools for sales and outreach
          </p>
        </div>

        {/* Tabs */}
        <div className="flex gap-2 border-b border-brand/20">
          <button
            onClick={() => setActiveTab("sequence")}
            className={`px-4 py-2 font-medium transition-colors ${
              activeTab === "sequence"
                ? "text-accent border-b-2 border-accent"
                : "text-ink/60 hover:text-ink"
            }`}
          >
            Email Sequences
          </button>
          <button
            onClick={() => setActiveTab("objection")}
            className={`px-4 py-2 font-medium transition-colors ${
              activeTab === "objection"
                ? "text-accent border-b-2 border-accent"
                : "text-ink/60 hover:text-ink"
            }`}
          >
            Objection Handler
          </button>
          <button
            onClick={() => setActiveTab("competitive")}
            className={`px-4 py-2 font-medium transition-colors ${
              activeTab === "competitive"
                ? "text-accent border-b-2 border-accent"
                : "text-ink/60 hover:text-ink"
            }`}
          >
            Competitive Intel
          </button>
        </div>

        {/* Email Sequence Tab */}
        {activeTab === "sequence" && (
          <div className="bg-white/90 backdrop-blur rounded-2xl shadow-card border border-brand/15 p-6 space-y-4">
            <h2 className="text-xl font-semibold text-ink">
              Generate Email Sequence
            </h2>
            <p className="text-ink/70">
              Create personalized email sequences for your leads
            </p>
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-ink/70 mb-2">
                  Lead ID
                </label>
                <input
                  type="number"
                  value={sequenceLeadId}
                  onChange={(e) => setSequenceLeadId(e.target.value)}
                  placeholder="Enter lead ID"
                  className="w-full px-4 py-2 border border-brand/30 rounded-lg focus:outline-none focus:ring-2 focus:ring-accent"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-ink/70 mb-2">
                  Number of Emails
                </label>
                <input
                  type="number"
                  value={sequenceLength}
                  onChange={(e) => setSequenceLength(parseInt(e.target.value))}
                  min={1}
                  max={10}
                  className="w-full px-4 py-2 border border-brand/30 rounded-lg focus:outline-none focus:ring-2 focus:ring-accent"
                />
              </div>
              <Button onClick={handleGenerateSequence} disabled={loading}>
                {loading ? "Generating..." : "Generate Sequence"}
              </Button>
            </div>
          </div>
        )}

        {/* Objection Handler Tab */}
        {activeTab === "objection" && (
          <div className="bg-white/90 backdrop-blur rounded-2xl shadow-card border border-brand/15 p-6 space-y-4">
            <h2 className="text-xl font-semibold text-ink">
              Objection Handler
            </h2>
            <p className="text-ink/70">
              Get AI-powered responses to common sales objections
            </p>
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-ink/70 mb-2">
                  Objection
                </label>
                <textarea
                  value={objection}
                  onChange={(e) => setObjection(e.target.value)}
                  placeholder="e.g., 'Your pricing is too high'"
                  className="w-full px-4 py-3 border border-brand/30 rounded-lg focus:outline-none focus:ring-2 focus:ring-accent min-h-[100px]"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-ink/70 mb-2">
                  Context (Optional)
                </label>
                <textarea
                  value={objectionContext}
                  onChange={(e) => setObjectionContext(e.target.value)}
                  placeholder="Add context about the lead, product, or situation"
                  className="w-full px-4 py-3 border border-brand/30 rounded-lg focus:outline-none focus:ring-2 focus:ring-accent min-h-[80px]"
                />
              </div>
              <Button onClick={handleObjection} disabled={loading}>
                {loading ? "Analyzing..." : "Get Response"}
              </Button>
            </div>
          </div>
        )}

        {/* Competitive Intel Tab */}
        {activeTab === "competitive" && (
          <div className="bg-white/90 backdrop-blur rounded-2xl shadow-card border border-brand/15 p-6 space-y-4">
            <h2 className="text-xl font-semibold text-ink">
              Competitive Intelligence
            </h2>
            <p className="text-ink/70">
              Compare your product with competitors and get positioning advice
            </p>
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-ink/70 mb-2">
                  Competitor
                </label>
                <input
                  type="text"
                  value={competitor}
                  onChange={(e) => setCompetitor(e.target.value)}
                  placeholder="e.g., Salesforce, HubSpot"
                  className="w-full px-4 py-2 border border-brand/30 rounded-lg focus:outline-none focus:ring-2 focus:ring-accent"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-ink/70 mb-2">
                  Your Product
                </label>
                <input
                  type="text"
                  value={yourProduct}
                  onChange={(e) => setYourProduct(e.target.value)}
                  placeholder="Describe your product"
                  className="w-full px-4 py-2 border border-brand/30 rounded-lg focus:outline-none focus:ring-2 focus:ring-accent"
                />
              </div>
              <Button onClick={handleCompetitiveIntel} disabled={loading}>
                {loading ? "Analyzing..." : "Get Intel"}
              </Button>
            </div>
          </div>
        )}

        {/* Results */}
        {result && (
          <div className="bg-white/90 backdrop-blur rounded-2xl shadow-card border border-brand/15 p-6">
            <h3 className="text-lg font-semibold text-ink mb-4">Results</h3>
            <div className="bg-brand-softer/30 p-4 rounded-lg">
              <pre className="whitespace-pre-wrap text-sm text-ink">
                {JSON.stringify(result, null, 2)}
              </pre>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
