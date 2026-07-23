import React, { useEffect, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { useCurrentUser, useLogout } from "../hooks/useAuthQuery";
import { Icon, IconName } from "./Icon";
import { Wordmark } from "./Wordmark";

interface NavItem {
  to: string;
  label: string;
  icon: IconName;
}

const NAV_ITEMS: NavItem[] = [
  { to: "/dashboard", label: "Dashboard", icon: "dashboard" },
  { to: "/leads", label: "Leads", icon: "leads" },
  { to: "/analytics", label: "Analytics", icon: "analytics" },
  { to: "/ai-tools", label: "AI Tools", icon: "ai" },
  { to: "/campaigns", label: "Campaigns", icon: "campaigns" },
  { to: "/scrapers", label: "Scrapers", icon: "scrapers" },
  { to: "/team", label: "Team", icon: "team" },
  { to: "/settings", label: "Settings", icon: "settings" },
];

const COLLAPSE_KEY = "sidebar:collapsed";

/** Nav list, shared by the desktop rail and the mobile drawer. */
const NavList: React.FC<{
  collapsed?: boolean;
  onNavigate?: () => void;
}> = ({ collapsed = false, onNavigate }) => {
  const { pathname } = useLocation();

  return (
    <nav
      aria-label="Main"
      className={`flex-1 space-y-1 overflow-y-auto px-3 ${
        collapsed ? "pt-4" : "pt-2"
      }`}
    >
      {NAV_ITEMS.map((item) => {
        const active = pathname === item.to;
        return (
          <Link
            key={item.to}
            to={item.to}
            onClick={onNavigate}
            aria-current={active ? "page" : undefined}
            aria-label={collapsed ? item.label : undefined}
            title={collapsed ? item.label : undefined}
            // overflow-hidden + nowrap: the label mounts at full width while
            // the rail is still animating from 80px, so without clipping it
            // wraps on top of the icon for the length of the transition.
            className={`group relative flex items-center gap-3 overflow-hidden whitespace-nowrap rounded-lg px-3 py-2.5 text-sm transition-colors ${
              collapsed ? "justify-center" : ""
            } ${
              active
                ? "bg-white/[0.06] text-white"
                : "text-white/70 hover:bg-white/[0.04] hover:text-white"
            }`}
          >
            {active && (
              <span className="absolute left-0 top-1/2 h-5 w-[3px] -translate-y-1/2 rounded-r-full bg-signal" />
            )}
            <Icon
              name={item.icon}
              size={19}
              className={`shrink-0 ${active ? "text-signal" : "text-current"}`}
            />
            {!collapsed && <span className="font-medium">{item.label}</span>}
          </Link>
        );
      })}
    </nav>
  );
};

/** Signed-in user block with sign-out. */
const UserFooter: React.FC<{ collapsed?: boolean }> = ({
  collapsed = false,
}) => {
  const navigate = useNavigate();
  const { data: user } = useCurrentUser();
  const logout = useLogout();

  if (!user) return null;

  const signOut = () =>
    logout.mutate(undefined, { onSuccess: () => navigate("/login") });

  return (
    <div
      className={`mt-auto border-t border-chrome-line/60 py-4 ${
        collapsed ? "px-2" : "px-4"
      }`}
    >
      <div
        className={`flex items-center gap-3 ${
          collapsed ? "justify-center" : ""
        }`}
      >
        <div
          className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-signal/15 font-display text-sm font-semibold text-signal-soft ring-1 ring-signal/25"
          title={collapsed ? user.name : undefined}
        >
          {user.name?.charAt(0)?.toUpperCase() || "U"}
        </div>
        {!collapsed && (
          <div className="min-w-0 flex-1">
            <p className="truncate text-sm font-semibold text-white">
              {user.name}
            </p>
            <button
              onClick={signOut}
              className="font-mono text-[11px] uppercase tracking-wider text-white/60 transition hover:text-signal-soft disabled:opacity-40"
              disabled={logout.isPending}
            >
              {logout.isPending ? "Signing out…" : "Sign out"}
            </button>
          </div>
        )}
      </div>
      {collapsed && (
        <button
          onClick={signOut}
          className="mt-3 flex w-full justify-center rounded-md py-1.5 text-white/60 transition hover:bg-white/10 hover:text-signal-soft disabled:opacity-40"
          disabled={logout.isPending}
          aria-label="Sign out"
          title="Sign out"
        >
          <Icon name="logout" size={16} />
        </button>
      )}
    </div>
  );
};

/** Desktop rail. Hidden below md, where MobileNav takes over. */
export const Sidebar: React.FC = () => {
  const [isCollapsed, setIsCollapsed] = useState(
    () => localStorage.getItem(COLLAPSE_KEY) === "true"
  );

  useEffect(() => {
    localStorage.setItem(COLLAPSE_KEY, String(isCollapsed));
  }, [isCollapsed]);

  return (
    <aside
      className={`hidden h-full shrink-0 flex-col overflow-hidden bg-chrome text-white shadow-chrome transition-[width] duration-300 md:flex ${
        isCollapsed ? "w-20" : "w-64"
      }`}
    >
      {/* Collapsed, the mark and the toggle stack: side by side they don't fit
          80px, and the toggle used to be absolutely positioned over the mark. */}
      <div
        className={`flex border-b border-chrome-line/60 ${
          isCollapsed
            ? "flex-col items-center gap-2 px-2 py-4"
            : "items-center gap-2 px-5 py-5"
        }`}
      >
        {isCollapsed ? (
          <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-md bg-signal text-white">
            <Icon name="signal" size={18} strokeWidth={2} />
          </span>
        ) : (
          <Wordmark size="sm" className="min-w-0 flex-1" />
        )}
        <button
          onClick={() => setIsCollapsed((prev) => !prev)}
          type="button"
          className="shrink-0 rounded-md p-1.5 text-white/60 transition hover:bg-white/10 hover:text-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-signal/60"
          aria-label={isCollapsed ? "Expand sidebar" : "Collapse sidebar"}
          aria-expanded={!isCollapsed}
        >
          <Icon name={isCollapsed ? "chevron-right" : "chevron-left"} size={16} />
        </button>
      </div>

      {!isCollapsed && (
        <p className="px-5 pb-2 pt-5 font-mono text-[10px] uppercase tracking-widest text-white/50">
          Workspace
        </p>
      )}

      <NavList collapsed={isCollapsed} />
      <UserFooter collapsed={isCollapsed} />
    </aside>
  );
};

/**
 * Mobile top bar and drawer. Below md the 256px rail would leave roughly 80px
 * of usable content width, so navigation moves off-canvas instead.
 */
export const MobileNav: React.FC = () => {
  const [isOpen, setIsOpen] = useState(false);
  const { pathname } = useLocation();

  // Close on route change and on Escape, and hold the page still while open.
  useEffect(() => setIsOpen(false), [pathname]);

  useEffect(() => {
    if (!isOpen) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") setIsOpen(false);
    };
    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, [isOpen]);

  return (
    <>
      <div className="flex shrink-0 items-center justify-between border-b border-chrome-line/60 bg-chrome px-4 py-3 md:hidden">
        <Wordmark size="sm" />
        <button
          onClick={() => setIsOpen(true)}
          type="button"
          className="rounded-md p-2 text-white/70 transition hover:bg-white/10 hover:text-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-signal/60"
          aria-label="Open navigation"
          aria-expanded={isOpen}
        >
          <Icon name="menu" size={20} />
        </button>
      </div>

      {isOpen && (
        <div className="fixed inset-0 z-[100] md:hidden">
          <div
            className="absolute inset-0 bg-chrome/70 backdrop-blur-sm"
            onClick={() => setIsOpen(false)}
            role="presentation"
          />
          <div
            role="dialog"
            aria-modal="true"
            aria-label="Navigation"
            className="absolute inset-y-0 left-0 flex w-72 max-w-[85vw] animate-rise-in flex-col overflow-hidden bg-chrome text-white shadow-chrome"
          >
            <div className="flex items-center justify-between border-b border-chrome-line/60 px-5 py-4">
              <Wordmark size="sm" className="min-w-0 flex-1" />
              <button
                onClick={() => setIsOpen(false)}
                type="button"
                className="shrink-0 rounded-md p-1.5 text-white/60 transition hover:bg-white/10 hover:text-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-signal/60"
                aria-label="Close navigation"
              >
                <Icon name="close" size={16} strokeWidth={2} />
              </button>
            </div>
            <NavList onNavigate={() => setIsOpen(false)} />
            <UserFooter />
          </div>
        </div>
      )}
    </>
  );
};
