import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useLogin } from "../hooks/useAuthQuery";
import { Button } from "../components/Button";
import { Icon } from "../components/Icon";
import { TierMeter } from "../components/TierMeter";

export const LoginPage: React.FC = () => {
  const navigate = useNavigate();
  const loginMutation = useLogin();
  const [credentials, setCredentials] = useState({ email: "", password: "" });

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await loginMutation.mutateAsync(credentials);
      navigate("/dashboard");
    } catch (err) {
      // Error surfaced by the mutation below.
    }
  };

  const inputClass =
    "w-full rounded-lg border border-line bg-canvas px-4 py-3 text-ink transition focus:border-signal focus:outline-none focus:ring-2 focus:ring-signal/20";

  return (
    <div className="flex min-h-screen bg-canvas">
      {/* Brand panel — the signature moment */}
      <div className="relative hidden w-[46%] overflow-hidden bg-chrome lg:flex lg:flex-col lg:justify-between lg:p-12">
        {/* Ambient signal grid */}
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
          className="pointer-events-none absolute -right-24 -top-24 h-72 w-72 rounded-full blur-3xl"
          style={{ background: "rgba(236,91,41,0.28)" }}
          aria-hidden="true"
        />

        <div className="relative flex items-center gap-2.5">
          <span className="flex h-9 w-9 items-center justify-center rounded-md bg-signal">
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

        <div className="relative max-w-md">
          <p className="font-mono text-xs uppercase tracking-widest text-signal-soft">
            Prospecting, tiered
          </p>
          <h1 className="mt-4 font-display text-[2.6rem] font-semibold leading-[1.08] tracking-tight text-white">
            Find the signal
            <br />
            in the noise.
          </h1>
          <p className="mt-5 text-[15px] leading-relaxed text-white/55">
            Discover, qualify, and rank real decision-makers into A / B / C
            tiers — so your team works the hottest leads first.
          </p>

          <div className="mt-9 space-y-3">
            {[
              { name: "Jane Cole", role: "VP Sales · Northwind", score: 92 },
              { name: "Ravi Shah", role: "Founder · Loopcraft", score: 71 },
              { name: "M. Okafor", role: "Ops Lead · Bytehaus", score: 48 },
            ].map((row) => (
              <div
                key={row.name}
                className="flex items-center justify-between rounded-lg border border-white/10 bg-white/[0.04] px-4 py-3"
              >
                <div>
                  <p className="text-sm font-semibold text-white">{row.name}</p>
                  <p className="font-mono text-[11px] uppercase tracking-wider text-white/40">
                    {row.role}
                  </p>
                </div>
                <TierMeter score={row.score} size="md" animate />
              </div>
            ))}
          </div>
        </div>

        <p className="relative font-mono text-[11px] uppercase tracking-widest text-white/30">
          Client Acquisition Platform
        </p>
      </div>

      {/* Form panel */}
      <div className="flex flex-1 items-center justify-center px-6 py-12">
        <div className="w-full max-w-sm animate-rise-in">
          <div className="mb-8">
            <p className="font-mono text-xs uppercase tracking-widest text-haze">
              Welcome back
            </p>
            <h2 className="mt-2 font-display text-3xl font-semibold tracking-tight text-ink">
              Sign in
            </h2>
          </div>

          {loginMutation.isError && (
            <div className="mb-5 flex items-start gap-2 rounded-lg border border-signal/25 bg-signal/[0.06] px-4 py-3 text-sm text-signal-deep">
              <span className="mt-0.5 font-mono text-xs">!</span>
              <span>
                {(loginMutation.error as any)?.response?.data?.detail ||
                  "That email and password don't match. Try again."}
              </span>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-5">
            <div>
              <label className="mb-1.5 block font-mono text-[11px] font-semibold uppercase tracking-widest text-ink-soft">
                Email
              </label>
              <input
                type="email"
                value={credentials.email}
                onChange={(e) =>
                  setCredentials({ ...credentials, email: e.target.value })
                }
                required
                autoFocus
                placeholder="you@company.com"
                className={inputClass}
              />
            </div>

            <div>
              <label className="mb-1.5 block font-mono text-[11px] font-semibold uppercase tracking-widest text-ink-soft">
                Password
              </label>
              <input
                type="password"
                value={credentials.password}
                onChange={(e) =>
                  setCredentials({ ...credentials, password: e.target.value })
                }
                required
                placeholder="••••••••"
                className={inputClass}
              />
            </div>

            <Button
              type="submit"
              disabled={loginMutation.isPending}
              className="w-full"
            >
              {loginMutation.isPending ? "Signing in…" : "Sign in"}
              {!loginMutation.isPending && (
                <Icon name="chevron-right" size={16} />
              )}
            </Button>
          </form>

          <div className="mt-8 rounded-lg border border-dashed border-line bg-brand-softer/40 p-4">
            <p className="font-mono text-[10px] font-semibold uppercase tracking-widest text-haze">
              Demo access
            </p>
            <div className="mt-2 space-y-1 font-mono text-xs text-ink-soft">
              <p>admin@example.com · admin123</p>
              <p>sales@example.com · sales123</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
