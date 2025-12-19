import React, { useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { Button } from "../components/Button";
import { leadService } from "../services/leadService";
import { LeadCreate } from "../types/Lead";

export const DemoPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const [submitted, setSubmitted] = useState(false);
  const [formData, setFormData] = useState({
    name: "",
    email: "",
    phone: "",
    company_size: undefined as number | undefined,
    preferred_date: "",
    preferred_time: "",
    pain_point: "",
  });

  const source = searchParams.get("source") || "demo_booking";

  const handleChange = (
    e: React.ChangeEvent<
      HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement
    >
  ) => {
    const { name, value } = e.target;
    if (name === "company_size") {
      setFormData((prev) => ({
        ...prev,
        [name]: value ? parseInt(value) : undefined,
      }));
    } else {
      setFormData((prev) => ({ ...prev, [name]: value }));
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    const leadData: LeadCreate = {
      name: formData.name,
      email: formData.email,
      phone: formData.phone,
      source: source,
      company_size: formData.company_size,
      status: "DEMO_BOOKED",
    };

    await leadService.createLead(leadData);
    setSubmitted(true);
  };

  if (submitted) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-brand-softer via-surface to-white flex items-center justify-center px-4">
        <div className="bg-white/85 backdrop-blur rounded-2xl shadow-card border border-brand/15 p-8 max-w-md text-center space-y-5">
          <div className="text-6xl">🎉</div>
          <h2 className="text-3xl font-semibold text-ink">Demo Booked!</h2>
          <div className="space-y-2 text-left text-ink/70">
            <p className="font-medium">What happens next:</p>
            <p className="flex items-start gap-2">
              <span>✅</span>
              <span>You'll receive a calendar invite within 5 minutes.</span>
            </p>
            <p className="flex items-start gap-2">
              <span>✅</span>
              <span>
                We'll send you a pre-demo questionnaire (takes 2 minutes).
              </span>
            </p>
            <p className="flex items-start gap-2">
              <span>✅</span>
              <span>
                Our automation specialist will prepare a custom demo tailored to
                your needs.
              </span>
            </p>
          </div>
          <div className="bg-brand-softer/70 border border-brand/20 rounded-2xl p-4">
            <p className="text-sm text-ink/70">
              <strong className="text-ink">Pro tip:</strong> Have examples of
              your current manual processes ready to share during the demo.
              We'll show you exactly how to automate them.
            </p>
          </div>
          <Button onClick={() => navigate("/")}>Return Home</Button>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-brand-softer via-surface to-white">
      <div className="container mx-auto px-4 py-12">
        <div className="max-w-2xl mx-auto">
          {/* Header */}
          <div className="text-center mb-8">
            <h1 className="text-4xl font-semibold text-ink mb-4">
              Book Your Free Automation Demo
            </h1>
            <p className="text-lg text-ink/70">
              See exactly how we can automate your manual processes and save you
              hours every week
            </p>
          </div>

          {/* What to Expect */}
          <div className="bg-white/85 backdrop-blur rounded-2xl shadow-soft border border-brand/15 p-6 mb-8">
            <h2 className="text-2xl font-semibold text-ink mb-4">
              What to Expect in Your Demo:
            </h2>
            <div className="space-y-3">
              <div className="flex items-start gap-3">
                <div className="text-xl">🎯</div>
                <div>
                  <h4 className="font-semibold text-ink">
                    Tailored to Your Needs
                  </h4>
                  <p className="text-sm text-ink/70">
                    We'll focus on YOUR specific pain points and processes
                  </p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <div className="text-xl">💡</div>
                <div>
                  <h4 className="font-semibold text-ink">Live Examples</h4>
                  <p className="text-sm text-ink/70">
                    See real automations in action, not just slides
                  </p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <div className="text-xl">📊</div>
                <div>
                  <h4 className="font-semibold text-ink">ROI Breakdown</h4>
                  <p className="text-sm text-ink/70">
                    We'll calculate exactly how much time and money you'll save
                  </p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <div className="text-xl">🚀</div>
                <div>
                  <h4 className="font-semibold text-ink">Next Steps Plan</h4>
                  <p className="text-sm text-ink/70">
                    Leave with a clear roadmap to get started
                  </p>
                </div>
              </div>
            </div>
          </div>

          {/* Demo Booking Form */}
          <div className="bg-white/90 backdrop-blur rounded-2xl shadow-card border border-brand/15 p-8">
            <h3 className="text-2xl font-semibold text-ink mb-6">
              Book Your Demo
            </h3>
            <form onSubmit={handleSubmit} className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-ink/80 mb-1">
                  Full Name *
                </label>
                <input
                  type="text"
                  name="name"
                  value={formData.name}
                  onChange={handleChange}
                  required
                  className="w-full px-4 py-3 border border-brand/25 rounded-xl bg-white/80 focus:outline-none focus:ring-2 focus:ring-accent"
                  placeholder="John Smith"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-ink/80 mb-1">
                  Email Address *
                </label>
                <input
                  type="email"
                  name="email"
                  value={formData.email}
                  onChange={handleChange}
                  required
                  className="w-full px-4 py-3 border border-brand/25 rounded-xl bg-white/80 focus:outline-none focus:ring-2 focus:ring-accent"
                  placeholder="john@company.com"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-ink/80 mb-1">
                  Phone Number *
                </label>
                <input
                  type="tel"
                  name="phone"
                  value={formData.phone}
                  onChange={handleChange}
                  required
                  className="w-full px-4 py-3 border border-brand/25 rounded-xl bg-white/80 focus:outline-none focus:ring-2 focus:ring-accent"
                  placeholder="+1 (555) 123-4567"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-ink/80 mb-1">
                  Company Size
                </label>
                <input
                  type="number"
                  name="company_size"
                  value={formData.company_size || ""}
                  onChange={handleChange}
                  className="w-full px-4 py-3 border border-brand/25 rounded-xl bg-white/80 focus:outline-none focus:ring-2 focus:ring-accent"
                  placeholder="Number of employees"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-ink/80 mb-1">
                  Preferred Date
                </label>
                <input
                  type="date"
                  name="preferred_date"
                  value={formData.preferred_date}
                  onChange={handleChange}
                  min={new Date().toISOString().split("T")[0]}
                  className="w-full px-4 py-3 border border-brand/25 rounded-xl bg-white/80 focus:outline-none focus:ring-2 focus:ring-accent"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-ink/80 mb-1">
                  Preferred Time
                </label>
                <select
                  name="preferred_time"
                  value={formData.preferred_time}
                  onChange={handleChange}
                  className="w-full px-4 py-3 border border-brand/25 rounded-xl bg-white/80 focus:outline-none focus:ring-2 focus:ring-accent"
                >
                  <option value="">Select a time</option>
                  <option value="09:00">9:00 AM</option>
                  <option value="10:00">10:00 AM</option>
                  <option value="11:00">11:00 AM</option>
                  <option value="13:00">1:00 PM</option>
                  <option value="14:00">2:00 PM</option>
                  <option value="15:00">3:00 PM</option>
                  <option value="16:00">4:00 PM</option>
                </select>
              </div>

              <div>
                <label className="block text-sm font-medium text-ink/80 mb-1">
                  What's your biggest automation challenge? *
                </label>
                <textarea
                  name="pain_point"
                  value={formData.pain_point}
                  onChange={handleChange}
                  required
                  rows={3}
                  className="w-full px-4 py-3 border border-brand/25 rounded-xl bg-white/80 focus:outline-none focus:ring-2 focus:ring-accent"
                  placeholder="e.g., We spend 10 hours/week manually entering data into our CRM..."
                />
              </div>

              <Button type="submit" className="w-full py-3 text-lg">
                Book My Free Demo
              </Button>

              <p className="text-xs text-ink/60 text-center">
                30-minute session • No commitment required • Free automation
                audit included
              </p>
            </form>
          </div>

          {/* Trust Signals */}
          <div className="mt-8 text-center">
            <p className="text-sm text-ink/60 mb-2">
              ⭐⭐⭐⭐⭐ 4.9/5 from 200+ demos
            </p>
            <p className="text-xs text-ink/50">
              Average time saved after implementation: 15 hours/week
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};
