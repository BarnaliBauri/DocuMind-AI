import {
  LayoutDashboard,
  Files,
  FolderKanban,
  MessageSquare,
  Search,
  Settings,
  BrainCircuit,
  X,
  Menu,
  Sparkles,
  ClipboardCheck,
  Layers3,
  Scan,
  Columns2,
  FileSearch,
  FileDown,
} from "lucide-react";

import { NavLink } from "react-router-dom";

interface SidebarProps {
  mobileOpen: boolean;
  desktopOpen: boolean;
  onClose: () => void;
  onToggle: () => void;
}

const navigationGroups = [
  {
    title: "Workspace",
    items: [
      { name: "Dashboard", icon: LayoutDashboard, path: "/dashboard" },
      { name: "Documents", icon: Files, path: "/documents" },
      { name: "Collections", icon: FolderKanban, path: "/collections" },
    ],
  },
  {
    title: "AI Understanding",
    items: [
      { name: "AI Chat", icon: MessageSquare, path: "/chat" },
      { name: "Semantic Search", icon: Search, path: "/search" },
      { name: "Summarization", icon: Sparkles, path: "/summarization" },
    ],
  },
  {
    title: "Document Analysis",
    items: [
      { name: "Comparison", icon: Columns2, path: "/comparison" },
      {
        name: "Information Extraction",
        icon: Scan,
        path: "/information-extraction",
      },
    ],
  },
  {
    title: "Learning",
    items: [
      { name: "MCQ Generator", icon: ClipboardCheck, path: "/mcq" },
      { name: "Flashcards", icon: Layers3, path: "/flashcards" },
    ],
  },
  {
    title: "Evidence & Output",
    items: [
      { name: "Source Explorer", icon: FileSearch, path: "/source-explorer" },
      { name: "Export Center", icon: FileDown, path: "/export-center" },
    ],
  },
  {
    title: "Account",
    items: [{ name: "Settings", icon: Settings, path: "/settings" }],
  },
];

function Sidebar({ mobileOpen, desktopOpen, onClose, onToggle }: SidebarProps) {
  return (
    <>
      {mobileOpen && (
        <button
          type="button"
          aria-label="Close navigation menu"
          onClick={onClose}
          className="fixed inset-0 z-40 bg-slate-950/50 backdrop-blur-[3px] lg:hidden"
        />
      )}

      {!mobileOpen && (
        <button
          type="button"
          aria-label="Open navigation sidebar"
          title="Open sidebar"
          onClick={onToggle}
          className="fixed left-3 top-3 z-40 flex h-10 w-10 items-center justify-center rounded-xl border border-slate-200 bg-white text-slate-700 shadow-md transition hover:border-blue-200 hover:bg-blue-50 hover:text-blue-700 lg:hidden"
        >
          <Menu size={20} />
        </button>
      )}

      <aside
        className={`fixed inset-y-0 left-0 z-50 flex h-dvh w-[min(18rem,85vw)] shrink-0 flex-col border-r border-slate-800/80 bg-[#111b32] text-white shadow-2xl transition-transform duration-300 ease-in-out ${
          mobileOpen ? "translate-x-0" : "-translate-x-full"
        } ${
          desktopOpen
            ? "lg:relative lg:z-20 lg:h-dvh lg:w-64 lg:translate-x-0 lg:shadow-none"
            : "lg:relative lg:z-20 lg:h-dvh lg:w-16 lg:translate-x-0 lg:overflow-hidden lg:shadow-none"
        }`}
      >
        {!desktopOpen && (
          <button
            type="button"
            aria-label="Open navigation sidebar"
            title="Open sidebar"
            onClick={onToggle}
            className="absolute left-3 top-5 z-10 hidden h-10 w-10 items-center justify-center rounded-xl border border-white/10 bg-white/[0.06] text-slate-300 transition hover:bg-white/10 hover:text-white lg:flex"
          >
            <Menu size={20} />
          </button>
        )}
        <div className={`relative flex h-20 shrink-0 items-center gap-3 border-b border-white/[0.08] px-5 sm:px-6 ${desktopOpen ? "" : "lg:hidden"}`}>
          <div className="absolute bottom-0 left-6 right-6 h-px bg-gradient-to-r from-transparent via-blue-400/40 to-transparent" />
          <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl border border-blue-300/20 bg-gradient-to-br from-blue-500 to-indigo-600 text-white shadow-lg shadow-blue-950/40">
            <BrainCircuit size={24} strokeWidth={2.2} />
          </div>
          <div className="min-w-0">
            <h1 className="truncate text-[17px] font-bold tracking-tight text-white">
              DocuMind AI
            </h1>
            <p className="mt-0.5 truncate text-[11px] font-medium tracking-wide text-slate-400">
              DOCUMENT INTELLIGENCE
            </p>
          </div>
          <button
            type="button"
            aria-label="Close navigation sidebar"
            title="Close sidebar"
            onClick={onToggle}
            className="ml-auto flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-white/10 text-slate-400 transition hover:border-white/20 hover:bg-white/10 hover:text-white"
          >
            <X size={19} />
          </button>
        </div>

        <nav className={`min-h-0 flex-1 space-y-6 overflow-x-hidden overflow-y-auto px-3 py-6 sm:px-4 ${desktopOpen ? "" : "lg:hidden"}`}>
          {navigationGroups.map((group) => (
            <div key={group.title}>
              <p className="mb-2.5 px-3 text-[10px] font-bold uppercase tracking-[0.17em] text-slate-500">
                {group.title}
              </p>
              <div className="space-y-1">
                {group.items.map((item) => {
                  const Icon = item.icon;
                  return (
                    <NavLink
                      key={item.path}
                      to={item.path}
                      onClick={onClose}
                      className={({ isActive }) =>
                        `group relative flex min-h-10 items-center gap-3 rounded-xl px-3 py-2.5 text-[13px] font-medium transition-all duration-200 ${
                          isActive
                            ? "bg-gradient-to-r from-blue-500/20 to-indigo-500/10 text-white shadow-[inset_0_0_0_1px_rgba(96,165,250,0.18)]"
                            : "text-slate-400 hover:bg-white/[0.055] hover:text-white"
                        }`
                      }
                    >
                      {({ isActive }) => (
                        <>
                          {isActive && (
                            <span className="absolute bottom-2 left-0 top-2 w-[3px] rounded-r-full bg-blue-400 shadow-[0_0_10px_rgba(96,165,250,0.7)]" />
                          )}
                          <span
                            className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-lg transition-all duration-200 ${
                              isActive
                                ? "bg-blue-500/20 text-blue-300"
                                : "text-slate-500 group-hover:bg-white/[0.06] group-hover:text-slate-200"
                            }`}
                          >
                            <Icon size={17} strokeWidth={1.9} />
                          </span>
                          <span className="min-w-0 flex-1 truncate">
                            {item.name}
                          </span>
                          {isActive && (
                            <span className="h-1.5 w-1.5 shrink-0 rounded-full bg-blue-400 shadow-[0_0_8px_rgba(96,165,250,0.8)]" />
                          )}
                        </>
                      )}
                    </NavLink>
                  );
                })}
              </div>
            </div>
          ))}
        </nav>

        <div className={`shrink-0 border-t border-white/[0.08] p-3 sm:p-4 ${desktopOpen ? "" : "lg:hidden"}`}>
          <div className="flex min-w-0 items-center gap-3 rounded-xl border border-white/[0.07] bg-white/[0.045] p-3 transition hover:bg-white/[0.075]">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border border-blue-300/15 bg-gradient-to-br from-blue-500/25 to-indigo-500/20 text-sm font-bold text-blue-200">
              DM
            </div>
            <div className="min-w-0">
              <p className="truncate text-xs font-semibold text-slate-200">
                DocuMind Workspace
              </p>
              <p className="mt-0.5 truncate text-[11px] text-slate-500">
                Document Intelligence
              </p>
            </div>
          </div>
          <p className="mt-3 text-center text-[10px] font-medium tracking-wide text-slate-600">
            DOCUMIND AI
          </p>
        </div>
      </aside>
    </>
  );
}

export default Sidebar;




