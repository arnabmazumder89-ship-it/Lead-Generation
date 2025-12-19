import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { LeadForm } from "../components/LeadForm";
import { Button } from "../components/Button";
import { leadService } from "../services/leadService";
import { LeadCreate } from "../types/Lead";

export const SalesFollowupsLanding: React.FC = () => {
  const navigate = useNavigate();
  const [submitted, setSubmitted] = useState(false);

  const handleSubmit = async (leadData: LeadCreate) => {
    const data = {
      ...leadData,
      source: "sales_followups_landing",
    };
    await leadService.createLead(data);
    setSubmitted(true);
  };

  if (submitted) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-brand-softer via-surface to-white flex items-center justify-center px-4">
        <div className="bg-white/85 backdrop-blur rounded-2xl shadow-card border border-brand/15 p-8 max-w-md text-center space-y-4">
          <div className="text-5xl">✅</div>
          <h2 className="text-2xl font-semibold text-ink">Request Received!</h2>
          <p className="text-ink/70">
            We'll analyze your sales follow-up process and send you a detailed
            automation audit within 24 hours.
          </p>
          <Button onClick={() => navigate("/")}>Return Home</Button>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-brand-softer via-surface to-white">
      <div className="container mx-auto px-4 py-12">
        <div className="max-w-4xl mx-auto">
          {/* Hero Section */}
          <div className="text-center mb-12">
            <h1 className="text-5xl font-semibold text-ink mb-6">
              Tired of Missing Sales Follow-ups?
            </h1>
            <p className="text-2xl text-ink/70 mb-4">
              We'll show you how to automate your entire follow-up process
            </p>
            <p className="text-lg text-ink/60">
              🚫 No more forgotten leads • ⏰ Perfect timing every time • 📈
              Higher conversion rates
            </p>
          </div>

          {/* Pain Points */}
          <div className="grid md:grid-cols-3 gap-6 mb-12">
            <div className="bg-white/80 backdrop-blur rounded-2xl shadow-soft border border-brand/15 p-6">
              <div className="text-3xl mb-3">😓</div>
              <h3 className="font-semibold text-ink mb-2">
                Leads Slip Through
              </h3>
              <p className="text-sm text-ink/70">
                You get busy, leads go cold, opportunities disappear
              </p>
            </div>
            <div className="bg-white/80 backdrop-blur rounded-2xl shadow-soft border border-brand/15 p-6">
              <div className="text-3xl mb-3">⏱️</div>
              <h3 className="font-semibold text-ink mb-2">Manual Chaos</h3>
              <p className="text-sm text-ink/70">
                Spreadsheets, sticky notes, and missed reminders
              </p>
            </div>
            <div className="bg-white/80 backdrop-blur rounded-2xl shadow-soft border border-brand/15 p-6">
              <div className="text-3xl mb-3">💸</div>
              <h3 className="font-semibold text-ink mb-2">Lost Revenue</h3>
              <p className="text-sm text-ink/70">
                Each missed follow-up is money left on the table
              </p>
            </div>
          </div>

          {/* Solution */}
          <div className="bg-white/90 backdrop-blur rounded-2xl shadow-card border border-brand/15 p-8 mb-12">
            <h2 className="text-3xl font-semibold text-ink text-center mb-6">
              The Solution: Sales Follow-up Automation
            </h2>

            <div className="space-y-4 mb-8">
              <div className="flex items-start gap-3">
                <div className="text-2xl">✅</div>
                <div>
                  <h4 className="font-semibold text-ink">
                    Automatic Follow-up Scheduling
                  </h4>
                  <p className="text-ink/70">
                    Every lead gets the right message at the right time
                  </p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <div className="text-2xl">✅</div>
                <div>
                  <h4 className="font-semibold text-ink">Smart Reminders</h4>
                  <p className="text-ink/70">
                    Never forget a follow-up again with intelligent alerts
                  </p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <div className="text-2xl">✅</div>
                <div>
                  <h4 className="font-semibold text-ink">
                    Personalized at Scale
                  </h4>
                  <p className="text-ink/70">
                    Each lead gets a personal touch, completely automated
                  </p>
                </div>
              </div>
            </div>

            <div className="bg-brand-softer/70 border border-brand/20 rounded-2xl p-6 text-center">
              <h3 className="text-2xl font-semibold text-ink mb-2">
                Get Your Free Automation Audit
              </h3>
              <p className="text-ink/70">
                We'll analyze your current process and show you exactly how to
                automate it
              </p>
            </div>
          </div>

          {/* Lead Form */}
          <div className="bg-white/90 backdrop-blur rounded-2xl shadow-card border border-brand/15 p-8">
            <h3 className="text-2xl font-semibold text-ink mb-6 text-center">
              Request Your Free Follow-up Automation Audit
            </h3>
            <LeadForm onSubmit={handleSubmit} />
          </div>

          {/* Social Proof */}
          <div className="mt-12 text-center text-ink/60">
            <p className="text-sm">
              ⭐⭐⭐⭐⭐ Trusted by 500+ sales teams to automate their
              follow-ups
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};
