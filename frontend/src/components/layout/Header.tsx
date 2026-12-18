import { Search, Bell, LogOut } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../../context/AuthContext";

interface HeaderProps {
  title: string;
  description: string;
}

function Header({ title, description }: HeaderProps) {
  const navigate = useNavigate();
  const { user, logout } = useAuth();

  const handleLogout = () => {
    logout();
    navigate("/login", { replace: true });
  };

  const initials = user?.full_name
    ?.split(" ")
    .map((part) => part[0])
    .join("")
    .slice(0, 2)
    .toUpperCase() || "DM";

  return (
    <header className="relative z-30 flex min-h-16 shrink-0 items-center justify-between gap-3 border-b border-slate-200/80 bg-white/90 pl-16 pr-3 py-3 shadow-[0_2px_12px_rgba(15,23,42,0.025)] backdrop-blur-xl sm:min-h-[76px] sm:gap-4 sm:pl-16 sm:pr-5 lg:pl-7 lg:pr-7 xl:pl-9 xl:pr-9">
      <div className="min-w-0 flex-1">
        <h2 className="truncate text-base font-bold tracking-tight text-slate-900 sm:text-xl">
          {title}
        </h2>
        <p className="mt-0.5 hidden max-w-[48vw] truncate text-xs font-medium text-slate-500 sm:block sm:text-[13px]">
          {description}
        </p>
      </div>

      <div className="flex shrink-0 items-center gap-2 sm:gap-3">
        <button
          type="button"
          aria-label="Search documents"
          title="Search documents"
          className="flex h-10 w-10 items-center justify-center rounded-xl border border-slate-200 bg-slate-50/80 text-slate-600 transition hover:border-blue-200 hover:bg-blue-50 hover:text-blue-700"
        >
          <Search size={19} />
        </button>

        <button
          type="button"
          aria-label="Notifications"
          title="Notifications"
          className="relative flex h-10 w-10 items-center justify-center rounded-xl border border-transparent text-slate-500 transition hover:border-slate-200 hover:bg-slate-50 hover:text-slate-900"
        >
          <Bell size={19} />
          <span className="absolute right-2.5 top-2.5 h-2 w-2 rounded-full bg-blue-600 ring-2 ring-white" />
        </button>

        <div className="hidden h-9 w-px bg-slate-200 sm:block" />

        <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border border-blue-100 bg-gradient-to-br from-blue-100 via-indigo-100 to-blue-50 text-sm font-bold text-blue-700 shadow-sm">
          {initials}
        </div>

        <div className="hidden min-w-0 xl:block">
          <p className="max-w-36 truncate text-sm font-semibold text-slate-800">
            {user?.full_name || "User"}
          </p>
          <p className="max-w-36 truncate text-xs text-slate-500">
            {user?.email || ""}
          </p>
        </div>

        <button
          type="button"
          onClick={handleLogout}
          className="group inline-flex h-10 shrink-0 items-center justify-center gap-2 rounded-xl border border-slate-200 bg-white px-2.5 text-sm font-semibold text-slate-600 shadow-sm transition hover:border-red-200 hover:bg-red-50 hover:text-red-600 sm:px-3"
          aria-label="Logout"
        >
          <LogOut size={16} className="transition group-hover:-translate-x-0.5" />
          <span className="hidden sm:inline">Logout</span>
        </button>
      </div>
    </header>
  );
}

export default Header;

