import React from "react";
import { Outlet } from "react-router-dom";
import { Sidebar, MobileNav } from "./Sidebar";

/**
 * Layout for every signed-in page: fixed-height viewport, static chrome, and a
 * main column that scrolls on its own.
 *
 * Mounted once as a route layout rather than per page. Per page, every
 * navigation remounted the sidebar and reset its collapsed state.
 *
 * The sidebar used to be `sticky top-0 h-screen`, which silently stopped
 * sticking: the app root sets `overflow-x-hidden`, and CSS promotes the other
 * axis from `visible` to `auto` whenever one axis is not `visible`. That made
 * the root a scroll container, so the sidebar stuck to *it* rather than to the
 * viewport — and on any page taller than 100vh the sidebar simply ended
 * partway down and left bare canvas beneath it. Scrolling `main` instead of the
 * document removes the dependency on sticky altogether.
 */
export const AppShell: React.FC = () => (
  // .h-viewport is 100vh with a 100dvh override (see index.css) — on mobile,
  // 100vh spans the strip behind the collapsing URL bar, which the shell would
  // otherwise clip out of reach.
  <div className="flex h-viewport overflow-hidden bg-canvas">
    <Sidebar />
    <div className="flex min-w-0 flex-1 flex-col">
      <MobileNav />
      <main
        id="main-content"
        className="flex-1 overflow-y-auto overflow-x-hidden px-5 py-8 lg:px-10"
      >
        <Outlet />
      </main>
    </div>
  </div>
);

/**
 * Centred block for loading and empty states inside a page.
 *
 * Deliberately `min-h`, not `h-full` + `justify-center`: a centred flex child
 * that outgrows its container has its top clipped and unreachable.
 */
export const PageState: React.FC<{ children: React.ReactNode }> = ({
  children,
}) => (
  <div className="flex min-h-[60vh] flex-col items-center justify-center gap-3 text-center text-ink-soft">
    {children}
  </div>
);
