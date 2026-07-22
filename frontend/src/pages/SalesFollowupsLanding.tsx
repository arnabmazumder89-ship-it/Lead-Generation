import React from "react";
import { CampaignLanding } from "../components/CampaignLanding";

export const SalesFollowupsLanding: React.FC = () => (
  <CampaignLanding
    source="sales_followups_landing"
    eyebrow="Follow-up automation"
    headline={
      <>
        The deal didn't die.
        <br />
        Someone forgot to call.
      </>
    }
    subhead="Most lost pipeline isn't lost to a competitor — it's lost to a follow-up nobody made. We'll map your current process and show you what to automate first."
    problems={[
      {
        title: "Leads go cold",
        body: "A busy week passes, nobody circles back, and the interest is gone.",
      },
      {
        title: "The process lives in your head",
        body: "Spreadsheets, sticky notes, and reminders that get dismissed.",
      },
      {
        title: "No one can see the gap",
        body: "Without a record of who was contacted when, the misses stay invisible.",
      },
    ]}
    solutions={[
      {
        icon: "refresh",
        title: "Scheduled follow-ups",
        body: "Every lead gets the next message on a cadence you set once.",
      },
      {
        icon: "alert",
        title: "Reminders that escalate",
        body: "If a lead goes untouched past its window, it surfaces again.",
      },
      {
        icon: "campaigns",
        title: "Personal at volume",
        body: "Messages pull real detail from the record instead of a mail merge.",
      },
      {
        icon: "analytics",
        title: "A visible record",
        body: "See which leads were contacted, when, and what came back.",
      },
    ]}
    formTitle="Get your follow-up audit"
    formBlurb="Tell us how you work leads today. We'll come back within a day with the sequence we'd automate first and what it should recover."
    confirmation={{
      title: "Request received",
      body: "We'll review how your team handles follow-ups and send a written audit within 24 hours.",
    }}
  />
);
