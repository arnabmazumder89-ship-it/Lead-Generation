import React, { useState } from "react";
import { aiService, AIResponse } from "../services/aiService";
import { Button } from "./Button";

interface AIInsightsPanelProps {
  leadId: number;
  leadName: string;
}

export const AIInsightsPanel: React.FC<AIInsightsPanelProps> = ({
  leadId,
  leadName,
}) => {
  const [loading, setLoading] = useState(false);
  const [analysis, setAnalysis] = useState<any>(null);
  const [suggestions, setSuggestions] = useState<any>(null);
  const [generatedEmail, setGeneratedEmail] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<"analysis" | "email" | "actions">(
    "analysis"
  );

  const analyzeLeadQuality = async () => {
    setLoading(true);
    try {
      const response: AIResponse = await aiService.analyzeLeadQuality(leadId);
      if (response.success && response.data) {
        setAnalysis(response.data);
      } else {
        alert(response.message || "AI analysis not available");
      }
    } catch (error) {
      alert("Failed to get AI analysis");
    } finally {
      setLoading(false);
    }
  };

  const generateEmail = async (context: string) => {
    setLoading(true);
    try {
      const response: AIResponse = await aiService.generateEmail(
        leadId,
        context
      );
      if (response.success && response.data) {
        setGeneratedEmail(response.data.email_body);
      } else {
        alert(response.message || "Email generation not available");
      }
    } catch (error) {
      alert("Failed to generate email");
    } finally {
      setLoading(false);
    }
  };

  const getSuggestions = async () => {
    setLoading(true);
    try {
      const response: AIResponse = await aiService.suggestNextAction(leadId);
      if (response.success && response.data) {
        setSuggestions(response.data);
      } else {
        alert(response.message || "Action suggestions not available");
      }
    } catch (error) {
      alert("Failed to get action suggestions");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="bg-white/85 backdrop-blur rounded-2xl shadow-soft border border-brand/15 p-6">
      <div className="flex items-center gap-3 mb-6">
        <span className="text-2xl">🤖</span>
        <h3 className="text-xl font-semibold text-ink">
          AI Insights for {leadName}
        </h3>
      </div>

      {/* Tabs */}
      <div className="flex gap-2 mb-6 border-b border-brand/15">
        <button
          onClick={() => setActiveTab("analysis")}
          className={`px-4 py-2 font-medium transition-colors ${
            activeTab === "analysis"
              ? "text-accent border-b-2 border-accent"
              : "text-ink/50 hover:text-ink"
          }`}
        >
          Quality Analysis
        </button>
        <button
          onClick={() => setActiveTab("email")}
          className={`px-4 py-2 font-medium transition-colors ${
            activeTab === "email"
              ? "text-accent border-b-2 border-accent"
              : "text-ink/50 hover:text-ink"
          }`}
        >
          Email Generator
        </button>
        <button
          onClick={() => setActiveTab("actions")}
          className={`px-4 py-2 font-medium transition-colors ${
            activeTab === "actions"
              ? "text-accent border-b-2 border-accent"
              : "text-ink/50 hover:text-ink"
          }`}
        >
          Next Actions
        </button>
      </div>

      {/* Analysis Tab */}
      {activeTab === "analysis" && (
        <div>
          {!analysis ? (
            <div className="text-center py-8">
              <p className="text-ink/60 mb-4">
                Get AI-powered insights about this lead's quality and potential
              </p>
              <Button onClick={analyzeLeadQuality} disabled={loading}>
                {loading ? "Analyzing..." : "✨ Analyze Lead Quality"}
              </Button>
            </div>
          ) : (
            <div className="bg-brand-softer/40 border border-brand/20 rounded-xl p-4">
              <pre className="whitespace-pre-wrap text-sm text-ink/80">
                {analysis.ai_analysis}
              </pre>
              <Button
                onClick={analyzeLeadQuality}
                variant="secondary"
                className="mt-4"
              >
                🔄 Re-analyze
              </Button>
            </div>
          )}
        </div>
      )}

      {/* Email Tab */}
      {activeTab === "email" && (
        <div>
          {!generatedEmail ? (
            <div className="space-y-3">
              <p className="text-ink/60">
                Generate personalized emails for this lead
              </p>
              <div className="flex gap-2 flex-wrap">
                <Button
                  onClick={() => generateEmail("welcome")}
                  disabled={loading}
                  variant="primary"
                >
                  📧 Welcome Email
                </Button>
                <Button
                  onClick={() => generateEmail("follow_up")}
                  disabled={loading}
                  variant="secondary"
                >
                  🔔 Follow-up Email
                </Button>
                <Button
                  onClick={() => generateEmail("demo_confirmation")}
                  disabled={loading}
                  variant="secondary"
                >
                  🎯 Demo Confirmation
                </Button>
              </div>
            </div>
          ) : (
            <div className="bg-brand-softer/40 border border-brand/20 rounded-xl p-4">
              <div className="mb-3 flex justify-between items-center">
                <h4 className="font-semibold text-ink">Generated Email:</h4>
                <button
                  onClick={() => {
                    navigator.clipboard.writeText(generatedEmail);
                    alert("Email copied to clipboard!");
                  }}
                  className="text-sm font-medium text-accent hover:text-ink transition"
                >
                  📋 Copy to Clipboard
                </button>
              </div>
              <div className="border border-brand/20 rounded-xl p-3 bg-white/80">
                <pre className="whitespace-pre-wrap text-sm text-ink/80">
                  {generatedEmail}
                </pre>
              </div>
              <Button
                onClick={() => setGeneratedEmail(null)}
                variant="secondary"
                className="mt-4"
              >
                ← Back to Options
              </Button>
            </div>
          )}
        </div>
      )}

      {/* Actions Tab */}
      {activeTab === "actions" && (
        <div>
          {!suggestions ? (
            <div className="text-center py-8">
              <p className="text-ink/60 mb-4">
                Get AI recommendations for the best next steps with this lead
              </p>
              <Button onClick={getSuggestions} disabled={loading}>
                {loading ? "Thinking..." : "🎯 Get Action Suggestions"}
              </Button>
            </div>
          ) : (
            <div className="bg-brand-softer/40 border border-brand/20 rounded-xl p-4">
              <pre className="whitespace-pre-wrap text-sm text-ink/80">
                {suggestions.suggestions}
              </pre>
              <Button
                onClick={getSuggestions}
                variant="secondary"
                className="mt-4"
              >
                🔄 Get New Suggestions
              </Button>
            </div>
          )}
        </div>
      )}

      {loading && (
        <div className="mt-6 text-center text-ink/50">
          <div className="inline-block animate-spin rounded-full h-8 w-8 border-b-2 border-accent"></div>
          <p className="mt-2">AI is thinking...</p>
        </div>
      )}
    </div>
  );
};
