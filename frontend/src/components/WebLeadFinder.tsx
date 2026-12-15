import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Button } from "./Button";
import { Icon } from "./Icon";
import { aiService } from "../services/aiService";
import { useRefreshLeads } from "../hooks/useLeadsQuery";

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

// Small labelled block used across the result cards.
const Card: React.FC<{
  title: string;
  children: React.ReactNode;
  className?: string;
}> = ({ title, children, className = "" }) => (
  <section
    className={`rounded-xl border border-line bg-card p-4 shadow-soft ${className}`}
  >
    <h4 className="eyebrow">{title}</h4>
    <div className="mt-3">{children}</div>
  </section>
);

export const WebLeadFinder: React.FC<WebLeadFinderProps> = ({ onClose }) => {
  const [productDescription, setProductDescription] = useState("");
  const [targetCriteria, setTargetCriteria] = useState("");
  const [isSearching, setIsSearching] = useState(false);
  const [results, setResults] = useState<WebLeadFinderResult | null>(null);
  const [error, setError] = useState("");
  const [copiedIndex, setCopiedIndex] = useState<number | null>(null);
  const [showEmailForm, setShowEmailForm] = useState(false);
  const [emailSubject, setEmailSubject] = useState("");
  const [emailTemplate, setEmailTemplate] = useState("");
  const [senderName, setSenderName] = useState("");
  const [telegramChatId, setTelegramChatId] = useState("");
  const [adminEmail, setAdminEmail] = useState("");
  const [isSendingEmails, setIsSendingEmails] = useState(false);
  const [campaignStarted, setCampaignStarted] = useState<string | null>(null);
  const refreshLeads = useRefreshLeads();
  const navigate = useNavigate();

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
      setError("Describe your ideal customer so the search knows who to look for.");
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
        // The search imports leads server-side; without this the Leads table
        // keeps showing its cached copy and looks like nothing was found.
        refreshLeads();
      } else {
        // Leave results null on failure. Setting an empty results object made
        // the truthy `results` branch render "0 companies worth contacting"
        // and hid the error box, which only appears in the `!results` branch.
        setError(response.message || "The search came back empty.");
      }
    } catch (err) {
      setError("Couldn't reach the AI service. Try again in a moment.");
    } finally {
      setIsSearching(false);
    }
  };

  const copyToClipboard = (text: string, index: number) => {
    if (navigator?.clipboard?.writeText) {
      navigator.clipboard
        .writeText(text)
        .then(() => {
          setCopiedIndex(index);
          setTimeout(() => setCopiedIndex(null), 2000);
        })
        .catch(() => setError("Couldn't copy that to the clipboard."));
    } else {
      setError("This browser doesn't allow clipboard access.");
    }
  };

  const handleSendColdEmails = async () => {
    if (!results || !results.target_companies?.length) {
      setError("There are no target companies to email yet.");
      return;
    }

    if (!emailSubject.trim() || !emailTemplate.trim() || !senderName.trim()) {
      setError("Fill in your name, the subject, and the template.");
      return;
    }

    if (!telegramChatId.trim() || !adminEmail.trim()) {
      setError("Add a Telegram chat ID and an admin email for replies.");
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
        setCampaignStarted(
          response.data?.message ||
            `Campaign started. Replies go to ${telegramChatId} on Telegram and ${adminEmail}.`
        );
        resetEmailForm();
      } else {
        setError(response.message || "The campaign didn't start.");
      }
    } catch (err) {
      setError("The campaign didn't start. Try again in a moment.");
    } finally {
      setIsSendingEmails(false);
    }
  };

  const handleNewSearch = () => {
    setResults(null);
    setError("");
    setCampaignStarted(null);
    resetEmailForm();
  };

  const activeResults = results || emptyResults;
  const companyCount = activeResults.target_companies?.length || 0;

  const errorBox = error && (
    <div className="flex items-start gap-2 rounded-lg border border-signal/30 bg-signal/5 px-3 py-2.5 text-sm text-signal-deep">
      <Icon name="alert" size={15} className="mt-0.5 shrink-0" />
      <span>{error}</span>
    </div>
  );

  return (
    <div className="flex h-full flex-col">
      <div className="flex-1 space-y-4 overflow-y-auto px-1">
        {/* Search form */}
        {!results && (
          <div className="space-y-4">
            <div>
              <label className="field-label" htmlFor="wlf-product">
                Describe your ideal customer
              </label>
              <textarea
                id="wlf-product"
                value={productDescription}
                onChange={(event) => setProductDescription(event.target.value)}
                placeholder="HVAC contractors in the Denver metro — small local firms with a website and a phone number."
                className="field-input resize-none"
                rows={3}
                disabled={isSearching}
              />
              <p className="mt-1.5 text-[11px] text-haze">
                Plain English. Include the trade and the place — e.g. “electricians in Portland, OR”. We search live and score every result.
              </p>
            </div>

            <div>
              <label className="field-label" htmlFor="wlf-criteria">
                Location or extra detail — optional
              </label>
              <input
                id="wlf-criteria"
                type="text"
                value={targetCriteria}
                onChange={(event) => setTargetCriteria(event.target.value)}
                placeholder="Austin, TX · independent shops, 1–50 staff"
                className="field-input"
                disabled={isSearching}
              />
            </div>

            {errorBox}
          </div>
        )}

        {/* Results */}
        {results && (
          <div className="space-y-4">
            <div className="flex items-center justify-between gap-3">
              <div>
                <p className="eyebrow">Results</p>
                <h3 className="mt-1 font-display text-lg font-semibold text-ink">
                  {companyCount} {companyCount === 1 ? "company" : "companies"}{" "}
                  worth contacting
                </h3>
              </div>
              <Button variant="secondary" onClick={handleNewSearch}>
                <Icon name="search" size={15} />
                New search
              </Button>
            </div>

            {campaignStarted && (
              <div className="flex items-start gap-2 rounded-lg border border-moss/30 bg-moss/10 px-3 py-2.5 text-sm text-moss">
                <Icon name="check" size={15} className="mt-0.5 shrink-0" />
                <span>{campaignStarted}</span>
              </div>
            )}

            {/* Nothing found */}
            {activeResults.import_info &&
              activeResults.import_info.total_discovered === 0 && (
                <div className="rounded-xl border border-line bg-brand-softer/40 p-4">
                  <div className="flex items-start gap-3">
                    <Icon
                      name="alert"
                      size={18}
                      className="mt-0.5 shrink-0 text-haze"
                    />
                    <div>
                      <h4 className="text-sm font-semibold text-ink">
                        No leads came back
                      </h4>
                      <p className="mt-1 text-sm text-haze">
                        Widen the criteria, or connect more sources:
                      </p>
                      <ul className="mt-2 list-inside list-disc space-y-1 text-sm text-haze">
                        <li>Add a Google Search API key for web search</li>
                        <li>Connect LinkedIn through Proxycurl</li>
                        <li>Add an Apollo.io API key</li>
                        <li>Try broader industry terms</li>
                      </ul>
                    </div>
                  </div>
                </div>
              )}

            {/* Import summary */}
            {activeResults.import_info &&
              activeResults.import_info.total_discovered! > 0 && (
                <div className="rounded-xl border border-line bg-card p-4 shadow-soft">
                  <div className="flex items-start gap-3">
                    <Icon
                      name="check"
                      size={18}
                      className="mt-0.5 shrink-0 text-moss"
                    />
                    <div className="min-w-0 flex-1">
                      <h4 className="text-sm font-semibold text-ink">
                        {activeResults.import_info.message || "Search finished"}
                      </h4>

                      <div className="mt-3 grid grid-cols-3 gap-4">
                        {[
                          {
                            label: "Found",
                            value:
                              activeResults.import_info.total_discovered || 0,
                            color: "text-ink",
                          },
                          {
                            label: "Saved",
                            value:
                              activeResults.import_info.saved_to_database || 0,
                            color: "text-moss",
                          },
                          {
                            label: "Duplicates",
                            value:
                              activeResults.import_info.skipped_duplicates || 0,
                            color: "text-haze",
                          },
                        ].map((stat) => (
                          <div key={stat.label}>
                            <div
                              className={`font-display text-2xl font-semibold tnum ${stat.color}`}
                            >
                              {stat.value}
                            </div>
                            <div className="eyebrow mt-0.5">
                              {stat.label}
                            </div>
                          </div>
                        ))}
                      </div>

                      {activeResults.import_info.platforms_used?.length ? (
                        <div className="mt-3 flex flex-wrap gap-1.5">
                          {activeResults.import_info.platforms_used.map(
                            (platform, idx) => (
                              <span
                                key={idx}
                                className="rounded bg-moss/15 px-2 py-0.5 font-mono text-[11px] font-semibold uppercase tracking-wider text-moss"
                              >
                                {platform}
                              </span>
                            )
                          )}
                        </div>
                      ) : null}

                      {(activeResults.import_info.saved_to_database || 0) > 0 && (
                        <div className="mt-4">
                          <Button
                            onClick={() => {
                              onClose();
                              navigate("/leads");
                            }}
                          >
                            <Icon name="leads" size={15} />
                            View the list — scored &amp; ready
                          </Button>
                        </div>
                      )}
                    </div>
                  </div>
                </div>
              )}

            {/* By platform */}
            {activeResults.platform_search_results?.results_by_platform && (
              <Card title="By platform">
                <ul className="divide-y divide-line">
                  {Object.entries(
                    activeResults.platform_search_results.results_by_platform
                  ).map(([platform, count]) => (
                    <li
                      key={platform}
                      className="flex items-center justify-between py-2"
                    >
                      <span className="text-sm capitalize text-ink-soft">
                        {platform.replace(/_/g, " ")}
                      </span>
                      <span className="font-mono text-sm font-semibold tnum text-ink">
                        {count}
                      </span>
                    </li>
                  ))}
                </ul>
              </Card>
            )}

            {/* ICP */}
            {activeResults.ideal_customer_profile && (
              <Card title="Ideal customer profile">
                <div className="grid gap-4 sm:grid-cols-2">
                  <div>
                    <p className="font-mono text-[11px] uppercase tracking-wider text-haze">
                      Company size
                    </p>
                    <p className="mt-1 text-sm text-ink">
                      {activeResults.ideal_customer_profile.company_size || "—"}
                    </p>
                  </div>
                  <div>
                    <p className="font-mono text-[11px] uppercase tracking-wider text-haze">
                      Budget
                    </p>
                    <p className="mt-1 text-sm text-ink">
                      {activeResults.ideal_customer_profile.budget_range || "—"}
                    </p>
                  </div>
                  <div className="sm:col-span-2">
                    <p className="font-mono text-[11px] uppercase tracking-wider text-haze">
                      Industries
                    </p>
                    <div className="mt-1.5 flex flex-wrap gap-1.5">
                      {activeResults.ideal_customer_profile.industries
                        ?.length ? (
                        activeResults.ideal_customer_profile.industries.map(
                          (industry, index) => (
                            <span
                              key={index}
                              className="rounded bg-signal/15 px-2 py-0.5 font-mono text-[11px] font-semibold uppercase tracking-wider text-signal-deep"
                            >
                              {industry}
                            </span>
                          )
                        )
                      ) : (
                        <span className="text-sm text-haze">
                          None suggested
                        </span>
                      )}
                    </div>
                  </div>
                  <div className="sm:col-span-2">
                    <p className="font-mono text-[11px] uppercase tracking-wider text-haze">
                      Job titles
                    </p>
                    <p className="mt-1 text-sm text-ink">
                      {activeResults.ideal_customer_profile.job_titles?.join(
                        ", "
                      ) || "—"}
                    </p>
                  </div>
                </div>
              </Card>
            )}

            {/* Companies */}
            <section className="overflow-hidden rounded-xl border border-line bg-card shadow-card">
              <div className="border-b border-line bg-brand-softer/40 px-4 py-3">
                <h4 className="eyebrow">Companies to contact</h4>
              </div>
              <div className="max-h-64 divide-y divide-line overflow-y-auto">
                {companyCount ? (
                  activeResults.target_companies!.map((company, index) => (
                    <div
                      key={index}
                      className="p-4 transition-colors hover:bg-brand-softer/30"
                    >
                      <div className="flex items-start justify-between gap-3">
                        <div className="min-w-0">
                          <h5 className="text-sm font-semibold text-ink">
                            {company.name}
                          </h5>
                          <p className="mt-0.5 font-mono text-[11px] uppercase tracking-wider text-haze">
                            {company.industry} · {company.estimated_employees}{" "}
                            employees
                          </p>
                        </div>
                        <span className="shrink-0 rounded bg-brand-softer px-2 py-0.5 font-mono text-[11px] font-semibold uppercase tracking-wider text-ink-soft">
                          {company.potential_contact}
                        </span>
                      </div>
                      <p className="mt-2 text-sm text-ink-soft">
                        {company.why_good_fit}
                      </p>
                    </div>
                  ))
                ) : (
                  <p className="p-4 text-sm text-haze">
                    No companies generated yet.
                  </p>
                )}
              </div>
            </section>

            {/* Strategies */}
            <Card title="Search strategies">
              <ul className="space-y-2">
                {activeResults.search_strategies?.length ? (
                  activeResults.search_strategies.map((strategy, index) => (
                    <li key={index} className="flex items-start gap-2">
                      <Icon
                        name="search"
                        size={13}
                        className="mt-1 shrink-0 text-haze"
                      />
                      <span className="flex-1 text-sm text-ink-soft">
                        {strategy}
                      </span>
                      <button
                        onClick={() => copyToClipboard(strategy, index)}
                        className="shrink-0 font-mono text-[11px] uppercase tracking-wider text-signal-deep transition hover:underline"
                      >
                        {copiedIndex === index ? "Copied" : "Copy"}
                      </button>
                    </li>
                  ))
                ) : (
                  <li className="text-sm text-haze">None available.</li>
                )}
              </ul>
            </Card>

            {/* Value props */}
            <Card title="Value propositions">
              <ul className="space-y-2">
                {activeResults.value_propositions?.length ? (
                  activeResults.value_propositions.map((proposition, index) => (
                    <li key={index} className="flex items-start gap-2">
                      <Icon
                        name="bolt"
                        size={13}
                        className="mt-1 shrink-0 text-haze"
                      />
                      <span className="text-sm text-ink-soft">
                        {proposition}
                      </span>
                    </li>
                  ))
                ) : (
                  <li className="text-sm text-haze">None generated yet.</li>
                )}
              </ul>
            </Card>

            {/* Channels */}
            <Card title="Outreach channels">
              <ul className="space-y-2">
                {activeResults.outreach_channels?.length ? (
                  activeResults.outreach_channels.map((channel, index) => (
                    <li key={index} className="flex items-start gap-2">
                      <Icon
                        name="campaigns"
                        size={13}
                        className="mt-1 shrink-0 text-haze"
                      />
                      <span className="text-sm text-ink-soft">{channel}</span>
                    </li>
                  ))
                ) : (
                  <li className="text-sm text-haze">None recommended yet.</li>
                )}
              </ul>
            </Card>

            {/* Campaign CTA */}
            {!showEmailForm && companyCount > 0 && (
              <section className="relative overflow-hidden rounded-xl border border-signal/30 bg-signal/5 p-4">
                <span className="absolute inset-y-0 left-0 w-1 bg-signal" />
                <div className="flex flex-wrap items-center justify-between gap-4">
                  <div className="min-w-0">
                    <h4 className="font-display text-base font-semibold text-ink">
                      Email all {companyCount} of them
                    </h4>
                    <p className="mt-1 text-sm text-ink-soft">
                      Personalized sends, with replies forwarded to your Telegram
                      and inbox.
                    </p>
                  </div>
                  <Button
                    onClick={() => {
                      setShowEmailForm(true);
                      setError("");
                    }}
                  >
                    Set up campaign
                  </Button>
                </div>
              </section>
            )}

            {/* Campaign form */}
            {showEmailForm && (
              <section className="animate-rise-in rounded-xl border border-line bg-card p-4 shadow-card">
                <div className="flex items-center justify-between gap-3">
                  <h4 className="font-display text-base font-semibold text-ink">
                    Cold email campaign
                  </h4>
                  <button
                    onClick={resetEmailForm}
                    aria-label="Close campaign setup"
                    className="flex h-8 w-8 items-center justify-center rounded-lg text-haze transition hover:bg-brand-softer/70 hover:text-ink"
                  >
                    <Icon name="close" size={15} />
                  </button>
                </div>

                <div className="mt-4 space-y-4">
                  <div>
                    <label className="field-label" htmlFor="wlf-sender">
                      Your name
                    </label>
                    <input
                      id="wlf-sender"
                      type="text"
                      value={senderName}
                      onChange={(event) => setSenderName(event.target.value)}
                      placeholder="Jane Okafor"
                      className="field-input"
                    />
                  </div>

                  <div>
                    <label className="field-label" htmlFor="wlf-subject">
                      Subject line
                    </label>
                    <input
                      id="wlf-subject"
                      type="text"
                      value={emailSubject}
                      onChange={(event) => setEmailSubject(event.target.value)}
                      placeholder="Quick question about your campaign ops"
                      className="field-input"
                    />
                  </div>

                  <div>
                    <label className="field-label" htmlFor="wlf-template">
                      Message template
                    </label>
                    <textarea
                      id="wlf-template"
                      value={emailTemplate}
                      onChange={(event) => setEmailTemplate(event.target.value)}
                      placeholder={
                        "Hi {{name}},\n\nI noticed {{company}} works in {{industry}}…"
                      }
                      className="field-input resize-none"
                      rows={5}
                    />
                    <p className="mt-1.5 font-mono text-[11px] text-haze">
                      {"Placeholders: {{name}}, {{company}}, {{industry}}"}
                    </p>
                  </div>

                  <div className="grid gap-4 sm:grid-cols-2">
                    <div>
                      <label className="field-label" htmlFor="wlf-telegram">
                        Telegram chat ID
                      </label>
                      <input
                        id="wlf-telegram"
                        type="text"
                        value={telegramChatId}
                        onChange={(event) =>
                          setTelegramChatId(event.target.value)
                        }
                        placeholder="123456789"
                        className="field-input font-mono text-xs"
                      />
                    </div>

                    <div>
                      <label className="field-label" htmlFor="wlf-admin">
                        Admin email
                      </label>
                      <input
                        id="wlf-admin"
                        type="email"
                        value={adminEmail}
                        onChange={(event) => setAdminEmail(event.target.value)}
                        placeholder="you@company.com"
                        className="field-input"
                      />
                    </div>
                  </div>
                  <p className="text-xs text-haze">
                    Replies land in both places.
                  </p>

                  {errorBox}

                  <div className="rounded-lg border border-line bg-brand-softer/40 p-3">
                    <p className="text-sm text-ink-soft">
                      <span className="font-semibold text-ink">
                        {companyCount} emails
                      </span>{" "}
                      go out through n8n as soon as you start the campaign.
                    </p>
                  </div>

                  <div className="flex gap-3">
                    <Button
                      onClick={handleSendColdEmails}
                      disabled={isSendingEmails}
                    >
                      {isSendingEmails ? "Starting…" : "Start campaign"}
                    </Button>
                    <Button
                      variant="secondary"
                      onClick={resetEmailForm}
                      disabled={isSendingEmails}
                    >
                      Cancel
                    </Button>
                  </div>
                </div>
              </section>
            )}
          </div>
        )}
      </div>

      {/* Footer */}
      <div className="mt-4 flex flex-shrink-0 gap-3 border-t border-line pt-4">
        {!results ? (
          <>
            <Button
              onClick={handleSearch}
              disabled={isSearching}
              className="flex-1"
            >
              {isSearching ? (
                <>
                  <span className="h-4 w-4 animate-spin rounded-full border-2 border-white/40 border-t-white" />
                  Searching…
                </>
              ) : (
                <>
                  <Icon name="globe" size={15} />
                  Find leads
                </>
              )}
            </Button>
            <Button variant="secondary" onClick={onClose} disabled={isSearching}>
              Cancel
            </Button>
          </>
        ) : (
          <Button onClick={onClose} className="ml-auto">
            Done
          </Button>
        )}
      </div>
    </div>
  );
};
