import React, { useState } from "react";
import { LeadCreate } from "../types/Lead";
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
    setFormData({
      ...formData,
      [e.target.name]: e.target.value,
    });
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);

    try {
      await onSubmit(formData);
      setFormData({ name: "", email: "", phone: "", source: "" });
    } catch (err: any) {
      setError(err.message || "Failed to create lead");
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
          <label className="field-label">Name</label>
          <input
            type="text"
            name="name"
            value={formData.name}
            onChange={handleChange}
            required
            placeholder="Jane Okafor"
            className="field-input"
          />
        </div>

        <div>
          <label className="field-label">Email</label>
          <input
            type="email"
            name="email"
            value={formData.email}
            onChange={handleChange}
            required
            placeholder="jane@acme.com"
            className="field-input"
          />
        </div>

        <div>
          <label className="field-label">Phone</label>
          <input
            type="tel"
            name="phone"
            value={formData.phone}
            onChange={handleChange}
            required
            placeholder="+1 555 0100"
            className="field-input"
          />
        </div>

        <div>
          <label className="field-label">Company size</label>
          <input
            type="number"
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
        <label className="field-label">Source</label>
        <select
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
