import React, { useState } from "react";
import { api, Draft, useChange } from "../lib/api";
import { Button } from "./Button";
import { Badge, ErrorNote, Field } from "./ui";

/** Mount with key={content_hash}: a new revision starts from the saved text. */
export const DraftEditor: React.FC<{ draft: Draft }> = ({ draft }) => {
  const [subject, setSubject] = useState(draft.subject);
  const [body, setBody] = useState(draft.body);
  const [exported, setExported] = useState<{ text: string; apply_url: string } | null>(null);
  const [copied, setCopied] = useState("");
  const dirty = subject !== draft.subject || body !== draft.body;

  const save = useChange(() => api(`/drafts/${draft.id}/revisions`, "POST", { subject, body }));
  const doExport = useChange(() =>
    api<{ text: string; apply_url: string }>(`/drafts/${draft.id}/export`, "POST", { content_hash: draft.content_hash })
  );

  return (
    <div className="space-y-4">
      <p className="flex flex-wrap items-center gap-2 text-xs text-haze">
        <Badge>Version {draft.revision_no}</Badge>
        {draft.author === "owner" ? "Edited by you" : draft.author === "template" ? "Written from the template" : `Written by ${draft.author} on this computer`}
      </p>
      <ErrorNote error={save.error ?? doExport.error} />
      <Field label="Subject">
        <input className="field-input" maxLength={200} value={subject} onChange={(e) => setSubject(e.target.value)} />
      </Field>
      <Field label="Message">
        <textarea className="field-input min-h-[260px]" maxLength={5000} value={body} onChange={(e) => setBody(e.target.value)} />
      </Field>

      {draft.blockers.length > 0 && (
        <div className="rounded-lg border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-900">
          <p className="font-semibold">Not ready to use yet</p>
          <ul className="mt-1 list-disc space-y-0.5 pl-5">
            {draft.blockers.map((b) => <li key={b.message}>{b.message}</li>)}
          </ul>
        </div>
      )}

      <div className="flex flex-wrap items-center gap-2">
        <Button variant="secondary" disabled={!dirty || !subject.trim() || !body.trim() || save.isPending} onClick={() => save.mutate()}>
          {save.isPending ? "Saving…" : "Save as new version"}
        </Button>
        <Button disabled={dirty || draft.blockers.length > 0 || doExport.isPending} onClick={() => doExport.mutate(undefined, { onSuccess: setExported })}>
          Export
        </Button>
        <span className="text-xs text-haze">{dirty ? "Save your changes before exporting." : "This app never sends messages."}</span>
      </div>

      {exported && (
        <div className="space-y-3 rounded-lg border border-line bg-canvas p-4">
          <pre className="whitespace-pre-wrap font-sans text-sm text-ink">{exported.text}</pre>
          <div className="flex flex-wrap items-center gap-3 text-sm">
            <Button variant="secondary" onClick={() =>
              navigator.clipboard.writeText(exported.text).then(() => setCopied("Copied"), () => setCopied("Couldn't copy. Select the text instead."))}>
              Copy text
            </Button>
            <a href={exported.apply_url} target="_blank" rel="noreferrer" className="font-semibold text-signal underline">Open the job page</a>
            <span role="status" className="text-haze">{copied}</span>
          </div>
        </div>
      )}
    </div>
  );
};
