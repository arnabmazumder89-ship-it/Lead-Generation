import React, { useState } from "react";
import { Sidebar } from "../components/Sidebar";
import { Button } from "../components/Button";
import { Modal } from "../components/Modal";
import { useTenantMembers } from "../hooks/useTenantQuery";
import { tenantService } from "../services/tenantService";

export const TeamPage: React.FC = () => {
  const { data: members = [], isLoading, refetch } = useTenantMembers();
  const [showInviteModal, setShowInviteModal] = useState(false);
  const [inviteEmail, setInviteEmail] = useState("");
  const [inviteRole, setInviteRole] = useState<string>("member");
  const [inviting, setInviting] = useState(false);

  const handleInvite = async () => {
    if (!inviteEmail.trim()) return;

    setInviting(true);
    try {
      await tenantService.inviteUser(inviteEmail, inviteRole as any);
      setInviteEmail("");
      setShowInviteModal(false);
      refetch();
    } catch (error) {
      console.error("Failed to invite user:", error);
    } finally {
      setInviting(false);
    }
  };

  const handleRemoveMember = async (userId: number, userName: string) => {
    if (
      !confirm(`Are you sure you want to remove ${userName} from the team?`)
    ) {
      return;
    }

    try {
      await tenantService.removeMember(userId);
      refetch();
    } catch (error) {
      console.error("Failed to remove member:", error);
    }
  };

  const getRoleBadgeColor = (role: string) => {
    switch (role.toUpperCase()) {
      case "OWNER":
        return "bg-purple-100 text-purple-700";
      case "ADMIN":
        return "bg-blue-100 text-blue-700";
      case "MEMBER":
        return "bg-green-100 text-green-700";
      default:
        return "bg-gray-100 text-gray-700";
    }
  };

  return (
    <div className="flex min-h-screen bg-surface">
      <Sidebar />
      <div className="flex-1 p-4 lg:p-10 space-y-6 max-w-full overflow-x-hidden">
        {/* Header */}
        <div className="flex justify-between items-start">
          <div>
            <h1 className="text-3xl font-semibold text-ink">Team Members</h1>
            <p className="text-ink/70 mt-2">
              Manage team members, roles, and permissions
            </p>
          </div>
          <Button onClick={() => setShowInviteModal(true)}>
            + Invite Member
          </Button>
        </div>

        {/* Members List */}
        <div className="bg-white/90 backdrop-blur rounded-2xl shadow-card border border-brand/15 overflow-hidden">
          {isLoading ? (
            <div className="p-8 text-center text-ink/60">
              Loading members...
            </div>
          ) : members.length === 0 ? (
            <div className="p-8 text-center text-ink/60">
              No team members yet. Invite your first member!
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-brand/15">
                <thead className="bg-brand-softer/60">
                  <tr>
                    <th className="px-6 py-3 text-left text-xs font-semibold text-ink/70 uppercase tracking-wide">
                      Name
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-semibold text-ink/70 uppercase tracking-wide">
                      Email
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-semibold text-ink/70 uppercase tracking-wide">
                      Role
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-semibold text-ink/70 uppercase tracking-wide">
                      Status
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-semibold text-ink/70 uppercase tracking-wide">
                      Joined
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-semibold text-ink/70 uppercase tracking-wide">
                      Actions
                    </th>
                  </tr>
                </thead>
                <tbody className="bg-white/80 divide-y divide-brand/10">
                  {members.map((member: any) => (
                    <tr
                      key={member.id}
                      className="hover:bg-brand-softer/40 transition-colors"
                    >
                      <td className="px-6 py-4 whitespace-nowrap">
                        <div className="font-medium text-ink">
                          {member.name}
                        </div>
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-ink/70">
                        {member.email}
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap">
                        <span
                          className={`px-2 py-1 text-xs font-medium rounded ${getRoleBadgeColor(
                            member.role
                          )}`}
                        >
                          {member.role}
                        </span>
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap">
                        <span
                          className={`px-2 py-1 text-xs font-medium rounded ${
                            member.is_active
                              ? "bg-green-100 text-green-700"
                              : "bg-gray-100 text-gray-700"
                          }`}
                        >
                          {member.is_active ? "Active" : "Inactive"}
                        </span>
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-ink/70">
                        {member.created_at
                          ? new Date(member.created_at).toLocaleDateString()
                          : "N/A"}
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap">
                        {member.role !== "OWNER" && (
                          <button
                            onClick={() =>
                              handleRemoveMember(member.id, member.name)
                            }
                            className="text-red-600 hover:text-red-800 text-sm font-medium"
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
        </div>

        {/* Invite Modal */}
        <Modal
          isOpen={showInviteModal}
          onClose={() => setShowInviteModal(false)}
          title="Invite Team Member"
        >
          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-ink/70 mb-2">
                Email Address
              </label>
              <input
                type="email"
                value={inviteEmail}
                onChange={(e) => setInviteEmail(e.target.value)}
                placeholder="team@example.com"
                className="w-full px-4 py-2 border border-brand/30 rounded-lg focus:outline-none focus:ring-2 focus:ring-accent"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-ink/70 mb-2">
                Role
              </label>
              <select
                value={inviteRole}
                onChange={(e) => setInviteRole(e.target.value)}
                className="w-full px-4 py-2 border border-brand/30 rounded-lg focus:outline-none focus:ring-2 focus:ring-accent"
              >
                <option value="member">Member</option>
                <option value="admin">Admin</option>
              </select>
            </div>
            <div className="flex gap-2 pt-4">
              <Button onClick={handleInvite} disabled={inviting}>
                {inviting ? "Sending..." : "Send Invitation"}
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
      </div>
    </div>
  );
};
