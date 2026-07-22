import React, { useState } from "react";
import { Sidebar } from "../components/Sidebar";
import { Button } from "../components/Button";
import { Modal } from "../components/Modal";
import { Icon } from "../components/Icon";
import { useTenantMembers } from "../hooks/useTenantQuery";
import { tenantService } from "../services/tenantService";

// Roles read as a ladder of authority, so they take the system's own
// hierarchy of colour: vermilion for the owner, moss for admins, quiet
// grey for everyone else.
const ROLE_STYLES: Record<string, string> = {
  OWNER: "bg-signal/15 text-signal-deep",
  ADMIN: "bg-moss/15 text-moss",
  MEMBER: "bg-brand-softer text-ink-soft",
};

const roleStyle = (role: string) =>
  ROLE_STYLES[role.toUpperCase()] ?? ROLE_STYLES.MEMBER;

export const TeamPage: React.FC = () => {
  const { data: members = [], isLoading, refetch } = useTenantMembers();
  const [showInviteModal, setShowInviteModal] = useState(false);
  const [inviteEmail, setInviteEmail] = useState("");
  const [inviteRole, setInviteRole] = useState<string>("member");
  const [inviting, setInviting] = useState(false);
  const [inviteError, setInviteError] = useState<string | null>(null);

  const handleInvite = async () => {
    if (!inviteEmail.trim()) return;

    setInviting(true);
    setInviteError(null);
    try {
      await tenantService.inviteUser(inviteEmail, inviteRole as any);
      setInviteEmail("");
      setShowInviteModal(false);
      refetch();
    } catch (error: any) {
      setInviteError(
        error?.message || "That invitation didn't send. Check the address."
      );
    } finally {
      setInviting(false);
    }
  };

  const handleRemoveMember = async (userId: number, userName: string) => {
    if (!confirm(`Remove ${userName} from the team?`)) {
      return;
    }

    try {
      await tenantService.removeMember(userId);
      refetch();
    } catch (error) {
      console.error("Failed to remove member:", error);
    }
  };

  const th =
    "px-6 py-3 text-left font-mono text-[11px] font-semibold uppercase tracking-widest text-haze";

  return (
    <div className="flex min-h-screen bg-canvas">
      <Sidebar />
      <main className="max-w-full flex-1 overflow-x-hidden px-5 py-8 lg:px-10">
        <header className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="eyebrow">Team</p>
            <h1 className="mt-2 font-display text-3xl font-semibold tracking-tight text-ink">
              Who can work the pipeline
            </h1>
            <p className="mt-1 text-sm text-haze">
              Invite teammates and set what each one can do.
            </p>
          </div>
          <Button onClick={() => setShowInviteModal(true)}>
            <Icon name="plus" size={16} />
            Invite member
          </Button>
        </header>

        <section className="mt-8 animate-rise-in overflow-hidden rounded-xl border border-line bg-card shadow-card">
          {isLoading ? (
            <div className="flex flex-col items-center gap-3 py-16 text-haze">
              <span className="h-6 w-6 animate-spin rounded-full border-2 border-line border-t-signal" />
              <span className="font-mono text-xs uppercase tracking-widest">
                Loading team…
              </span>
            </div>
          ) : members.length === 0 ? (
            <div className="flex flex-col items-center gap-2 px-6 py-16 text-center">
              <Icon name="team" size={26} className="text-haze" />
              <p className="text-sm font-medium text-ink">
                You're the only one here
              </p>
              <p className="max-w-xs text-sm text-haze">
                Invite a teammate to share the pipeline with them.
              </p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="min-w-full">
                <thead>
                  <tr className="border-b border-line bg-brand-softer/40">
                    <th className={th}>Name</th>
                    <th className={th}>Email</th>
                    <th className={th}>Role</th>
                    <th className={th}>Status</th>
                    <th className={th}>Joined</th>
                    <th className={`${th} text-right`}>
                      <span className="sr-only">Actions</span>
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-line">
                  {members.map((member: any) => (
                    <tr
                      key={member.id}
                      className="transition-colors hover:bg-brand-softer/30"
                    >
                      <td className="whitespace-nowrap px-6 py-4">
                        <div className="flex items-center gap-3">
                          <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-brand-softer font-display text-sm font-semibold text-moss">
                            {member.name?.charAt(0)?.toUpperCase() || "?"}
                          </span>
                          <span className="text-sm font-semibold text-ink">
                            {member.name}
                          </span>
                        </div>
                      </td>
                      <td className="whitespace-nowrap px-6 py-4 font-mono text-xs text-haze">
                        {member.email}
                      </td>
                      <td className="whitespace-nowrap px-6 py-4">
                        <span
                          className={`rounded px-1.5 py-0.5 font-mono text-[11px] font-semibold uppercase tracking-widest ${roleStyle(
                            member.role
                          )}`}
                        >
                          {member.role}
                        </span>
                      </td>
                      <td className="whitespace-nowrap px-6 py-4">
                        <span className="inline-flex items-center gap-2 font-mono text-[11px] uppercase tracking-widest text-ink-soft">
                          <span
                            className="h-1.5 w-1.5 rounded-full"
                            style={{
                              background: member.is_active
                                ? "#4C7A5B"
                                : "#B4BBB6",
                            }}
                          />
                          {member.is_active ? "Active" : "Inactive"}
                        </span>
                      </td>
                      <td className="whitespace-nowrap px-6 py-4 font-mono text-xs tnum text-haze">
                        {member.created_at
                          ? new Date(member.created_at).toLocaleDateString()
                          : "—"}
                      </td>
                      <td className="whitespace-nowrap px-6 py-4 text-right">
                        {member.role !== "OWNER" && (
                          <button
                            onClick={() =>
                              handleRemoveMember(member.id, member.name)
                            }
                            className="font-mono text-[11px] uppercase tracking-wider text-haze transition hover:text-signal-deep"
                          >
                            Remove
                          </button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>

        <Modal
          isOpen={showInviteModal}
          onClose={() => setShowInviteModal(false)}
          eyebrow="Team"
          title="Invite a teammate"
          size="sm"
          height="short"
        >
          <div className="space-y-5">
            {inviteError && (
              <div className="rounded-lg border border-signal/30 bg-signal/5 px-4 py-3 text-sm text-signal-deep">
                {inviteError}
              </div>
            )}
            <div>
              <label className="field-label" htmlFor="invite-email">
                Email address
              </label>
              <input
                id="invite-email"
                type="email"
                value={inviteEmail}
                onChange={(e) => setInviteEmail(e.target.value)}
                placeholder="teammate@acme.com"
                className="field-input"
              />
            </div>
            <div>
              <label className="field-label" htmlFor="invite-role">
                Role
              </label>
              <select
                id="invite-role"
                value={inviteRole}
                onChange={(e) => setInviteRole(e.target.value)}
                className="field-input"
              >
                <option value="member">Member — works leads</option>
                <option value="admin">Admin — also manages the team</option>
              </select>
            </div>
            <div className="flex gap-3 border-t border-line pt-5">
              <Button
                onClick={handleInvite}
                disabled={inviting || !inviteEmail.trim()}
              >
                {inviting ? "Sending…" : "Send invitation"}
              </Button>
              <Button
                variant="secondary"
                onClick={() => setShowInviteModal(false)}
              >
                Cancel
              </Button>
            </div>
          </div>
        </Modal>
      </main>
    </div>
  );
};
