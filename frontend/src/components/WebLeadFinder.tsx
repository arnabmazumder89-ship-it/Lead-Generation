import React, { useState } from "react";
import { Button } from "./Button";
import { aiService } from "../services/aiService";

interface WebLeadFinderProps {
  onClose: () => void;
}

interface IdealCustomerProfile {
  company_size?: string;
  budget_range?: string;
  industries?: string[];
  job_titles?: string[];
}

interface TargetCompany {
  name: string;
  industry: string;
  estimated_employees: string;
  potential_contact: string;
  why_good_fit: string;
}

interface PlatformSearchResults {
  platforms_searched?: string[];
  results_by_platform?: Record<string, number>;
  total_platform_leads?: number;
  real_leads_found?: boolean;
}

interface ImportInfo {
  batch_id?: string;
  total_discovered?: number;
  saved_to_database?: number;
  skipped_duplicates?: number;
  platforms_used?: string[];
  message?: string;
}

interface WebLeadFinderResult {
  ideal_customer_profile?: IdealCustomerProfile;
  target_companies?: TargetCompany[];
  search_strategies?: string[];
  value_propositions?: string[];
  outreach_channels?: string[];
  platform_search_results?: PlatformSearchResults;
  import_info?: ImportInfo;
  message?: string;
}

const emptyResults: WebLeadFinderResult = {
  ideal_customer_profile: undefined,
  target_companies: [],
  search_strategies: [],
  value_propositions: [],
  outreach_channels: [],
  platform_search_results: undefined,
  import_info: undefined,
};

export const WebLeadFinder: React.FC<WebLeadFinderProps> = ({ onClose }) => {
  const [productDescription, setProductDescription] = useState("");
  const [targetCriteria, setTargetCriteria] = useState("");
  const [isSearching, setIsSearching] = useState(false);
  const [results, setResults] = useState<WebLeadFinderResult | null>(null);
  const [error, setError] = useState("");
  const [showEmailForm, setShowEmailForm] = useState(false);
  const [emailSubject, setEmailSubject] = useState("");
  const [emailTemplate, setEmailTemplate] = useState("");
  const [senderName, setSenderName] = useState("");
  const [telegramChatId, setTelegramChatId] = useState("");
  const [adminEmail, setAdminEmail] = useState("");
  const [isSendingEmails, setIsSendingEmails] = useState(false);

  const resetEmailForm = () => {
    setEmailSubject("");
    setEmailTemplate("");
    setSenderName("");
    setTelegramChatId("");
    setAdminEmail("");
    setShowEmailForm(false);
  };

  const handleSearch = async () => {
    if (!productDescription.trim()) {
      setError("Please describe your product or service");
      return;
    }

    setIsSearching(true);
    setError("");
    setResults(null);
    resetEmailForm();

    try {
      const response = await aiService.findWebLeads(
        productDescription,
        targetCriteria || undefined
      );

      if (response.success && response.data) {
        setResults((response.data as WebLeadFinderResult) || emptyResults);
      } else {
        setResults(emptyResults);
        setError(response.message || "Failed to find leads");
      }
    } catch (err) {
      setError("Failed to connect to AI service");
      setResults(emptyResults);
    } finally {
      setIsSearching(false);
    }
  };

  const copyToClipboard = (text: string) => {
    if (navigator && navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).catch(() => {
        setError("Unable to copy to clipboard");
      });
    } else {
      setError("Clipboard not available in this browser");
    }
  };

  const handleSendColdEmails = async () => {
    if (!results || !results.target_companies?.length) {
      setError("No target companies available");
      return;
    }

    if (!emailSubject.trim() || !emailTemplate.trim() || !senderName.trim()) {
      setError("Please fill in all email fields");
      return;
    }

    if (!telegramChatId.trim() || !adminEmail.trim()) {
      setError("Please provide Telegram Chat ID and admin email");
      return;
    }

    setIsSendingEmails(true);
    setError("");

    try {
      const response = await aiService.sendColdEmailCampaign({
        target_companies: results.target_companies,
        email_subject: emailSubject,
        email_template: emailTemplate,
        sender_name: senderName,
        telegram_chat_id: telegramChatId,
        admin_email: adminEmail,
      });

      if (response.success) {
        const campaignMessage =
          response.data?.message || "Cold email campaign started.";
        window.alert(
          `✅ Cold email campaign started!\n\n${campaignMessage}\n\nReplies will be forwarded to:\n💬 Telegram Chat ID: ${telegramChatId}\n📧 Email: ${adminEmail}`
        );
        resetEmailForm();
      } else {
        setError(response.message || "Failed to send cold emails");
      }
    } catch (err) {
      setError("Failed to initiate email campaign");
    } finally {
      setIsSendingEmails(false);
    }
  };

  const handleNewSearch = () => {
    setResults(null);
    setError("");
    resetEmailForm();
  };

  const activeResults = results || emptyResults;

  return (
    <div className="h-full flex flex-col">
      <div className="flex-1 overflow-y-auto px-1">
        {!results && (
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-ink/80 mb-2">
                Describe Your Product/Service *
              </label>
              <textarea
                value={productDescription}
                onChange={(event) => setProductDescription(event.target.value)}
                placeholder="e.g., We offer marketing automation software that helps B2B teams streamline campaigns..."
                className="w-full px-4 py-3 border border-brand/25 rounded-xl bg-white/80 focus:outline-none focus:ring-2 focus:ring-accent"
                rows={3}
                disabled={isSearching}
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-ink/80 mb-2">
                Target Criteria (Optional)
              </label>
              <input
                type="text"
                value={targetCriteria}
                onChange={(event) => setTargetCriteria(event.target.value)}
                placeholder="e.g., SaaS companies in North America, 50-500 employees"
                className="w-full px-4 py-3 border border-brand/25 rounded-xl bg-white/80 focus:outline-none focus:ring-2 focus:ring-accent"
                disabled={isSearching}
              />
            </div>

            {error && (
              <div className="p-3 bg-brand-softer/60 border border-brand/20 rounded-xl">
                <p className="text-sm text-ink/80">{error}</p>
              </div>
            )}
          </div>
        )}

        {results && (
          <div className="space-y-4">
            <div className="flex justify-between items-center">
              <h3 className="text-lg font-semibold text-ink">
                Lead Search Results
              </h3>
              <Button
                variant="secondary"
                onClick={handleNewSearch}
                className="text-sm py-1.5 px-3"
              >
                New Search
              </Button>
            </div>

            {/* Show warning if no leads found */}
            {activeResults.import_info &&
              activeResults.import_info.total_discovered === 0 && (
                <div className="bg-yellow-50 border border-yellow-200 rounded-xl p-4">
                  <div className="flex items-start gap-3">
                    <span className="text-2xl">⚠️</span>
                    <div className="flex-1">
                      <h4 className="font-semibold text-ink mb-2">
                        No Leads Found
                      </h4>
                      <p className="text-sm text-ink/70 mb-2">
                        Try adjusting your search criteria or enabling more
                        platforms:
                      </p>
                      <ul className="text-xs text-ink/60 space-y-1 list-disc list-inside">
                        <li>Configure Google Search API for web search</li>
                        <li>Enable LinkedIn via Proxycurl</li>
                        <li>Add Apollo.io API key</li>
                        <li>Try different keywords or industry terms</li>
                      </ul>
                    </div>
                  </div>
                </div>
              )}

            {/* Import Info Summary */}
            {activeResults.import_info &&
              activeResults.import_info.total_discovered! > 0 && (
                <div className="bg-gradient-to-r from-green-50 to-brand-softer/50 border border-green-200 rounded-xl p-4">
                  <div className="flex items-start gap-3">
                    <span className="text-2xl">✅</span>
                    <div className="flex-1">
                      <h4 className="font-semibold text-ink mb-2">
                        {activeResults.import_info.message ||
                          "Search Complete!"}
                      </h4>
                      <div className="grid grid-cols-2 gap-3 text-sm">
                        <div>
                          <span className="text-ink/60">Total Found:</span>
                          <span className="ml-2 font-semibold text-ink">
                            {activeResults.import_info.total_discovered || 0}
                          </span>
                        </div>
                        <div>
                          <span className="text-ink/60">Saved to DB:</span>
                          <span className="ml-2 font-semibold text-accent">
                            {activeResults.import_info.saved_to_database || 0}
                          </span>
                        </div>
                        {activeResults.import_info.skipped_duplicates! > 0 && (
                          <div>
                            <span className="text-ink/60">Duplicates:</span>
                            <span className="ml-2 font-medium text-ink/70">
                              {activeResults.import_info.skipped_duplicates}
                            </span>
                          </div>
                        )}
                      </div>
                      {activeResults.import_info.platforms_used &&
                        activeResults.import_info.platforms_used.length > 0 && (
                          <div className="mt-2 flex flex-wrap gap-1.5">
                            {activeResults.import_info.platforms_used.map(
                              (platform, idx) => (
                                <span
                                  key={idx}
                                  className="px-2 py-1 bg-white/80 text-accent text-xs rounded-full border border-accent/30"
                                >
                                  {platform}
                                </span>
                              )
                            )}
                          </div>
                        )}
                    </div>
                  </div>
                </div>
              )}

            {/* Platform Search Results */}
            {activeResults.platform_search_results &&
              activeResults.platform_search_results.results_by_platform && (
                <div className="bg-white/85 backdrop-blur rounded-xl shadow-soft border border-brand/15 p-4">
                  <h4 className="font-semibold text-ink mb-3 text-sm">
                    📊 Results by Platform
                  </h4>
                  <div className="grid grid-cols-2 gap-2">
                    {Object.entries(
                      activeResults.platform_search_results.results_by_platform
                    ).map(([platform, count]) => (
                      <div
                        key={platform}
                        className="flex justify-between items-center p-2 bg-brand-softer/30 rounded-lg"
                      >
                        <span className="text-xs font-medium text-ink capitalize">
                          {platform.replace("_", " ")}
                        </span>
                        <span className="text-sm font-semibold text-accent">
                          {count}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

            {/* Only show ICP if AI provided it */}
            {activeResults.ideal_customer_profile && (
              <div className="bg-white/85 backdrop-blur rounded-xl shadow-soft border border-brand/15 p-4">
                <h4 className="font-semibold text-ink mb-3 text-sm">
                  💼 Ideal Customer Profile
                </h4>
                <div className="grid grid-cols-2 gap-3 text-sm text-ink/80">
                  <div>
                    <span className="font-medium text-ink text-xs">
                      Company Size:
                    </span>
                    <p className="text-ink text-sm">
                      {activeResults.ideal_customer_profile?.company_size ||
                        "—"}
                    </p>
                  </div>
                  <div>
                    <span className="font-medium text-ink text-xs">
                      Budget Range:
                    </span>
                    <p className="text-ink text-sm">
                      {activeResults.ideal_customer_profile?.budget_range ||
                        "—"}
                    </p>
                  </div>
                  <div className="col-span-2">
                    <span className="font-medium text-ink text-xs">
                      Industries:
                    </span>
                    <div className="flex flex-wrap gap-1.5 mt-1">
                      {activeResults.ideal_customer_profile?.industries
                        ?.length ? (
                        activeResults.ideal_customer_profile.industries.map(
                          (industry, index) => (
                            <span
                              key={index}
                              className="px-2 py-0.5 bg-accent/15 text-accent rounded-full text-xs"
                            >
                              {industry}
                            </span>
                          )
                        )
                      ) : (
                        <span className="text-ink/60 text-xs">
                          No industries suggested yet
                        </span>
                      )}
                    </div>
                  </div>
                  <div className="col-span-2">
                    <span className="font-medium text-ink text-xs">
                      Target Job Titles:
                    </span>
                    <p className="text-ink text-sm">
                      {activeResults.ideal_customer_profile?.job_titles?.join(
                        ", "
                      ) || "—"}
                    </p>
                  </div>
                </div>
              </div>
            )}

            <div className="bg-white/90 backdrop-blur rounded-xl shadow-card border border-brand/15">
              <div className="px-4 py-3 border-b border-brand/15 bg-brand-softer/50 rounded-t-xl">
                <h4 className="font-semibold text-ink text-sm">
                  Target Companies to Contact
                </h4>
              </div>
              <div className="divide-y divide-brand/10 max-h-64 overflow-y-auto">
                {activeResults.target_companies?.length ? (
                  activeResults.target_companies.map((company, index) => (
                    <div
                      key={index}
                      className="p-3 hover:bg-brand-softer/40 transition-colors"
                    >
                      <div className="flex justify-between items-start mb-1.5">
                        <div>
                          <h5 className="font-semibold text-ink text-sm">
                            {company.name}
                          </h5>
                          <p className="text-xs text-ink/70">
                            {company.industry} • {company.estimated_employees}{" "}
                            employees
                          </p>
                        </div>
                        <span className="text-xs bg-accent/15 text-accent px-2 py-0.5 rounded-full font-medium flex-shrink-0 ml-2">
                          {company.potential_contact}
                        </span>
                      </div>
                      <p className="text-xs text-ink/80">
                        {company.why_good_fit}
                      </p>
                    </div>
                  ))
                ) : (
                  <div className="p-3 text-xs text-ink/60">
                    No companies generated yet.
                  </div>
                )}
              </div>
            </div>

            <div className="bg-brand-softer/70 border border-brand/20 rounded-xl p-4">
              <h4 className="font-semibold text-ink mb-2 text-sm">
                Search Strategies
              </h4>
              <ul className="space-y-1.5">
                {activeResults.search_strategies?.length ? (
                  activeResults.search_strategies.map((strategy, index) => (
                    <li key={index} className="flex items-start gap-2">
                      <span className="mt-0.5 text-sm">🔍</span>
                      <span className="text-xs text-ink/80 flex-1">
                        {strategy}
                      </span>
                      <button
                        onClick={() => copyToClipboard(strategy)}
                        className="ml-auto text-xs text-accent hover:text-ink flex-shrink-0"
                      >
                        Copy
                      </button>
                    </li>
                  ))
                ) : (
                  <li className="text-xs text-ink/60">
                    No search strategies available.
                  </li>
                )}
              </ul>
            </div>

            <div className="bg-white/85 backdrop-blur rounded-xl shadow-soft border border-brand/15 p-4">
              <h4 className="font-semibold text-ink mb-2 text-sm">
                Value Propositions by Industry
              </h4>
              <ul className="space-y-1.5">
                {activeResults.value_propositions?.length ? (
                  activeResults.value_propositions.map((proposition, index) => (
                    <li key={index} className="flex items-start gap-2">
                      <span className="mt-0.5 text-sm">💡</span>
                      <span className="text-xs text-ink/80">{proposition}</span>
                    </li>
                  ))
                ) : (
                  <li className="text-xs text-ink/60">
                    No value propositions generated yet.
                  </li>
                )}
              </ul>
            </div>

            <div className="bg-white/85 backdrop-blur rounded-xl shadow-soft border border-brand/15 p-4">
              <h4 className="font-semibold text-ink mb-2 text-sm">
                Recommended Outreach Channels
              </h4>
              <ul className="space-y-1.5">
                {activeResults.outreach_channels?.length ? (
                  activeResults.outreach_channels.map((channel, index) => (
                    <li key={index} className="flex items-start gap-2">
                      <span className="mt-0.5 text-sm">📧</span>
                      <span className="text-xs text-ink/80">{channel}</span>
                    </li>
                  ))
                ) : (
                  <li className="text-xs text-ink/60">
                    No outreach channels recommended yet.
                  </li>
                )}
              </ul>
            </div>

            {!showEmailForm && (
              <div className="bg-gradient-to-r from-brand-softer via-white to-surface border border-brand/20 rounded-xl p-4 shadow-soft">
                <div className="flex items-center justify-between gap-4">
                  <div className="space-y-1">
                    <h4 className="text-base font-semibold text-ink">
                      🚀 Send Automated Cold Emails
                    </h4>
                    <p className="text-xs text-ink/70">
                      Send personalized emails to all{" "}
                      {activeResults.target_companies?.length || 0} companies
                      automatically. Replies will be forwarded to your Telegram
                      and email.
                    </p>
                  </div>
                  <Button
                    onClick={() => {
                      setShowEmailForm(true);
                      setError("");
                    }}
                  >
                    Setup Campaign
                  </Button>
                </div>
              </div>
            )}

            {showEmailForm && (
              <div className="bg-white/90 backdrop-blur rounded-xl shadow-card border border-brand/20 p-4 space-y-3">
                <div className="flex justify-between items-center">
                  <h4 className="text-base font-semibold text-ink">
                    📧 Cold Email Campaign Setup
                  </h4>
                  <button
                    onClick={resetEmailForm}
                    className="text-ink/40 hover:text-ink/70 text-xl"
                  >
                    ✕
                  </button>
                </div>

                <div className="grid grid-cols-2 gap-3">
                  <div className="col-span-2">
                    <label className="block text-xs font-medium text-ink/80 mb-1">
                      Your Name *
                    </label>
                    <input
                      type="text"
                      value={senderName}
                      onChange={(event) => setSenderName(event.target.value)}
                      placeholder="e.g., John Smith"
                      className="w-full px-3 py-2 text-sm border border-brand/25 rounded-lg bg-white/80 focus:outline-none focus:ring-2 focus:ring-accent"
                    />
                  </div>

                  <div className="col-span-2">
                    <label className="block text-xs font-medium text-ink/80 mb-1">
                      Email Subject *
                    </label>
                    <input
                      type="text"
                      value={emailSubject}
                      onChange={(event) => setEmailSubject(event.target.value)}
                      placeholder="e.g., Quick question about your marketing automation"
                      className="w-full px-3 py-2 text-sm border border-brand/25 rounded-lg bg-white/80 focus:outline-none focus:ring-2 focus:ring-accent"
                    />
                  </div>

                  <div className="col-span-2">
                    <label className="block text-xs font-medium text-ink/80 mb-1">
                      Email Template *
                    </label>
                    <textarea
                      value={emailTemplate}
                      onChange={(event) => setEmailTemplate(event.target.value)}
                      placeholder="Hi {{name}},\n\nI noticed your company works in {{industry}}...\n\nUse {{name}}, {{industry}}, {{company}} as placeholders"
                      className="w-full px-3 py-2 text-sm border border-brand/25 rounded-lg bg-white/80 focus:outline-none focus:ring-2 focus:ring-accent"
                      rows={4}
                    />
                    <p className="text-xs text-ink/60 mt-1">
                      {"Use placeholders: {{name}}, {{company}}, {{industry}}"}
                    </p>
                  </div>

                  <div>
                    <label className="block text-xs font-medium text-ink/80 mb-1">
                      Telegram Chat ID *
                    </label>
                    <input
                      type="text"
                      value={telegramChatId}
                      onChange={(event) =>
                        setTelegramChatId(event.target.value)
                      }
                      placeholder="e.g., 123456789"
                      className="w-full px-3 py-2 text-sm border border-brand/25 rounded-lg bg-white/80 focus:outline-none focus:ring-2 focus:ring-accent"
                    />
                    <p className="text-xs text-ink/60 mt-1">
                      Replies will be sent here via Telegram bot.
                    </p>
                  </div>

                  <div>
                    <label className="block text-xs font-medium text-ink/80 mb-1">
                      Admin Email *
                    </label>
                    <input
                      type="email"
                      value={adminEmail}
                      onChange={(event) => setAdminEmail(event.target.value)}
                      placeholder="e.g., admin@company.com"
                      className="w-full px-3 py-2 text-sm border border-brand/25 rounded-lg bg-white/80 focus:outline-none focus:ring-2 focus:ring-accent"
                    />
                    <p className="text-xs text-ink/60 mt-1">
                      Replies will be sent here too.
                    </p>
                  </div>
                </div>

                {error && (
                  <div className="p-3 bg-brand-softer/60 border border-brand/20 rounded-xl">
                    <p className="text-sm text-ink/80">{error}</p>
                  </div>
                )}

                <div className="bg-brand-softer/70 border border-brand/20 rounded-xl p-3">
                  <div className="space-y-1 text-xs text-ink/80">
                    <p>
                      📨{" "}
                      <strong className="text-ink">
                        {activeResults.target_companies?.length || 0} emails
                      </strong>{" "}
                      will be sent automatically via n8n.
                    </p>
                    <p>
                      💬 Replies will be forwarded to your Telegram and email
                      instantly.
                    </p>
                  </div>
                </div>

                <div className="flex gap-2">
                  <Button
                    onClick={handleSendColdEmails}
                    disabled={isSendingEmails}
                    className="text-sm"
                  >
                    {isSendingEmails ? "Sending..." : "🚀 Send Cold Emails"}
                  </Button>
                  <Button
                    variant="secondary"
                    onClick={resetEmailForm}
                    disabled={isSendingEmails}
                    className="text-sm"
                  >
                    Cancel
                  </Button>
                </div>
              </div>
            )}
          </div>
        )}
      </div>

      {/* Footer Buttons - Fixed */}
      <div className="flex-shrink-0 pt-4 border-t border-brand/15">
        <div className="flex gap-2">
          {!results && (
            <>
              <Button
                onClick={handleSearch}
                disabled={isSearching}
                className="flex-1"
              >
                {isSearching ? "🤖 AI Searching..." : "🚀 Find Leads"}
              </Button>
              <Button
                variant="secondary"
                onClick={onClose}
                disabled={isSearching}
                className="px-6"
              >
                Cancel
              </Button>
            </>
          )}
          {results && (
            <Button onClick={onClose} className="ml-auto">
              Done
            </Button>
          )}
        </div>
      </div>
    </div>
  );
};
