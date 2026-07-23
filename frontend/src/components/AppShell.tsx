import React from "react";
import { Sidebar } from "./Sidebar";

interface AppShellProps {
  children: React.ReactNode;
  /** Centre the content in the viewport — for loading and empty states. */
  center?: boolean;
}

export const AppShell: React.FC<AppShellProps> = ({ children, center }) => (
  <div className="flex h-screen overflow-hidden bg-canvas">
    <Sidebar />
    <main
      className={
        center
          ? "flex flex-1 flex-col items-center justify-center gap-3 overflow-y-auto px-5 py-8 text-haze"
          : "flex-1 overflow-y-auto overflow-x-hidden px-5 py-8 lg:px-10"
      }
    >
      {children}
    </main>
  </div>
);
