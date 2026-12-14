
import type { ReactNode } from "react";
import Sidebar from "./Sidebar";
import Header from "./Header";

interface AppLayoutProps {
  title: string;
  description: string;
  children: ReactNode;
}

function AppLayout({
  title,
  description,
  children,
}: AppLayoutProps) {
  return (
    <div className="flex h-screen overflow-hidden bg-slate-50">

      {/* Left sidebar */}
      <Sidebar />

      {/* Main application area */}
      <div className="flex min-w-0 flex-1 flex-col">

        {/* Top header */}
        <Header
          title={title}
          description={description}
        />

        {/* Page content */}
        <main className="flex-1 overflow-y-auto p-8">
          {children}
        </main>

      </div>
    </div>
  );
}

export default AppLayout;