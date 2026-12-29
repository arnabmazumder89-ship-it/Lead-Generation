import React from "react";
import { Outlet } from "react-router-dom";
import { Sidebar, MobileNav } from "./Sidebar";

/** Fixed-height viewport: static chrome, and a main column that scrolls on its own. */
export const AppShell: React.FC = () => (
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
