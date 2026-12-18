import { useState, type ReactNode } from "react";
import Sidebar from "./Sidebar";
import Header from "./Header";

interface AppLayoutProps {
  title: string;
  description: string;
  children: ReactNode;
}

function AppLayout({ title, description, children }: AppLayoutProps) {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [desktopSidebarOpen, setDesktopSidebarOpen] = useState(true);

  const handleMenuClick = () => {
    if (window.innerWidth >= 1024) {
      setDesktopSidebarOpen((open) => !open);
    } else {
      setMobileMenuOpen((open) => !open);
    }
  };

  return (
    <div className="flex h-dvh min-h-0 overflow-hidden bg-slate-50">
      <Sidebar
        mobileOpen={mobileMenuOpen}
        desktopOpen={desktopSidebarOpen}
        onClose={() => setMobileMenuOpen(false)}
        onToggle={handleMenuClick}
      />

      <div className="flex min-h-0 min-w-0 flex-1 flex-col">
        <Header title={title} description={description} />
        <main className="min-h-0 min-w-0 flex-1 overflow-x-hidden overflow-y-auto p-3 sm:p-5 lg:p-6 xl:p-8">
          {children}
        </main>
      </div>
    </div>
  );
}

export default AppLayout;
