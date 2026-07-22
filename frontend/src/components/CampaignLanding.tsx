import React, { useState } from "react";
import { useNavigate, Link } from "react-router-dom";
import { LeadForm } from "./LeadForm";
import { Button } from "./Button";
import { Icon, IconName } from "./Icon";
import { leadService } from "../services/leadService";
import { LeadCreate } from "../types/Lead";

export interface CampaignLandingProps {
  /** Lead source recorded against every submission from this page. */
  source: string;
  eyebrow: string;
  headline: React.ReactNode;
  subhead: string;
  /** What's going wrong today — stated plainly, no scare copy. */
  problems: { title: string; body: string }[];
  /** What the automation does about it. */
  solutions: { icon: IconName; title: string; body: string }[];
  formTitle: string;
  formBlurb: string;
  confirmation: { title: string; body: string };
}

export const CampaignLanding: React.FC<CampaignLandingProps> = ({
  source,
  eyebrow,
  headline,
  subhead,
  problems,
  solutions,
  formTitle,
  formBlurb,
  confirmation,
}) => {
  const navigate = useNavigate();
  const [submitted, setSubmitted] = useState(false);

  const handleSubmit = async (leadData: LeadCreate) => {
    // LeadForm surfaces any error this throws.
    await leadService.createLead({ ...leadData, source });
    setSubmitted(true);
  };

  if (submitted) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-canvas px-4 py-12">
        <div className="w-full max-w-md animate-rise-in rounded-xl border border-line bg-card p-8 shadow-card">
          <span className="flex h-11 w-11 items-center justify-center rounded-full bg-moss/15 text-moss">
            <Icon name="check" size={22} strokeWidth={2} />
          </span>
          <h2 className="mt-5 font-display text-2xl font-semibold tracking-tight text-ink">
            {confirmation.title}
          </h2>
          <p className="mt-2 text-sm leading-relaxed text-ink-soft">
            {confirmation.body}
          </p>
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
      {/* Hero */}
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
        <div className="relative mx-auto max-w-4xl px-6 py-6">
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

          <div className="py-16">
            <p className="font-mono text-xs uppercase tracking-widest text-signal-soft">
              {eyebrow}
            </p>
            <h1 className="mt-4 max-w-2xl font-display text-[2.5rem] font-semibold leading-[1.08] tracking-tight text-white sm:text-[3rem]">
              {headline}
            </h1>
            <p className="mt-5 max-w-xl text-[15px] leading-relaxed text-white/55">
              {subhead}
            </p>
            <a
              href="#request"
              className="mt-8 inline-flex items-center gap-2 rounded-lg bg-signal px-6 py-3 text-sm font-semibold text-white shadow-signal transition hover:bg-signal-deep"
            >
              Request the audit
              <Icon name="chevron-right" size={16} />
            </a>
          </div>
        </div>
      </div>

      <div className="mx-auto max-w-4xl px-6 py-14">
        {/* Problems */}
        <section>
          <p className="eyebrow">What's happening now</p>
          <div className="mt-4 grid gap-4 md:grid-cols-3">
            {problems.map((item, i) => (
              <div
                key={item.title}
                className="animate-rise-in rounded-xl border border-line bg-card p-5 shadow-soft"
                style={{ animationDelay: `${i * 70}ms` }}
              >
                {/* Hairline in the tier-C grey: a problem, not an alarm. */}
                <span className="block h-0.5 w-8 rounded-full bg-tier-c" />
                <h3 className="mt-3 text-sm font-semibold text-ink">
                  {item.title}
                </h3>
                <p className="mt-1.5 text-sm leading-relaxed text-haze">
                  {item.body}
                </p>
              </div>
            ))}
          </div>
        </section>

        {/* Solutions */}
        <section className="mt-12">
          <p className="eyebrow">What we automate</p>
          <div className="mt-4 grid gap-4 sm:grid-cols-2">
            {solutions.map((item) => (
              <div
                key={item.title}
                className="flex gap-4 rounded-xl border border-line bg-card p-5 shadow-soft"
              >
                <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-brand-softer text-moss">
                  <Icon name={item.icon} size={17} />
                </span>
                <div>
                  <h3 className="text-sm font-semibold text-ink">
                    {item.title}
                  </h3>
                  <p className="mt-1 text-sm leading-relaxed text-haze">
                    {item.body}
                  </p>
                </div>
              </div>
            ))}
          </div>
        </section>

        {/* Form */}
        <section
          id="request"
          className="mt-12 scroll-mt-8 rounded-xl border border-line bg-card p-6 shadow-card sm:p-8"
        >
          <p className="eyebrow">Free audit</p>
          <h2 className="mt-1 font-display text-2xl font-semibold tracking-tight text-ink">
            {formTitle}
          </h2>
          <p className="mt-2 max-w-lg text-sm text-haze">{formBlurb}</p>
          <div className="mt-6">
            <LeadForm onSubmit={handleSubmit} />
          </div>
        </section>
      </div>

      <div className="border-t border-line">
        <div className="mx-auto max-w-4xl px-6 py-8">
          <p className="font-mono text-[11px] uppercase tracking-widest text-haze">
            Client Acquisition Platform
          </p>
        </div>
      </div>
    </div>
  );
};
