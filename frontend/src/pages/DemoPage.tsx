import React, { useState } from "react";
import { useNavigate, useSearchParams, Link } from "react-router-dom";
import { Button } from "../components/Button";
import { Icon, IconName } from "../components/Icon";
import { leadService } from "../services/leadService";
import { LeadCreate } from "../types/Lead";

const EXPECTATIONS: { icon: IconName; title: string; body: string }[] = [
  {
    icon: "target",
    title: "Built around your work",
    body: "We walk through the processes you actually run, not a generic deck.",
  },
  {
    icon: "play",
    title: "Live, not slides",
    body: "You'll watch real automations run end to end.",
  },
  {
    icon: "analytics",
    title: "The numbers",
    body: "We work out the hours and cost each automation gives back.",
  },
  {
    icon: "trend-up",
    title: "A plan to start",
    body: "You leave with a sequenced roadmap, whether or not you buy.",
  },
];

const TIMES = [
  { value: "09:00", label: "9:00 AM" },
  { value: "10:00", label: "10:00 AM" },
  { value: "11:00", label: "11:00 AM" },
  { value: "13:00", label: "1:00 PM" },
  { value: "14:00", label: "2:00 PM" },
  { value: "15:00", label: "3:00 PM" },
  { value: "16:00", label: "4:00 PM" },
];

export const DemoPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const [submitted, setSubmitted] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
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
    setSubmitting(true);
    setError(null);

    const leadData: LeadCreate = {
      name: formData.name,
      email: formData.email,
      phone: formData.phone,
      source: source,
      company_size: formData.company_size,
      status: "DEMO_BOOKED",
    };

    try {
      await leadService.createLead(leadData);
      setSubmitted(true);
    } catch (err: any) {
      setError(
        err?.response?.data?.detail ||
          "That didn't go through. Check your details and try again."
      );
    } finally {
      setSubmitting(false);
    }
  };

  if (submitted) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-canvas px-4 py-12">
        <div className="w-full max-w-md animate-rise-in rounded-xl border border-line bg-card p-8 shadow-card">
          <span className="flex h-11 w-11 items-center justify-center rounded-full bg-moss/15 text-moss">
            <Icon name="check" size={22} strokeWidth={2} />
          </span>
          <h2 className="mt-5 font-display text-3xl font-semibold tracking-tight text-ink">
            You're booked.
          </h2>
          <p className="mt-2 text-sm text-haze">
            Here's what happens between now and the call.
          </p>

          <ol className="mt-6 space-y-4">
            {[
              "A calendar invite arrives within five minutes.",
              "We send a short questionnaire — two minutes, tops.",
              "Your specialist builds the demo around your answers.",
            ].map((step, i) => (
              <li key={i} className="flex gap-3">
                <span className="mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-brand-softer font-mono text-[11px] font-semibold text-moss">
                  {i + 1}
                </span>
                <span className="text-sm text-ink-soft">{step}</span>
              </li>
            ))}
          </ol>

          <div className="mt-6 rounded-lg border border-dashed border-line bg-brand-softer/40 p-4">
            <p className="eyebrow">Come prepared</p>
            <p className="mt-1.5 text-sm text-ink-soft">
              Bring an example of a process you run by hand today. We'll
              automate it live on the call.
            </p>
          </div>

          <div className="mt-6">
            <Button onClick={() => navigate("/")} className="w-full">
              Back to home
            </Button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-canvas">
      {/* Header band */}
      <div className="relative overflow-hidden bg-chrome">
        <div
          className="pointer-events-none absolute inset-0 opacity-[0.06]"
          style={{
            backgroundImage:
              "linear-gradient(#fff 1px, transparent 1px), linear-gradient(90deg, #fff 1px, transparent 1px)",
            backgroundSize: "34px 34px",
          }}
          aria-hidden="true"
        />
        <div
          className="pointer-events-none absolute -right-32 -top-32 h-80 w-80 rounded-full blur-3xl"
          style={{ background: "rgba(236,91,41,0.24)" }}
          aria-hidden="true"
        />
        <div className="relative mx-auto max-w-3xl px-6 py-6">
          <Link to="/" className="inline-flex items-center gap-2.5">
            <span className="flex h-9 w-9 items-center justify-center rounded-md bg-signal text-white">
              <Icon name="signal" size={20} strokeWidth={2} />
            </span>
            <div className="leading-tight text-white">
              <span className="block font-display text-base font-semibold tracking-tight">
                Signal
              </span>
              <span className="font-mono text-[10px] uppercase tracking-widest text-white/40">
                Lead Engine
              </span>
            </div>
          </Link>

          <div className="py-14">
            <p className="font-mono text-xs uppercase tracking-widest text-signal-soft">
              30 minutes · no commitment
            </p>
            <h1 className="mt-4 max-w-xl font-display text-[2.5rem] font-semibold leading-[1.08] tracking-tight text-white">
              See it run on your own process.
            </h1>
            <p className="mt-4 max-w-lg text-[15px] leading-relaxed text-white/55">
              Pick a time and tell us what you're doing by hand. We'll build the
              demo around it.
            </p>
          </div>
        </div>
      </div>

      <div className="mx-auto max-w-3xl px-6 py-12">
        {/* What to expect */}
        <section>
          <p className="eyebrow">On the call</p>
          <div className="mt-4 grid gap-4 sm:grid-cols-2">
            {EXPECTATIONS.map((item) => (
              <div
                key={item.title}
                className="rounded-xl border border-line bg-card p-5 shadow-soft"
              >
                <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-brand-softer text-moss">
                  <Icon name={item.icon} size={17} />
                </span>
                <h3 className="mt-3 text-sm font-semibold text-ink">
                  {item.title}
                </h3>
                <p className="mt-1 text-sm text-haze">{item.body}</p>
              </div>
            ))}
          </div>
        </section>

        {/* Form */}
        <section className="mt-10 rounded-xl border border-line bg-card p-6 shadow-card sm:p-8">
          <p className="eyebrow">Book it</p>
          <h2 className="mt-1 font-display text-2xl font-semibold tracking-tight text-ink">
            Pick a time
          </h2>

          <form onSubmit={handleSubmit} className="mt-6 space-y-5">
            {error && (
              <div className="flex items-start gap-2 rounded-lg border border-signal/30 bg-signal/5 px-4 py-3 text-sm text-signal-deep">
                <Icon name="alert" size={15} className="mt-0.5 shrink-0" />
                <span>{error}</span>
              </div>
            )}

            <div className="grid gap-5 sm:grid-cols-2">
              <div>
                <label className="field-label" htmlFor="demo-name">
                  Full name
                </label>
                <input
                  id="demo-name"
                  type="text"
                  name="name"
                  value={formData.name}
                  onChange={handleChange}
                  required
                  placeholder="Jane Okafor"
                  className="field-input"
                />
              </div>

              <div>
                <label className="field-label" htmlFor="demo-email">
                  Work email
                </label>
                <input
                  id="demo-email"
                  type="email"
                  name="email"
                  value={formData.email}
                  onChange={handleChange}
                  required
                  placeholder="jane@company.com"
                  className="field-input"
                />
              </div>

              <div>
                <label className="field-label" htmlFor="demo-phone">
                  Phone
                </label>
                <input
                  id="demo-phone"
                  type="tel"
                  name="phone"
                  value={formData.phone}
                  onChange={handleChange}
                  required
                  placeholder="+1 555 0100"
                  className="field-input"
                />
              </div>

              <div>
                <label className="field-label" htmlFor="demo-size">
                  Company size — optional
                </label>
                <input
                  id="demo-size"
                  type="number"
                  name="company_size"
                  value={formData.company_size || ""}
                  onChange={handleChange}
                  min="1"
                  placeholder="Employees"
                  className="field-input tnum"
                />
              </div>

              <div>
                <label className="field-label" htmlFor="demo-date">
                  Preferred date
                </label>
                <input
                  id="demo-date"
                  type="date"
                  name="preferred_date"
                  value={formData.preferred_date}
                  onChange={handleChange}
                  min={new Date().toISOString().split("T")[0]}
                  className="field-input"
                />
              </div>

              <div>
                <label className="field-label" htmlFor="demo-time">
                  Preferred time
                </label>
                <select
                  id="demo-time"
                  name="preferred_time"
                  value={formData.preferred_time}
                  onChange={handleChange}
                  className="field-input"
                >
                  <option value="">Any time</option>
                  {TIMES.map((t) => (
                    <option key={t.value} value={t.value}>
                      {t.label}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div>
              <label className="field-label" htmlFor="demo-pain">
                What are you doing by hand right now?
              </label>
              <textarea
                id="demo-pain"
                name="pain_point"
                value={formData.pain_point}
                onChange={handleChange}
                required
                rows={3}
                placeholder="We re-type form submissions into the CRM — about 10 hours a week."
                className="field-input resize-none"
              />
            </div>

            <Button type="submit" disabled={submitting} className="w-full">
              {submitting ? "Booking…" : "Book my demo"}
              {!submitting && <Icon name="chevron-right" size={16} />}
            </Button>

            <p className="text-center font-mono text-[11px] uppercase tracking-wider text-haze">
              30 minutes · no commitment · audit included
            </p>
          </form>
        </section>
      </div>
    </div>
  );
};
