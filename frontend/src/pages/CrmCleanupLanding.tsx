import React from "react";
import { CampaignLanding } from "../components/CampaignLanding";

export const CrmCleanupLanding: React.FC = () => (
  <CampaignLanding
    source="crm_cleanup_landing"
    eyebrow="CRM cleanup"
    headline={
      <>
        Nobody trusts
        <br />
        the CRM anymore.
      </>
    }
    subhead="Once the data goes bad, people work around it — and the CRM stops being the source of truth. We'll audit what's in yours and automate the cleanup."
    problems={[
      {
        title: "The same contact, five times",
        body: "Duplicates pile up and nobody knows which record is current.",
      },
      {
        title: "Contacts nobody has touched in years",
        body: "Dead records inflate your counts and skew every report.",
      },
      {
        title: "Half-filled fields",
        body: "Missing titles, stale companies, and email addresses that bounce.",
      },
    ]}
    solutions={[
      {
        icon: "copy",
        title: "Merge duplicates",
        body: "Match records across fields and merge them onto the surviving one.",
      },
      {
        icon: "sparkle",
        title: "Fill the gaps",
        body: "Complete missing fields from verified sources rather than guesswork.",
      },
      {
        icon: "filter",
        title: "Tag and segment",
        body: "Classify contacts automatically so lists build themselves.",
      },
      {
        icon: "refresh",
        title: "Keep it clean",
        body: "Cleanup runs on a schedule, so the mess doesn't rebuild itself.",
      },
    ]}
    formTitle="Get your CRM audit"
    formBlurb="Tell us what you're running and roughly how many records are in it. We'll send back a cleanup plan within a day."
    confirmation={{
      title: "Audit requested",
      body: "A specialist will review your CRM setup and send a custom cleanup plan within 24 hours.",
    }}
  />
);
