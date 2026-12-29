import React, { useEffect, useState } from "react";
import { Button } from "../components/Button";
import { Check, ErrorNote, Field, Loading, PageHeader, Panel } from "../components/ui";
import { api, Profile, useApi, useChange } from "../lib/api";

export const ProfilePage: React.FC = () => {
  const { data, error, refetch } = useApi<Profile>("/profile");
  const [form, setForm] = useState<Omit<Profile, "cv"> | null>(null);
  const [cv, setCv] = useState("");
  const [fileError, setFileError] = useState("");
  const save = useChange(() => api("/profile", "PUT", form));
  const upload = useChange(() => api("/profile/cv", "POST", { text: cv }));
  const decide = useChange((v: { id: string; status: string }) => api(`/profile/claims/${v.id}`, "PUT", { status: v.status }));

  useEffect(() => {
    if (data && !form) {
      const { cv: saved, ...rest } = data;
      setForm(rest);
      setCv(saved?.text ?? "");
    }
  }, [data, form]);

  if (error && !data) return <ErrorNote error={error} retry={() => refetch()} />;
  if (!data || !form) return <Loading />;
  const pending = data.cv?.claims.filter((c) => c.status === "pending") ?? [];

  const readFile = async (file?: File) => {
    if (!file) return;
    if (file.size > 100_000 || !/\.(txt|md)$/i.test(file.name)) {
      setFileError("Choose a .txt file under 100 KB. For PDF or Word, copy the text and paste it below.");
      return;
    }
    setFileError("");
    setCv(await file.text());
  };

  return (
    <>
      <PageHeader title="Profile">Only skills you confirm are used for scores and drafts.</PageHeader>
      <div className="grid items-start gap-6 lg:grid-cols-2">
        <div className="space-y-6">
          <Panel title="Your CV">
            <ErrorNote error={upload.error} />
            <div className="space-y-4">
              <Field label="Text file">
                <input type="file" accept=".txt,.md,text/plain" className="block w-full text-sm text-ink-soft" onChange={(e) => readFile(e.target.files?.[0])} />
              </Field>
              {fileError && <p role="alert" className="text-sm text-red-800">{fileError}</p>}
              <Field label="CV text" hint="Stays in the database on this computer. Leave out client names and confidential work.">
                <textarea className="field-input min-h-[260px]" maxLength={100000} value={cv} onChange={(e) => setCv(e.target.value)} />
              </Field>
              <Button disabled={cv.trim().length < 50 || upload.isPending || cv === data.cv?.text} onClick={() => upload.mutate()}>
                {upload.isPending ? "Reading…" : "Save and find skills"}
              </Button>
            </div>
          </Panel>
          <Panel title="Preferences">
            <ErrorNote error={save.error} />
            <form className="space-y-4" onSubmit={(e) => { e.preventDefault(); save.mutate(); }}>
              <Field label="Name to sign drafts with">
                <input className="field-input" maxLength={100} value={form.display_name} onChange={(e) => setForm({ ...form, display_name: e.target.value })} />
              </Field>
              <Field label="Most hours per week">
                <input type="number" min={1} max={80} required className="field-input" value={form.max_hours_per_week || ""}
                  onChange={(e) => setForm({ ...form, max_hours_per_week: Number(e.target.value) })} />
              </Field>
              <Check checked={form.full_time_allowed} onChange={(v) => setForm({ ...form, full_time_allowed: v })}>Include full-time jobs</Check>
              <Check checked={form.outside_work_approved} onChange={(v) => setForm({ ...form, outside_work_approved: v })}>
                My employer has approved outside work. Each company still needs its own clearance.
              </Check>
              <div className="flex items-center gap-3">
                <Button type="submit" variant="secondary" disabled={save.isPending}>Save preferences</Button>
                <span role="status" className="text-sm text-haze">{save.isSuccess ? "Saved" : ""}</span>
              </div>
            </form>
          </Panel>
        </div>

        <Panel
          title="Skills found"
          aside={pending.length > 0 && <span className="text-sm text-ink-soft">{pending.length} to check</span>}
        >
          <ErrorNote error={decide.error} />
          {!data.cv && <p className="text-sm text-ink-soft">Save your CV to see the skills it names.</p>}
          {data.cv?.claims.length === 0 && <p className="text-sm text-ink-soft">No known skills were found in this text.</p>}
          <ul className="divide-y divide-line">
            {data.cv?.claims.map((c) => (
              <li key={c.id} className="py-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className={`font-semibold ${c.status === "rejected" ? "text-haze line-through" : "text-ink"}`}>{c.skill}</span>
                  <span className="flex gap-1.5" role="group" aria-label={`Decision for ${c.skill}`}>
                    {([["confirmed", "Confirm"], ["rejected", "Reject"]] as const).map(([value, label]) => (
                      <button
                        key={value}
                        aria-pressed={c.status === value}
                        disabled={decide.isPending}
                        onClick={() => decide.mutate({ id: c.id, status: c.status === value ? "pending" : value })}
                        className={`rounded-md border px-2.5 py-1 text-xs font-semibold transition ${
                          c.status === value ? "border-signal bg-signal text-white" : "border-line bg-card text-ink-soft hover:border-moss/50"
                        }`}
                      >
                        {label}
                      </button>
                    ))}
                  </span>
                </div>
                <p className="mt-1 text-sm text-ink-soft">“{c.source_span}”</p>
              </li>
            ))}
          </ul>
        </Panel>
      </div>
    </>
  );
};
