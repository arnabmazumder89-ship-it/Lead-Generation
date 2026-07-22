import React, { useState } from "react";
import { Sidebar } from "../components/Sidebar";
import { Button } from "../components/Button";
import { Icon } from "../components/Icon";
import { TierMeter } from "../components/TierMeter";
import { useLeads } from "../hooks/useLeadsQuery";
import { aiService } from "../services/aiService";

const inputClass =
  "w-full rounded-lg border border-line bg-canvas px-4 py-2.5 text-ink transition focus:border-signal focus:outline-none focus:ring-2 focus:ring-signal/20";
const labelClass =
  "mb-1.5 block font-mono text-[11px] font-semibold uppercase tracking-widest text-ink-soft";

export const ColdEmailCampaignPage: React.FC = () => {
  const { data } = useLeads();
  const leads = data?.leads || [];

  const [selectedLeads, setSelectedLeads] = useState<number[]>([]);
  const [emailTemplate, setEmailTemplate] = useState("");
  const [subject, setSubject] = useState("");
  const [campaignName, setcampaignName] = useState("");
  const [sending, setSending] = useState(false);
  const [result, setResult] = useState<any>(null);

  const toggleLead = (leadId: number) => {
    setSelectedLeads((prev) =>
      prev.includes(leadId)
        ? prev.filter((id) => id !== leadId)
        : [...prev, leadId]
    );
  };

  const selectAll = () => {
    setSelectedLeads(
      selectedLeads.length === leads.length ? [] : leads.map((l) => l.id)
    );
  };

  const handleSendCampaign = async () => {
    if (selectedLeads.length === 0 || !subject || !emailTemplate) {
      alert("Select at least one lead and fill in the subject and template.");
      return;
    }
    setSending(true);
    setResult(null);
    try {
      const response = await aiService.sendColdEmailCampaign({
        lead_ids: selectedLeads,
        email_subject: subject,
        email_template: emailTemplate,
        campaign_name: campaignName || "Untitled Campaign",
      });
      setResult(response);
      setSelectedLeads([]);
      setSubject("");
      setEmailTemplate("");
      setcampaignName("");
    } catch (error) {
      console.error("Error sending campaign:", error);
    } finally {
      setSending(false);
    }
  };

  const selectedLeadsData = leads.filter((l) => selectedLeads.includes(l.id));

  return (
    <div className="flex min-h-screen bg-canvas">
      <Sidebar />
      <main className="max-w-full flex-1 overflow-x-hidden px-5 py-8 lg:px-10">
        <header>
          <p className="font-mono text-[11px] uppercase tracking-widest text-haze">
            Campaigns
          </p>
          <h1 className="mt-2 font-display text-3xl font-semibold tracking-tight text-ink">
            Cold email
          </h1>
          <p className="mt-2 text-sm text-ink-soft">
            Pick your targets, write once, personalize per lead.
          </p>
        </header>

        <div className="mt-8 grid gap-6 lg:grid-cols-2">
          {/* Lead selection */}
          <section className="flex flex-col rounded-xl border border-line bg-card shadow-soft">
            <div className="flex items-center justify-between border-b border-line px-6 py-4">
              <div className="flex items-baseline gap-2">
                <h2 className="font-display text-lg font-semibold text-ink">
                  Recipients
                </h2>
                <span className="font-mono text-xs tnum text-haze">
                  {selectedLeads.length} selected
                </span>
              </div>
              <Button variant="ghost" onClick={selectAll}>
                {selectedLeads.length === leads.length
                  ? "Clear all"
                  : "Select all"}
              </Button>
            </div>
            <div className="max-h-[560px] space-y-2 overflow-y-auto p-4">
              {leads.length === 0 && (
                <p className="px-2 py-8 text-center text-sm text-haze">
                  No leads to select yet.
                </p>
              )}
              {leads.map((lead) => {
                const checked = selectedLeads.includes(lead.id);
                return (
                  <button
                    key={lead.id}
                    type="button"
                    onClick={() => toggleLead(lead.id)}
                    className={`flex w-full items-center gap-3 rounded-lg border px-3 py-2.5 text-left transition-all ${
                      checked
                        ? "border-signal/40 bg-signal/[0.06]"
                        : "border-line bg-card hover:border-moss/40"
                    }`}
                  >
                    <span
                      className={`flex h-5 w-5 shrink-0 items-center justify-center rounded border transition ${
                        checked
                          ? "border-signal bg-signal text-white"
                          : "border-line bg-canvas text-transparent"
                      }`}
                    >
                      <Icon name="chevron-right" size={12} strokeWidth={3} />
                    </span>
                    <div className="min-w-0 flex-1">
                      <p className="truncate text-sm font-semibold text-ink">
                        {lead.name}
                      </p>
                      <p className="truncate font-mono text-[11px] text-haze">
                        {lead.email}
                      </p>
                    </div>
                    <TierMeter score={lead.lead_score} showLabel={false} />
                  </button>
                );
              })}
            </div>
          </section>

          {/* Campaign setup */}
          <div className="space-y-6">
            <section className="space-y-4 rounded-xl border border-line bg-card p-6 shadow-soft">
              <h2 className="font-display text-lg font-semibold text-ink">
                Message
              </h2>
              <div>
                <label className={labelClass}>Campaign name</label>
                <input
                  type="text"
                  value={campaignName}
                  onChange={(e) => setcampaignName(e.target.value)}
                  placeholder="Q4 outreach"
                  className={inputClass}
                />
              </div>
              <div>
                <label className={labelClass}>Subject</label>
                <input
                  type="text"
                  value={subject}
                  onChange={(e) => setSubject(e.target.value)}
                  placeholder="Use {{name}} to personalize"
                  className={inputClass}
                />
              </div>
              <div>
                <label className={labelClass}>Template</label>
                <textarea
                  value={emailTemplate}
                  onChange={(e) => setEmailTemplate(e.target.value)}
                  placeholder={
                    "Hi {{name}},\n\nI noticed {{company}}…\n\nVariables: {{name}}, {{email}}, {{company}}, {{source}}"
                  }
                  className={`${inputClass} min-h-[260px] resize-y font-mono text-[13px]`}
                />
              </div>
              <Button
                onClick={handleSendCampaign}
                disabled={sending || selectedLeads.length === 0}
                className="w-full"
              >
                {sending
                  ? "Sending…"
                  : `Send to ${selectedLeads.length} lead${
                      selectedLeads.length === 1 ? "" : "s"
                    }`}
              </Button>
            </section>

            {/* Preview */}
            {selectedLeadsData.length > 0 && (
              <section className="rounded-xl border border-line bg-card p-6 shadow-soft">
                <div className="mb-3 flex items-center gap-2">
                  <Icon name="search" size={16} className="text-haze" />
                  <h3 className="font-display text-base font-semibold text-ink">
                    Preview
                  </h3>
                  <span className="font-mono text-[11px] uppercase tracking-wider text-haze">
                    {selectedLeadsData[0].name}
                  </span>
                </div>
                <div className="space-y-3 rounded-lg border border-line bg-brand-softer/30 p-4">
                  <div>
                    <span className={labelClass}>Subject</span>
                    <p className="text-sm text-ink">
                      {subject.replace(/{{name}}/g, selectedLeadsData[0].name) ||
                        "—"}
                    </p>
                  </div>
                  <div>
                    <span className={labelClass}>Body</span>
                    <p className="whitespace-pre-wrap text-sm text-ink">
                      {emailTemplate
                        .replace(/{{name}}/g, selectedLeadsData[0].name)
                        .replace(/{{email}}/g, selectedLeadsData[0].email)
                        .replace(/{{source}}/g, selectedLeadsData[0].source) ||
                        "—"}
                    </p>
                  </div>
                </div>
              </section>
            )}
          </div>
        </div>

        {/* Results */}
        {result && (
          <section className="mt-6 rounded-xl border border-moss/30 bg-moss/[0.05] p-6">
            <div className="flex items-center gap-2">
              <span className="flex h-6 w-6 items-center justify-center rounded-full bg-moss text-white">
                <Icon name="chevron-right" size={13} strokeWidth={3} />
              </span>
              <h3 className="font-display text-base font-semibold text-ink">
                Campaign sent
              </h3>
            </div>
            <pre className="mt-3 overflow-x-auto whitespace-pre-wrap rounded-lg bg-card p-4 font-mono text-[13px] text-ink-soft">
              {JSON.stringify(result, null, 2)}
            </pre>
          </section>
        )}
      </main>
    </div>
  );
};
