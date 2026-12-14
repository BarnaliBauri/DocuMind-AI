
import {
  LayoutDashboard,
  Files,
  MessageSquare,
  Search,
  Settings,
  BrainCircuit,
  Sparkles,
  Columns2,
} from "lucide-react";

import { NavLink } from "react-router-dom";

const navigation = [
  {
    name: "Dashboard",
    icon: LayoutDashboard,
    path: "/dashboard",
  },
  {
    name: "Documents",
    icon: Files,
    path: "/documents",
  },
  {
    name: "AI Chat",
    icon: MessageSquare,
    path: "/chat",
  },
  {
    name: "Semantic Search",
    icon: Search,
    path: "/search",
  },
  {
    name: "AI Summarization",
    icon: Sparkles,
    path: "/summarization",
  },
  {
    name: "Document Comparison",
    icon: Columns2,
    path: "/comparison",
  },
];

function Sidebar() {
  return (
    <aside className="flex h-screen w-64 flex-col border-r border-slate-200 bg-white">
      {/* Logo */}
      <div className="flex h-20 items-center gap-3 border-b border-slate-100 px-6">
        <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-600 text-white">
          <BrainCircuit size={24} />
        </div>

        <div>
          <h1 className="text-lg font-bold text-slate-900">
            DocuMind AI
          </h1>
          <p className="text-xs text-slate-500">
            Document Intelligence
          </p>
        </div>
      </div>

      {/* Navigation */}
      <nav className="flex-1 space-y-2 overflow-y-auto px-4 py-6">
        <p className="mb-4 px-3 text-xs font-semibold uppercase tracking-wider text-slate-400">
          Workspace
        </p>

        {navigation.map((item) => {
          const Icon = item.icon;

          return (
            <NavLink
              key={item.path}
              to={item.path}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-lg px-3 py-3 text-sm font-medium transition-all duration-200 ${
                  isActive
                    ? "bg-blue-50 text-blue-600 shadow-sm"
                    : "text-slate-600 hover:bg-blue-50 hover:text-blue-600"
                }`
              }
            >
              <Icon size={19} />
              {item.name}
            </NavLink>
          );
        })}
      </nav>

      {/* Bottom navigation */}
      <div className="border-t border-slate-100 p-4">
        <NavLink
          to="/settings"
          className={({ isActive }) =>
            `flex items-center gap-3 rounded-lg px-3 py-3 text-sm font-medium transition ${
              isActive
                ? "bg-blue-50 text-blue-600"
                : "text-slate-600 hover:bg-blue-50 hover:text-blue-600"
            }`
          }
        >
          <Settings size={19} />
          Settings
        </NavLink>

        <div className="mt-3 flex items-center gap-3 rounded-lg bg-slate-50 p-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-full bg-blue-100 text-sm font-bold text-blue-700">
            DM
          </div>

          <div>
            <p className="text-sm font-semibold text-slate-800">
              DocuMind User
            </p>
            <p className="text-xs text-slate-500">
              Workspace
            </p>
          </div>
        </div>
      </div>
    </aside>
  );
}

export default Sidebar;