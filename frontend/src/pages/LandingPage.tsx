import React from "react";
import { Link } from "react-router-dom";
import { Icon, IconName } from "../components/Icon";
import { TierMeter, Tier } from "../components/TierMeter";

// The hero device: the product's actual thesis is that leads arrive unsorted
// and leave ranked, so the hero shows exactly that — a board of real-looking
// prospects already tiered A / B / C.
const BOARD: { name: string; role: string; score: number; why: string }[] = [
  {
    name: "Jane Cole",
    role: "VP Sales · Northwind",
    score: 92,
    why: "Hiring 4 SDRs, renewal in 60 days",
  },
  {
    name: "Ravi Shah",
    role: "Founder · Loopcraft",
    score: 71,
    why: "Series A closed, no CRM owner",
  },
  {
    name: "M. Okafor",
    role: "Ops Lead · Bytehaus",
    score: 48,
    why: "Fits profile, no buying signal yet",
  },
];

const CAPABILITIES: {
  icon: IconName;
  title: string;
  body: string;
}[] = [
  {
    icon: "globe",
    title: "Discover",
    body: "Search the web and connected platforms at once, and pull real decision-makers into one list.",
  },
  {
    icon: "signal",
    title: "Rank",
    body: "Every lead lands scored and sorted into tiers, so the hottest work sits at the top of the queue.",
  },
  {
    icon: "campaigns",
    title: "Reach out",
    body: "Draft the message, run the sequence, and route every reply back to your inbox and Telegram.",
  },
];

export const LandingPage: React.FC = () => {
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
          className="pointer-events-none absolute -right-40 -top-40 h-[28rem] w-[28rem] rounded-full blur-3xl"
          style={{ background: "rgba(236,91,41,0.26)" }}
          aria-hidden="true"
        />

        <div className="relative mx-auto max-w-6xl px-6 py-6">
          {/* Nav */}
          <nav className="flex items-center justify-between">
            <div className="flex items-center gap-2.5">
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
            </div>
            <div className="flex items-center gap-2">
              <Link
                to="/demo"
                className="rounded-lg px-4 py-2 font-mono text-[11px] uppercase tracking-widest text-white/60 transition hover:text-white"
              >
                Demo
              </Link>
              <Link
                to="/login"
                className="rounded-lg bg-signal px-4 py-2.5 text-sm font-semibold text-white shadow-signal transition hover:bg-signal-deep"
              >
                Sign in
              </Link>
            </div>
          </nav>

          {/* Thesis */}
          <div className="grid items-center gap-12 py-20 lg:grid-cols-2 lg:py-28">
            <div className="max-w-xl">
              <p className="font-mono text-xs uppercase tracking-widest text-signal-soft">
                Prospecting, tiered
              </p>
              <h1 className="mt-5 font-display text-[2.75rem] font-semibold leading-[1.06] tracking-tight text-white sm:text-[3.5rem]">
                Find the signal
                <br />
                in the noise.
              </h1>
              <p className="mt-6 max-w-md text-[15px] leading-relaxed text-white/55">
                Most pipelines are a flat list sorted by whoever came in last.
                Signal ranks every lead A, B, or C the moment it arrives — so
                your team spends the morning on the ones worth calling.
              </p>

              <div className="mt-9 flex flex-wrap gap-3">
                <Link
                  to="/login"
                  className="inline-flex items-center gap-2 rounded-lg bg-signal px-6 py-3 text-sm font-semibold text-white shadow-signal transition hover:bg-signal-deep"
                >
                  Start working leads
                  <Icon name="chevron-right" size={16} />
                </Link>
                <Link
                  to="/demo"
                  className="inline-flex items-center gap-2 rounded-lg border border-white/15 px-6 py-3 text-sm font-semibold text-white/80 transition hover:border-white/30 hover:text-white"
                >
                  See a live demo
                </Link>
              </div>
            </div>

            {/* The board */}
            <div className="rounded-xl border border-white/10 bg-white/[0.03] p-1.5 backdrop-blur">
              <div className="flex items-center justify-between px-4 py-3">
                <span className="font-mono text-[10px] uppercase tracking-widest text-white/40">
                  Today's queue
                </span>
                <span className="font-mono text-[10px] uppercase tracking-widest text-white/40">
                  Ranked
                </span>
              </div>
              <div className="space-y-1.5">
                {BOARD.map((row, i) => (
                  <div
                    key={row.name}
                    className="animate-rise-in rounded-lg border border-white/10 bg-white/[0.04] px-4 py-3.5"
                    style={{ animationDelay: `${i * 110}ms` }}
                  >
                    <div className="flex items-start justify-between gap-3">
                      <div className="min-w-0">
                        <p className="text-sm font-semibold text-white">
                          {row.name}
                        </p>
                        <p className="mt-0.5 font-mono text-[11px] uppercase tracking-wider text-white/40">
                          {row.role}
                        </p>
                      </div>
                      <TierMeter score={row.score} size="md" animate />
                    </div>
                    <p className="mt-2 text-[13px] text-white/50">{row.why}</p>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Capabilities */}
      <div className="mx-auto max-w-6xl px-6 py-20 lg:py-24">
        <p className="eyebrow">How it works</p>
        <h2 className="mt-3 max-w-lg font-display text-3xl font-semibold tracking-tight text-ink">
          Three things, done properly.
        </h2>

        <div className="mt-10 grid gap-5 md:grid-cols-3">
          {CAPABILITIES.map((cap, i) => (
            <div
              key={cap.title}
              className="group animate-rise-in rounded-xl border border-line bg-card p-6 shadow-soft transition-all duration-300 hover:-translate-y-0.5 hover:shadow-card"
              style={{ animationDelay: `${i * 70}ms` }}
            >
              <span className="flex h-10 w-10 items-center justify-center rounded-lg bg-brand-softer text-moss transition-colors group-hover:bg-signal/10 group-hover:text-signal">
                <Icon name={cap.icon} size={19} />
              </span>
              <h3 className="mt-4 font-display text-lg font-semibold text-ink">
                {cap.title}
              </h3>
              <p className="mt-2 text-sm leading-relaxed text-ink-soft">
                {cap.body}
              </p>
            </div>
          ))}
        </div>
      </div>

      {/* Tier legend — the vocabulary, stated once */}
      <div className="mx-auto max-w-6xl px-6 pb-20">
        <div className="rounded-xl border border-line bg-card p-6 shadow-soft sm:p-8">
          <p className="eyebrow">What the tiers mean</p>
          <div className="mt-5 grid gap-6 sm:grid-cols-3">
            {(
              [
                {
                  tier: "A",
                  head: "Call today",
                  body: "Clear intent and budget. These decide the quarter.",
                },
                {
                  tier: "B",
                  head: "Worth a sequence",
                  body: "Right profile, timing unproven. Nurture them.",
                },
                {
                  tier: "C",
                  head: "Leave to automation",
                  body: "Fits on paper, no signal yet. Check back later.",
                },
              ] as { tier: Tier; head: string; body: string }[]
            ).map((row) => (
              <div key={row.tier}>
                <TierMeter tier={row.tier} size="md" />
                <h3 className="mt-3 text-sm font-semibold text-ink">
                  {row.head}
                </h3>
                <p className="mt-1 text-sm text-haze">{row.body}</p>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Close */}
      <div className="border-t border-line">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-6 py-8">
          <p className="font-mono text-[11px] uppercase tracking-widest text-haze">
            Client Acquisition Platform
          </p>
          <Link
            to="/login"
            className="inline-flex items-center gap-2 font-mono text-[11px] uppercase tracking-widest text-signal transition hover:text-signal-deep"
          >
            Sign in
            <Icon name="chevron-right" size={13} />
          </Link>
        </div>
      </div>
    </div>
  );
};
