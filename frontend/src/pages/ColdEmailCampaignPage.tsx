import React, { useState } from "react";
import { Sidebar } from "../components/Sidebar";
import { Button } from "../components/Button";
import { useLeads } from "../hooks/useLeadsQuery";
import { aiService } from "../services/aiService";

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
    if (selectedLeads.length === leads.length) {
      setSelectedLeads([]);
    } else {
      setSelectedLeads(leads.map((l) => l.id));
    }
  };

  const handleSendCampaign = async () => {
    if (selectedLeads.length === 0 || !subject || !emailTemplate) {
      alert("Please select leads and fill in all fields");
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
    <div className="flex min-h-screen bg-surface">
      <Sidebar />
      <div className="flex-1 p-4 lg:p-10 space-y-6 max-w-full overflow-x-hidden">
        <div>
          <h1 className="text-3xl font-semibold text-ink">
            Cold Email Campaign
          </h1>
          <p className="text-ink/70 mt-2">
            Create and send personalized email campaigns to your leads
          </p>
        </div>

        <div className="grid lg:grid-cols-2 gap-6">
          {/* Lead Selection */}
          <div className="bg-white/90 backdrop-blur rounded-2xl shadow-card border border-brand/15 p-6">
            <div className="flex justify-between items-center mb-4">
              <h2 className="text-xl font-semibold text-ink">
                Select Leads ({selectedLeads.length} selected)
              </h2>
              <Button variant="secondary" onClick={selectAll}>
                {selectedLeads.length === leads.length
                  ? "Deselect All"
                  : "Select All"}
              </Button>
            </div>
            <div className="space-y-2 max-h-[600px] overflow-y-auto">
              {leads.map((lead) => (
                <div
                  key={lead.id}
                  onClick={() => toggleLead(lead.id)}
                  className={`p-3 border rounded-lg cursor-pointer transition-all ${
                    selectedLeads.includes(lead.id)
                      ? "bg-accent/20 border-accent"
                      : "bg-white border-brand/20 hover:border-brand/40"
                  }`}
                >
                  <div className="flex items-center gap-3">
                    <input
                      type="checkbox"
                      checked={selectedLeads.includes(lead.id)}
                      onChange={() => {}}
                      className="w-4 h-4 text-accent"
                    />
                    <div className="flex-1">
                      <p className="font-medium text-ink">{lead.name}</p>
                      <p className="text-sm text-ink/60">{lead.email}</p>
                    </div>
                    <span className="text-xs px-2 py-1 bg-brand/20 rounded">
                      Score: {lead.lead_score}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Campaign Setup */}
          <div className="space-y-6">
            <div className="bg-white/90 backdrop-blur rounded-2xl shadow-card border border-brand/15 p-6 space-y-4">
              <h2 className="text-xl font-semibold text-ink">
                Campaign Details
              </h2>

              <div>
                <label className="block text-sm font-medium text-ink/70 mb-2">
                  Campaign Name
                </label>
                <input
                  type="text"
                  value={campaignName}
                  onChange={(e) => setcampaignName(e.target.value)}
                  placeholder="e.g., Q4 Outreach Campaign"
                  className="w-full px-4 py-2 border border-brand/30 rounded-lg focus:outline-none focus:ring-2 focus:ring-accent"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-ink/70 mb-2">
                  Email Subject
                </label>
                <input
                  type="text"
                  value={subject}
                  onChange={(e) => setSubject(e.target.value)}
                  placeholder="Use {{name}} for personalization"
                  className="w-full px-4 py-2 border border-brand/30 rounded-lg focus:outline-none focus:ring-2 focus:ring-accent"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-ink/70 mb-2">
                  Email Template
                </label>
                <textarea
                  value={emailTemplate}
                  onChange={(e) => setEmailTemplate(e.target.value)}
                  placeholder="Hi {{name}},&#10;&#10;I noticed you're from {{company}}...&#10;&#10;Available variables: {{name}}, {{email}}, {{company}}, {{source}}"
                  className="w-full px-4 py-3 border border-brand/30 rounded-lg focus:outline-none focus:ring-2 focus:ring-accent min-h-[300px] font-mono text-sm"
                />
              </div>

              <div className="pt-4 border-t border-brand/20">
                <Button
                  onClick={handleSendCampaign}
                  disabled={sending || selectedLeads.length === 0}
                  className="w-full"
                >
                  {sending
                    ? "Sending Campaign..."
                    : `Send to ${selectedLeads.length} Lead${
                        selectedLeads.length === 1 ? "" : "s"
                      }`}
                </Button>
              </div>
            </div>

            {/* Preview */}
            {selectedLeadsData.length > 0 && (
              <div className="bg-white/90 backdrop-blur rounded-2xl shadow-card border border-brand/15 p-6">
                <h3 className="text-lg font-semibold text-ink mb-3">
                  Preview (First Lead)
                </h3>
                <div className="bg-brand-softer/30 p-4 rounded-lg space-y-2">
                  <div>
                    <span className="text-xs font-medium text-ink/60">
                      Subject:
                    </span>
                    <p className="text-sm text-ink">
                      {subject.replace("{{name}}", selectedLeadsData[0].name)}
                    </p>
                  </div>
                  <div>
                    <span className="text-xs font-medium text-ink/60">
                      Body:
                    </span>
                    <p className="text-sm text-ink whitespace-pre-wrap">
                      {emailTemplate
                        .replace(/{{name}}/g, selectedLeadsData[0].name)
                        .replace(/{{email}}/g, selectedLeadsData[0].email)
                        .replace(/{{source}}/g, selectedLeadsData[0].source)}
                    </p>
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Results */}
        {result && (
          <div className="bg-white/90 backdrop-blur rounded-2xl shadow-card border border-brand/15 p-6">
            <h3 className="text-lg font-semibold text-ink mb-4">
              Campaign Results
            </h3>
            <div className="bg-green-50 border border-green-200 text-green-700 p-4 rounded-lg">
              <p className="font-medium">✓ Campaign sent successfully!</p>
              <pre className="mt-2 text-sm whitespace-pre-wrap">
                {JSON.stringify(result, null, 2)}
              </pre>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
