
import { useNavigate } from "react-router-dom";
import {
  User,
  Mail,
  CalendarDays,
  ShieldCheck,
  LogOut,
  Settings,
} from "lucide-react";

import AppLayout from "../../components/layout/AppLayout";
import { useAuth } from "../../context/AuthContext";

function SettingsPage() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate("/login", { replace: true });
  };

  const formattedDate = user?.created_at
    ? new Date(user.created_at).toLocaleDateString("en-IN", {
        day: "numeric",
        month: "long",
        year: "numeric",
      })
    : "Not available";

  return (
    <AppLayout
      title="Settings"
      description="Manage your account and workspace preferences."
    >
      <div className="premium-workspace mx-auto w-full max-w-5xl space-y-7 sm:space-y-8">

        {/* Page heading */}
        <section>
          <div className="mb-3 flex items-center gap-2">
            <div className="rounded-lg bg-indigo-100 p-2">
              <Settings className="h-5 w-5 text-indigo-600" />
            </div>

            <span className="text-sm font-semibold text-indigo-600">
              Account Management
            </span>
          </div>

          <h2 className="text-2xl font-bold text-slate-900">
            Your Settings
          </h2>

          <p className="mt-2 text-sm text-slate-500">
            View your account information and manage your DocuMind AI session.
          </p>
        </section>

        {/* Profile card */}
        <section className="premium-panel rounded-2xl border border-slate-200/80 bg-white p-5 shadow-sm transition-shadow duration-300 hover:shadow-md sm:p-6">

          <div className="flex flex-wrap items-center gap-4 border-b border-slate-100 pb-6">

            <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-indigo-100 text-xl font-bold text-indigo-700">
              {user?.full_name
                ?.split(" ")
                .map((part) => part[0])
                .slice(0, 2)
                .join("")
                .toUpperCase() || "U"}
            </div>

            <div>
              <h3 className="text-lg font-bold text-slate-900">
                {user?.full_name || "User"}
              </h3>

              <p className="mt-1 text-sm text-slate-500">
                {user?.email || "Email unavailable"}
              </p>

              <div className="mt-2 inline-flex items-center gap-1.5 rounded-full bg-emerald-50 px-2.5 py-1 text-xs font-semibold text-emerald-700">
                <ShieldCheck className="h-3.5 w-3.5" />
                Active Account
              </div>
            </div>
          </div>

          <div className="pt-6">
            <h3 className="font-semibold text-slate-900">
              Profile Information
            </h3>

            <p className="mt-1 text-sm text-slate-500">
              Your registered account details.
            </p>

            <div className="mt-5 grid gap-5 md:grid-cols-2">

              <div className="rounded-2xl border border-slate-200/70 bg-slate-50/80 p-4">
                <div className="flex items-center gap-2 text-sm text-slate-500">
                  <User className="h-4 w-4" />
                  Full Name
                </div>

                <p className="mt-2 font-semibold text-slate-800">
                  {user?.full_name || "Not available"}
                </p>
              </div>

              <div className="rounded-2xl border border-slate-200/70 bg-slate-50/80 p-4">
                <div className="flex items-center gap-2 text-sm text-slate-500">
                  <Mail className="h-4 w-4" />
                  Email Address
                </div>

                <p className="mt-2 break-all font-semibold text-slate-800">
                  {user?.email || "Not available"}
                </p>
              </div>

              <div className="rounded-2xl border border-slate-200/70 bg-slate-50/80 p-4">
                <div className="flex items-center gap-2 text-sm text-slate-500">
                  <CalendarDays className="h-4 w-4" />
                  Account Created
                </div>

                <p className="mt-2 font-semibold text-slate-800">
                  {formattedDate}
                </p>
              </div>

              <div className="rounded-2xl border border-slate-200/70 bg-slate-50/80 p-4">
                <div className="flex items-center gap-2 text-sm text-slate-500">
                  <ShieldCheck className="h-4 w-4" />
                  Account Status
                </div>

                <p className="mt-2 font-semibold text-emerald-700">
                  Authenticated
                </p>
              </div>

            </div>
          </div>
        </section>

        {/* Session management */}
        <section className="premium-panel rounded-2xl border border-slate-200/80 bg-white p-5 shadow-sm transition-shadow duration-300 hover:shadow-md sm:p-6">

          <div className="flex items-start gap-3">
            <div className="rounded-lg bg-red-50 p-2">
              <LogOut className="h-5 w-5 text-red-600" />
            </div>

            <div className="flex-1">
              <h3 className="font-semibold text-slate-900">
                Session Management
              </h3>

              <p className="mt-1 text-sm text-slate-500">
                Securely sign out of your DocuMind AI account.
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={handleLogout}
            className="mt-5 flex items-center gap-2 rounded-lg border border-red-200 px-4 py-2.5 text-sm font-semibold text-red-600 transition hover:bg-red-50"
          >
            <LogOut className="h-4 w-4" />
            Log Out
          </button>

        </section>

      </div>
    </AppLayout>
  );
}

export default SettingsPage;
