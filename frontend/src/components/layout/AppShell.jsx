import React, { useState } from "react";
import { Outlet } from "react-router-dom";
import Sidebar from "./Sidebar";
import TopNav from "./TopNav";

export default function AppShell() {
  const [sidebarOpen, setSidebarOpen] = useState(false);

  return (
    <div className="min-h-[100dvh] bg-slate-50 flex overflow-x-hidden">
      <Sidebar open={sidebarOpen} onClose={() => setSidebarOpen(false)} />
      <div className="flex-1 min-w-0 lg:ml-60 flex flex-col min-h-[100dvh]">
        <TopNav onMenuClick={() => setSidebarOpen(true)} />
        <main className="flex-1 min-w-0 p-3.5 sm:p-6 pb-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
