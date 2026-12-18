
import { useState, type FormEvent } from "react";
import { Link, useNavigate, useLocation } from "react-router-dom";
import { isAxiosError } from "axios";

import {
  BrainCircuit,
  Eye,
  EyeOff,
  Mail,
  LockKeyhole,
  ArrowRight,
  FileText,
  Sparkles,
  ShieldCheck,
} from "lucide-react";

import { useAuth } from "../../context/AuthContext";

interface FormErrors {
  email?: string;
  password?: string;
}

function LoginPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const { login } = useAuth();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [rememberMe, setRememberMe] = useState(false);
  const [showPassword, setShowPassword] = useState(false);

  const [errors, setErrors] = useState<FormErrors>({});
  const [apiError, setApiError] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  const registrationMessage = (
    location.state as { message?: string } | null
  )?.message;

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    const newErrors: FormErrors = {};

    if (!email.trim()) {
      newErrors.email = "Please enter your email address.";
    } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
      newErrors.email = "Please enter a valid email address.";
    }

    if (!password) {
      newErrors.password = "Please enter your password.";
    }

    setErrors(newErrors);
    setApiError("");

    if (Object.keys(newErrors).length > 0) {
      return;
    }

    setIsSubmitting(true);

    try {
      await login(
  {
    email: email.trim(),
    password,
  },
  rememberMe
);

      navigate("/dashboard", { replace: true });
    } catch (error: unknown) {
      if (isAxiosError(error)) {
        const detail = error.response?.data?.detail;

        if (typeof detail === "string") {
          setApiError(detail);
        } else if (error.response?.status === 401) {
          setApiError("Invalid email or password.");
        } else {
          setApiError(
            "Login failed. Please check your credentials and try again."
          );
        }
      } else {
        setApiError(
          "Unable to connect to the server. Please try again."
        );
      }
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <div className="auth-page flex min-h-screen">

      {/* Left promotional section */}
      <section className="auth-brand-panel relative hidden flex-col justify-between overflow-hidden p-12 text-white lg:flex lg:w-1/2 xl:p-16">

        <div className="absolute -right-32 top-20 h-96 w-96 rounded-full bg-white/10 blur-3xl" />
        <div className="absolute -bottom-40 -left-20 h-96 w-96 rounded-full bg-indigo-300/20 blur-3xl" />

        <Link to="/" className="relative flex items-center gap-3">
          <div className="rounded-xl bg-white/15 p-3">
            <BrainCircuit size={27} />
          </div>

          <div>
            <h1 className="text-xl font-bold">DocuMind AI</h1>
            <p className="text-xs text-blue-100">
              Document Intelligence
            </p>
          </div>
        </Link>

        <div className="relative max-w-xl">

          <div className="mb-6 inline-flex items-center gap-2 rounded-full border border-white/20 bg-white/10 px-4 py-2 text-xs font-medium">
            <Sparkles size={15} />
            Your intelligent research workspace
          </div>

          <h2 className="text-4xl font-bold leading-tight xl:text-5xl">
            Welcome back to smarter research.
          </h2>

          <p className="mt-6 max-w-lg text-base leading-8 text-blue-100">
            Continue exploring your documents, asking questions,
            and discovering valuable insights with AI.
          </p>

          <div className="mt-12 space-y-5">

            <div className="flex items-center gap-4">
              <div className="rounded-lg bg-white/15 p-3">
                <FileText size={21} />
              </div>
              <div>
                <p className="font-semibold">
                  Your documents, organized
                </p>
                <p className="mt-1 text-sm text-blue-100">
                  Access your research in one workspace.
                </p>
              </div>
            </div>

            <div className="flex items-center gap-4">
              <div className="rounded-lg bg-white/15 p-3">
                <Sparkles size={21} />
              </div>
              <div>
                <p className="font-semibold">
                  AI-powered conversations
                </p>
                <p className="mt-1 text-sm text-blue-100">
                  Get answers grounded in your documents.
                </p>
              </div>
            </div>

            <div className="flex items-center gap-4">
              <div className="rounded-lg bg-white/15 p-3">
                <ShieldCheck size={21} />
              </div>
              <div>
                <p className="font-semibold">
                  Research with confidence
                </p>
                <p className="mt-1 text-sm text-blue-100">
                  Explore answers with supporting sources.
                </p>
              </div>
            </div>

          </div>
        </div>

        <p className="relative text-xs text-blue-100">
          Intelligent Document Analysis & Research Assistant
        </p>
      </section>

      {/* Login form section */}
      <section className="auth-form-panel flex w-full items-center justify-center px-6 py-12 lg:w-1/2">

        <div className="auth-form-card w-full max-w-md">

          {/* Mobile logo */}
          <div className="mb-10 flex items-center gap-3 lg:hidden">
            <div className="rounded-xl bg-blue-600 p-3 text-white">
              <BrainCircuit size={25} />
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

          {/* Heading */}
          <div className="mb-8">
            <p className="text-sm font-semibold text-blue-600">
              WELCOME BACK
            </p>

            <h2 className="mt-3 text-3xl font-bold tracking-tight text-slate-900">
              Sign in to your account
            </h2>

            <p className="mt-3 text-sm leading-6 text-slate-500">
              Enter your credentials to access your DocuMind AI workspace.
            </p>
          </div>

          <form onSubmit={handleSubmit} noValidate className="space-y-6">

            {/* Email */}
            <div>
              <label
                htmlFor="email"
                className="mb-2 block text-sm font-semibold text-slate-700"
              >
                Email Address
              </label>

              <div className="relative">
                <Mail
                  size={18}
                  className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400"
                />

                <input
                  id="email"
                  type="email"
                  autoComplete="email"
                  placeholder="you@example.com"
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  className="w-full auth-input w-full rounded-xl border border-slate-200 bg-slate-50 py-3.5 pl-11 pr-4 text-sm outline-none transition placeholder:text-slate-400 focus:border-blue-500 focus:bg-white focus:ring-4 focus:ring-blue-500/10"
                />
              </div>

              {errors.email && (
                <p className="mt-2 text-xs text-red-600">
                  {errors.email}
                </p>
              )}
            </div>

            {/* Password */}
            <div>
              <div className="mb-2 flex items-center justify-between">
                <label
                  htmlFor="password"
                  className="block text-sm font-semibold text-slate-700"
                >
                  Password
                </label>

                <Link
                  to="/forgot-password"
                  className="text-xs font-semibold text-blue-600 hover:text-blue-700"
                >
                  Forgot password?
                </Link>
              </div>

              <div className="relative">
                <LockKeyhole
                  size={18}
                  className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400"
                />

                <input
                  id="password"
                  type={showPassword ? "text" : "password"}
                  autoComplete="current-password"
                  placeholder="Enter your password"
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  className="w-full auth-input w-full rounded-xl border border-slate-200 bg-slate-50 py-3.5 pl-11 pr-12 text-sm outline-none transition placeholder:text-slate-400 focus:border-blue-500 focus:bg-white focus:ring-4 focus:ring-blue-500/10"
                />

                <button
                  type="button"
                  aria-label={showPassword ? "Hide password" : "Show password"}
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute right-4 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-700"
                >
                  {showPassword ? (
                    <EyeOff size={18} />
                  ) : (
                    <Eye size={18} />
                  )}
                </button>
              </div>

              {errors.password && (
                <p className="mt-2 text-xs text-red-600">
                  {errors.password}
                </p>
              )}
            </div>

            {/* Remember me */}
            <div className="flex items-center">
              <label className="flex cursor-pointer items-center gap-3">
                <input
                  type="checkbox"
                  checked={rememberMe}
                  onChange={(event) => setRememberMe(event.target.checked)}
                  className="h-4 w-4 accent-blue-600"
                />

                <span className="text-sm text-slate-600">
                  Remember me
                </span>
              </label>
            </div>

            {/* Registration success message */}
            {registrationMessage && (
              <div
                role="status"
                className="rounded-xl border border-green-200 bg-green-50 p-3 text-sm leading-6 text-green-700"
              >
                {registrationMessage}
              </div>
            )}

            {/* Backend error */}
            {apiError && (
              <div
                role="alert"
                className="rounded-xl border border-red-200 bg-red-50 p-3 text-sm leading-6 text-red-700"
              >
                {apiError}
              </div>
            )}

            {/* Submit button */}
            <button
              type="submit"
              disabled={isSubmitting}
              className="auth-submit flex w-full items-center justify-center gap-2 rounded-xl bg-blue-600 py-3.5 text-sm font-semibold text-white shadow-lg shadow-blue-600/25 transition hover:-translate-y-0.5 hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {isSubmitting ? "Signing in..." : "Sign In"}
              {!isSubmitting && <ArrowRight size={18} />}
            </button>

          </form>

          {/* Sign up link */}
          <div className="mt-8 text-center">
            <p className="text-sm text-slate-500">
              Don't have an account?{" "}
              <Link
                to="/signup"
                className="font-semibold text-blue-600 hover:text-blue-700"
              >
                Create an account
              </Link>
            </p>
          </div>

          {/* Back to homepage */}
          <div className="mt-8 flex items-center justify-center">
            <Link
              to="/"
              className="text-xs font-medium text-slate-400 transition hover:text-blue-600"
            >
              â† Back to homepage
            </Link>
          </div>

        </div>
      </section>
    </div>
  );
}

export default LoginPage;
