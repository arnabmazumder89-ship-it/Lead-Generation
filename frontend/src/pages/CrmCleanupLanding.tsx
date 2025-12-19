import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { LeadForm } from "../components/LeadForm";
import { Button } from "../components/Button";
import { leadService } from "../services/leadService";
import { LeadCreate } from "../types/Lead";

export const CrmCleanupLanding: React.FC = () => {
  const navigate = useNavigate();
  const [submitted, setSubmitted] = useState(false);

  const handleSubmit = async (leadData: LeadCreate) => {
    const data = {
      ...leadData,
      source: "crm_cleanup_landing",
    };
    await leadService.createLead(data);
    setSubmitted(true);
  };

  if (submitted) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-brand-softer via-surface to-white flex items-center justify-center px-4">
        <div className="bg-white/85 backdrop-blur rounded-2xl shadow-card border border-brand/15 p-8 max-w-md text-center space-y-4">
          <div className="text-5xl">✅</div>
          <h2 className="text-2xl font-semibold text-ink">Audit Requested!</h2>
          <p className="text-ink/70">
            Our CRM automation specialist will review your setup and send you a
            custom cleanup plan within 24 hours.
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
              Is Your CRM a Messy Graveyard of Old Leads?
            </h1>
            <p className="text-2xl text-ink/70 mb-4">
              We'll automate the cleanup and keep it pristine forever
            </p>
            <p className="text-lg text-ink/60">
              🧹 Auto-cleanup • 🎯 Smart categorization • 📊 Actionable insights
            </p>
          </div>

          {/* Pain Points */}
          <div className="grid md:grid-cols-3 gap-6 mb-12">
            <div className="bg-white/80 backdrop-blur rounded-2xl shadow-soft border border-brand/15 p-6">
              <div className="text-3xl mb-3">🗑️</div>
              <h3 className="font-semibold text-ink mb-2">Duplicate Chaos</h3>
              <p className="text-sm text-ink/70">
                Same contact 5 times, nobody knows which one is right
              </p>
            </div>
            <div className="bg-white/80 backdrop-blur rounded-2xl shadow-soft border border-brand/15 p-6">
              <div className="text-3xl mb-3">👻</div>
              <h3 className="font-semibold text-ink mb-2">Dead Leads</h3>
              <p className="text-sm text-ink/70">
                Thousands of contacts that haven't been touched in years
              </p>
            </div>
            <div className="bg-white/80 backdrop-blur rounded-2xl shadow-soft border border-brand/15 p-6">
              <div className="text-3xl mb-3">😵</div>
              <h3 className="font-semibold text-ink mb-2">Data Mess</h3>
              <p className="text-sm text-ink/70">
                Missing fields, wrong info, nobody trusts the data
              </p>
            </div>
          </div>

          {/* The Cost */}
          <div className="bg-brand-softer/70 border border-brand/20 rounded-2xl p-6 mb-12 shadow-soft">
            <h3 className="text-xl font-semibold text-ink mb-3 text-center">
              A Messy CRM Costs You Money Every Single Day
            </h3>
            <div className="grid md:grid-cols-2 gap-4 text-sm text-ink/80">
              <div className="flex items-start gap-2">
                <span>❌</span>
                <span>
                  Sales reps waste hours searching for accurate contact info
                </span>
              </div>
              <div className="flex items-start gap-2">
                <span>❌</span>
                <span>
                  Marketing sends campaigns to bad data = wasted budget
                </span>
              </div>
              <div className="flex items-start gap-2">
                <span>❌</span>
                <span>Opportunities get lost in the noise</span>
              </div>
              <div className="flex items-start gap-2">
                <span>❌</span>
                <span>Nobody trusts your reporting = bad decisions</span>
              </div>
            </div>
          </div>

          {/* Solution */}
          <div className="bg-white/90 backdrop-blur rounded-2xl shadow-card border border-brand/15 p-8 mb-12">
            <h2 className="text-3xl font-semibold text-ink text-center mb-6">
              Automated CRM Cleanup & Maintenance
            </h2>

            <div className="space-y-4 mb-8">
              <div className="flex items-start gap-3">
                <div className="text-2xl">🤖</div>
                <div>
                  <h4 className="font-semibold text-ink">Auto-Dedupe</h4>
                  <p className="text-ink/70">
                    Automatically find and merge duplicate contacts
                  </p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <div className="text-2xl">🔍</div>
                <div>
                  <h4 className="font-semibold text-ink">Data Enrichment</h4>
                  <p className="text-ink/70">
                    Fill in missing fields automatically from verified sources
                  </p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <div className="text-2xl">🗂️</div>
                <div>
                  <h4 className="font-semibold text-ink">
                    Smart Categorization
                  </h4>
                  <p className="text-ink/70">
                    Automatically tag and segment your contacts
                  </p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <div className="text-2xl">🧹</div>
                <div>
                  <h4 className="font-semibold text-ink">Continuous Cleanup</h4>
                  <p className="text-ink/70">
                    Keep your CRM pristine with ongoing automated maintenance
                  </p>
                </div>
              </div>
            </div>

            <div className="bg-brand-softer/70 border border-brand/20 rounded-2xl p-6 text-center">
              <h3 className="text-2xl font-semibold text-ink mb-2">
                Get Your Free CRM Audit
              </h3>
              <p className="text-ink/70">
                We'll analyze your CRM and create a custom automation plan to
                clean it up
              </p>
            </div>
          </div>

          {/* Lead Form */}
          <div className="bg-white/90 backdrop-blur rounded-2xl shadow-card border border-brand/15 p-8">
            <h3 className="text-2xl font-semibold text-ink mb-6 text-center">
              Request Your Free CRM Cleanup Audit
            </h3>
            <LeadForm onSubmit={handleSubmit} />
          </div>

          {/* Social Proof */}
          <div className="mt-12 text-center text-ink/60">
            <p className="text-sm">
              ⭐⭐⭐⭐⭐ Helping 300+ companies maintain clean, actionable CRM
              data
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};
