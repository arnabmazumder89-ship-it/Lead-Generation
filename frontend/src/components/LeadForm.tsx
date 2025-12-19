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
        <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-xl shadow-sm">
          {error}
        </div>
      )}

      <div>
        <label className="block text-sm font-medium text-ink/80 mb-1">
          Name
        </label>
        <input
          type="text"
          name="name"
          value={formData.name}
          onChange={handleChange}
          required
          className="w-full px-3 py-2 border border-brand/30 rounded-xl bg-white/80 focus:outline-none focus:ring-2 focus:ring-accent focus:border-accent"
        />
      </div>

      <div>
        <label className="block text-sm font-medium text-ink/80 mb-1">
          Email
        </label>
        <input
          type="email"
          name="email"
          value={formData.email}
          onChange={handleChange}
          required
          className="w-full px-3 py-2 border border-brand/30 rounded-xl bg-white/80 focus:outline-none focus:ring-2 focus:ring-accent focus:border-accent"
        />
      </div>

      <div>
        <label className="block text-sm font-medium text-ink/80 mb-1">
          Phone
        </label>
        <input
          type="tel"
          name="phone"
          value={formData.phone}
          onChange={handleChange}
          required
          className="w-full px-3 py-2 border border-brand/30 rounded-xl bg-white/80 focus:outline-none focus:ring-2 focus:ring-accent focus:border-accent"
        />
      </div>

      <div>
        <label className="block text-sm font-medium text-ink/80 mb-1">
          Source
        </label>
        <select
          name="source"
          value={formData.source}
          onChange={handleChange}
          required
          className="w-full px-3 py-2 border border-brand/30 rounded-xl bg-white/80 focus:outline-none focus:ring-2 focus:ring-accent focus:border-accent"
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

      <div>
        <label className="block text-sm font-medium text-ink/80 mb-1">
          Company Size (Optional)
        </label>
        <input
          type="number"
          name="company_size"
          value={formData.company_size || ""}
          onChange={handleChange}
          min="1"
          placeholder="Number of employees"
          className="w-full px-3 py-2 border border-brand/30 rounded-xl bg-white/80 focus:outline-none focus:ring-2 focus:ring-accent focus:border-accent"
        />
      </div>

      <div className="flex gap-3 pt-4">
        <Button type="submit" disabled={loading}>
          {loading ? "Creating..." : "Create Lead"}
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
