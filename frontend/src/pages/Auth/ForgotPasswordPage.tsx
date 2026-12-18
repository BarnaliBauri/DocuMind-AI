
import { useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import {
  BrainCircuit,
  Mail,
  ArrowRight,
  ArrowLeft,
  KeyRound,
  ShieldCheck,
} from "lucide-react";

function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [error, setError] = useState("");
  const [successMessage, setSuccessMessage] = useState("");

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    setError("");
    setSuccessMessage("");

    if (!email.trim()) {
      setError("Please enter your email address.");
      return;
    }

    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
      setError("Please enter a valid email address.");
      return;
    }

    setSuccessMessage(
      "Your email has been validated. Password reset functionality will be connected to the backend next."
    );
  }

  return (
    <div className="auth-page flex min-h-screen">

      {/* Left information section */}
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
            <ShieldCheck size={15} />
            Account security
          </div>

          <h2 className="text-4xl font-bold leading-tight xl:text-5xl">
            Let's get you back to your workspace.
          </h2>

          <p className="mt-6 max-w-lg text-base leading-8 text-blue-100">
            A secure account recovery process helps you regain
            access to your documents and AI research workspace.
          </p>

          <div className="mt-12 flex items-start gap-4">
            <div className="rounded-lg bg-white/15 p-3">
              <KeyRound size={22} />
            </div>

            <div>
              <p className="font-semibold">Secure account recovery</p>
              <p className="mt-1 text-sm leading-6 text-blue-100">
                We'll use your registered email address for password recovery.
              </p>
            </div>
          </div>
        </div>

        <p className="relative text-xs text-blue-100">
          Intelligent Document Analysis & Research Assistant
        </p>
      </section>

      {/* Recovery form section */}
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

          {/* Icon */}
          <div className="mb-7 flex h-14 w-14 items-center justify-center rounded-2xl bg-blue-50 text-blue-600">
            <KeyRound size={27} />
          </div>

          {/* Heading */}
          <div className="mb-8">
            <p className="text-sm font-semibold text-blue-600">
              ACCOUNT RECOVERY
            </p>

            <h2 className="mt-3 text-3xl font-bold tracking-tight text-slate-900">
              Forgot your password?
            </h2>

            <p className="mt-3 text-sm leading-6 text-slate-500">
              No worries. Enter the email address associated with
              your account and we'll help you reset your password.
            </p>
          </div>

          {/* Form */}
          <form onSubmit={handleSubmit} noValidate className="space-y-6">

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

              {error && (
                <p className="mt-2 text-xs text-red-600">
                  {error}
                </p>
              )}
            </div>

            {/* Success message */}
            {successMessage && (
              <div
                role="status"
                className="rounded-xl border border-green-200 bg-green-50 p-4 text-sm leading-6 text-green-700"
              >
                {successMessage}
              </div>
            )}

            <button
              type="submit"
              className="auth-submit flex w-full items-center justify-center gap-2 rounded-xl bg-blue-600 py-3.5 text-sm font-semibold text-white shadow-lg shadow-blue-600/25 transition hover:-translate-y-0.5 hover:bg-blue-700"
            >
              Send Reset Instructions
              <ArrowRight size={18} />
            </button>

          </form>

          {/* Back to login */}
          <div className="mt-8">
            <Link
              to="/login"
              className="flex items-center justify-center gap-2 text-sm font-semibold text-slate-600 transition hover:text-blue-600"
            >
              <ArrowLeft size={17} />
              Back to Login
            </Link>
          </div>

          {/* Homepage */}
          <div className="mt-8 flex items-center justify-center">
            <Link
              to="/"
              className="text-xs font-medium text-slate-400 transition hover:text-blue-600"
            >
              Back to homepage
            </Link>
          </div>

        </div>
      </section>
    </div>
  );
}

export default ForgotPasswordPage;
