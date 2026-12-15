import React from "react";
import { Icon } from "./Icon";

// Pillar-3 differentiator (Lead_Goal.md): a live-crawl architecture scrapes at
// request time, so "when was this captured" is a claim the incumbents — who
// refresh curated databases every ~6 weeks while contact data decays ~30%/yr —
// structurally can't match. This surfaces that claim per lead.

// Sources whose lead was captured live at request time. Anything else — a
// manual entry, a CSV upload, an inbound form, or a curated database like
// Apollo/LinkedIn (the very incumbents pillar 3 contrasts against) — was not
// scraped live, so the freshness framing would overclaim and we fall back to
// "Added".
const SCRAPED_SOURCES = new Set([
  "google_maps",
  "google_search",
  "web_search",
  "web_scraper",
]);

// Incumbents' typical refresh cadence. Past this, we say so rather than imply
// data stays fresh forever — honesty is the whole point of the claim.
const STALE_AFTER_DAYS = 42;

function daysBetween(from: Date, to: Date): number {
  return Math.floor((to.getTime() - from.getTime()) / 86_400_000);
}

function relative(days: number, createdAt: Date): string {
  if (days <= 0) {
    const hours = Math.floor((Date.now() - createdAt.getTime()) / 3_600_000);
    if (hours <= 0) return "just now";
    return `${hours}h ago`;
  }
  if (days === 1) return "yesterday";
  if (days < 7) return `${days}d ago`;
  const weeks = Math.floor(days / 7);
  if (weeks < 8) return `${weeks}w ago`;
  const months = Math.floor(days / 30);
  return `${months}mo ago`;
}

export const FreshnessBadge: React.FC<{
  createdAt: string;
  source: string;
  className?: string;
}> = ({ createdAt, source, className = "" }) => {
  const created = new Date(createdAt);
  const days = daysBetween(created, new Date());
  const scraped = SCRAPED_SOURCES.has(source.toLowerCase());
  const stale = days > STALE_AFTER_DAYS;

  const verb = scraped ? "Scraped fresh" : "Added";
  const when = relative(days, created);
  const absolute = created.toLocaleString();

  // Fresh scraped lead → moss. Aging past the refresh window → signal (amber),
  // with a nudge that it can be re-scraped.
  const tone = stale
    ? "border-signal/30 bg-signal/5 text-signal-deep"
    : scraped
    ? "border-moss/30 bg-moss/10 text-moss"
    : "border-line bg-brand-softer/50 text-ink-soft";

  const label = stale
    ? `${verb} ${when} · may be stale`
    : `${verb} · ${when}`;

  return (
    <span
      title={absolute}
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] font-medium ${tone} ${className}`}
    >
      <Icon name={stale ? "alert" : "refresh"} size={12} className="shrink-0" />
      {label}
    </span>
  );
};
