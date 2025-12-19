import React from "react";
import { Link } from "react-router-dom";
import { Button } from "../components/Button";

export const LandingPage: React.FC = () => {
  return (
    <div className="relative min-h-screen overflow-hidden">
      <div className="absolute inset-0 -z-10 bg-gradient-to-br from-brand-softer via-surface to-white" />
      <div className="absolute -top-24 -right-24 h-72 w-72 rounded-full bg-brand/30 blur-3xl" />
      <div className="absolute bottom-0 left-0 h-80 w-80 rounded-full bg-accent/20 blur-3xl" />

      <div className="relative container mx-auto px-6 py-20">
        <div className="text-center max-w-4xl mx-auto">
          <span className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-white/70 text-ink/70 shadow-soft backdrop-blur">
            <span className="text-lg">✨</span> Grow smarter with AI-driven lead
            generation
          </span>
          <h1 className="text-5xl md:text-6xl font-semibold text-ink mt-8 mb-6 leading-tight">
            Unify Lead Capture, Automation, and Insights
          </h1>
          <p className="text-lg md:text-xl text-ink/70 mb-10 max-w-3xl mx-auto">
            Build high-intent funnels, orchestrate intelligent follow-ups, and
            track performance effortlessly with a modern workspace designed for
            growth teams.
          </p>

          <div className="flex flex-wrap gap-4 justify-center mb-16">
            <Link to="/login">
              <Button className="px-8 py-3 text-base">Get Started</Button>
            </Link>
            <Link to="/demo">
              <Button variant="secondary" className="px-8 py-3 text-base">
                View Live Demo
              </Button>
            </Link>
          </div>

          <div className="grid md:grid-cols-3 gap-8 mt-20">
            {[
              {
                icon: "📝",
                title: "Lead Capture",
                description:
                  "Launch polished landing pages and embed forms that sync instantly with your CRM.",
              },
              {
                icon: "🤖",
                title: "Automation",
                description:
                  "Trigger personalized journeys and outreach with n8n-powered workflows.",
              },
              {
                icon: "📊",
                title: "Analytics",
                description:
                  "Monitor conversion velocity and pipeline health with real-time analytics.",
              },
            ].map((feature) => (
              <div
                key={feature.title}
                className="bg-white/70 backdrop-blur rounded-2xl shadow-soft border border-brand/15 p-8 text-left hover:shadow-card transition-shadow"
              >
                <div className="text-3xl mb-4">{feature.icon}</div>
                <h3 className="text-lg font-semibold text-ink mb-3">
                  {feature.title}
                </h3>
                <p className="text-sm text-ink/70 leading-relaxed">
                  {feature.description}
                </p>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
