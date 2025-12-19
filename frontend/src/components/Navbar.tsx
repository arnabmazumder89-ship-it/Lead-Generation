import React from "react";
import { Link, useNavigate } from "react-router-dom";
import { useCurrentUser, useLogout } from "../hooks/useAuthQuery";

export const Navbar: React.FC = () => {
  const { data: user } = useCurrentUser();
  const logoutMutation = useLogout();
  const navigate = useNavigate();

  const handleLogout = () => {
    logoutMutation.mutate(undefined, {
      onSuccess: () => {
        navigate("/login");
      },
    });
  };

  return (
    <nav className="bg-surface shadow-soft backdrop-blur border-b border-brand/20">
      <div className="container mx-auto px-4 max-w-full">
        <div className="flex justify-between items-center h-20 overflow-x-auto">
          <Link to="/" className="text-2xl font-semibold text-ink">
            Client Acquisition Platform
          </Link>

          {user && (
            <div className="flex items-center gap-6">
              <Link
                to="/dashboard"
                className="text-ink/80 hover:text-accent transition-colors"
              >
                Dashboard
              </Link>
              <Link
                to="/leads"
                className="text-ink/80 hover:text-accent transition-colors"
              >
                Leads
              </Link>
              <Link
                to="/analytics"
                className="text-ink/80 hover:text-accent transition-colors"
              >
                Analytics
              </Link>
              <div className="flex items-center gap-4">
                <span className="text-sm text-ink/70 bg-brand-softer/70 px-3 py-1 rounded-full">
                  {user.name}
                </span>
                <button
                  onClick={handleLogout}
                  disabled={logoutMutation.isPending}
                  className="text-sm font-medium text-accent hover:text-ink transition-colors disabled:opacity-40"
                >
                  {logoutMutation.isPending ? "Logging out..." : "Logout"}
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    </nav>
  );
};
