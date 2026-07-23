import React, { useState } from "react";
import { LeadCreate } from "../types/Lead";
import { getErrorMessage } from "../services/errors";
import { Button } from "./Button";

interface LeadFormProps {
  onSubmit: (lead: LeadCreate) => Promise<void>;
  onCancel?: () => void;
}

export const LeadForm: React.FC<LeadFormProps> = ({ onSubmit, onCancel }) => {
  const [formData, setFormData] = useState<LeadCreate>({
    name: "",
    email: "",
    phone: "",
    source: "",
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleChange = (
    e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>
  ) => {
    const { name, value } = e.target;
    setFormData((prev) => ({
      ...prev,
      // company_size is typed as a number. The generic handler defeats TS's
      // excess-property check, so without this the API receives "250".
      [name]:
        name === "company_size"
          ? value === ""
            ? undefined
            : Number(value)
          : value,
    }));
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);

    try {
      await onSubmit(formData);
      // Only clear on success — a failed submit keeps what was typed.
      setFormData({ name: "", email: "", phone: "", source: "" });
    } catch (err) {
      setError(getErrorMessage(err, "Couldn't create the lead. Try again."));
    } finally {
      setLoading(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      {error && (
        <div className="rounded-lg border border-signal/30 bg-signal/5 px-4 py-3 text-sm text-signal-deep">
          {error}
        </div>
      )}

      <div className="grid gap-4 sm:grid-cols-2">
        <div>
          <label className="field-label" htmlFor="lead-name">
            Name
          </label>
          <input
            type="text"
            id="lead-name"
            name="name"
            value={formData.name}
            onChange={handleChange}
            required
            placeholder="Jane Okafor"
            className="field-input"
          />
        </div>

        <div>
          <label className="field-label" htmlFor="lead-email">
            Email
          </label>
          <input
            type="email"
            id="lead-email"
            name="email"
            value={formData.email}
            onChange={handleChange}
            required
            placeholder="jane@acme.com"
            className="field-input"
          />
        </div>

        <div>
          <label className="field-label" htmlFor="lead-phone">
            Phone
          </label>
          <input
            type="tel"
            id="lead-phone"
            name="phone"
            value={formData.phone}
            onChange={handleChange}
            required
            placeholder="+1 555 0100"
            className="field-input"
          />
        </div>

        <div>
          <label className="field-label" htmlFor="lead-company-size">
            Company size
          </label>
          <input
            type="number"
            id="lead-company-size"
            name="company_size"
            value={formData.company_size || ""}
            onChange={handleChange}
            min="1"
            placeholder="Employees — optional"
            className="field-input"
          />
        </div>
      </div>

      <div>
        <label className="field-label" htmlFor="lead-source">
          Source
        </label>
        <select
          id="lead-source"
          name="source"
          value={formData.source}
          onChange={handleChange}
          required
          className="field-input"
        >
          <option value="">Select a source</option>
          <option value="website">Website</option>
          <option value="referral">Referral</option>
          <option value="social_media">Social Media</option>
          <option value="email_campaign">Email Campaign</option>
          <option value="sales_followups_landing">
            Sales Follow-ups Landing
          </option>
          <option value="crm_cleanup_landing">CRM Cleanup Landing</option>
          <option value="automation_audit">Automation Audit</option>
          <option value="other">Other</option>
        </select>
      </div>

      <div className="flex gap-3 border-t border-line pt-5">
        <Button type="submit" disabled={loading}>
          {loading ? "Creating…" : "Create lead"}
        </Button>
        {onCancel && (
          <Button type="button" variant="secondary" onClick={onCancel}>
            Cancel
          </Button>
        )}
      </div>
    </form>
  );
};
