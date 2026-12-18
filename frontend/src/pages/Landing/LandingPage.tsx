
import {
  BrainCircuit,
  FileText,
  MessageSquare,
  Search,
  Sparkles,
  BookOpen,
  ArrowRight,
  UploadCloud,
  ShieldCheck,
  Zap,
  Layers3,
} from "lucide-react";

const features = [
  {
    icon: MessageSquare,
    title: "AI Document Chat",
    description:
      "Ask questions about your documents and receive context-aware answers with source references.",
  },
  {
    icon: Search,
    title: "Semantic Search",
    description:
      "Find meaningful information across multiple documents using AI-powered semantic search.",
  },
  {
    icon: FileText,
    title: "Smart Document Analysis",
    description:
      "Extract important insights, summarize lengthy documents, and understand complex information.",
  },
  {
    icon: BookOpen,
    title: "AI Study Assistant",
    description:
      "Generate summaries, practice questions, and flashcards to make learning more effective.",
  },
  {
    icon: Layers3,
    title: "Multi-Document Intelligence",
    description:
      "Explore and compare information from multiple uploaded documents in one workspace.",
  },
  {
    icon: ShieldCheck,
    title: "Source-Based Answers",
    description:
      "Trace AI responses back to relevant document passages to make research easier to verify.",
  },
];

const steps = [
  {
    number: "01",
    title: "Upload your documents",
    description:
      "Add PDF, DOCX, and TXT files to your personal document workspace.",
    icon: UploadCloud,
  },
  {
    number: "02",
    title: "Let AI understand them",
    description:
      "DocuMind processes your documents and makes their content searchable.",
    icon: BrainCircuit,
  },
  {
    number: "03",
    title: "Ask, search and discover",
    description:
      "Chat with documents, find information, and generate useful insights.",
    icon: Sparkles,
  },
];

function LandingPage() {
  return (
    <div className="landing-page min-h-screen bg-white text-slate-900">

      {/* Navigation */}
      <header className="landing-nav sticky top-0 z-50 border-b border-white/70 bg-white/85 backdrop-blur-xl">
        <nav className="mx-auto flex h-20 max-w-7xl items-center justify-between px-6 lg:px-8">

          <a href="/" className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-600 text-white">
              <BrainCircuit size={24} />
            </div>
            <div>
              <h1 className="text-lg font-bold tracking-tight">
                DocuMind AI
              </h1>
              <p className="text-[11px] text-slate-500">
                Document Intelligence
              </p>
            </div>
          </a>

          <div className="hidden items-center gap-8 md:flex">
            <a href="#features" className="text-sm font-medium text-slate-600 hover:text-blue-600">
              Features
            </a>
            <a href="#how-it-works" className="text-sm font-medium text-slate-600 hover:text-blue-600">
              How It Works
            </a>
          </div>

          <div className="flex items-center gap-3">
            <a
              href="/login"
              className="hidden rounded-lg px-4 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-100 sm:inline-flex"
            >
              Log in
            </a>
            <a
              href="/signup"
              className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-5 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-blue-700"
            >
              Get Started
              <ArrowRight size={16} />
            </a>
          </div>

        </nav>
      </header>

      {/* Hero Section */}
      <main>
        <section className="landing-hero relative overflow-hidden bg-gradient-to-br from-slate-50 via-blue-50 to-indigo-50">
          <div className="absolute -right-32 -top-32 h-96 w-96 rounded-full bg-blue-100/50 blur-3xl" />

          <div className="relative mx-auto grid max-w-7xl items-center gap-16 px-6 py-24 lg:grid-cols-2 lg:px-8 lg:py-32">

            <div>
              <div className="mb-7 inline-flex items-center gap-2 rounded-full border border-blue-100 bg-white px-4 py-2 text-xs font-semibold text-blue-700 shadow-sm">
                <Sparkles size={15} />
                Intelligent Document Analysis
              </div>

              <h2 className="max-w-2xl text-4xl font-extrabold leading-tight tracking-tight text-slate-950 sm:text-5xl lg:text-6xl">
                Turn your documents into
                <span className="text-blue-600"> knowledge.</span>
              </h2>

              <p className="mt-7 max-w-xl text-base leading-8 text-slate-600 sm:text-lg">
                Upload documents, ask questions, discover insights, and
                explore information with an intelligent AI-powered
                document assistant.
              </p>

              <div className="mt-9 flex flex-wrap items-center gap-4">
                <a
                  href="/signup"
                  className="inline-flex items-center gap-3 rounded-xl bg-blue-600 px-7 py-4 text-sm font-semibold text-white shadow-lg shadow-blue-600/20 transition hover:-translate-y-0.5 hover:bg-blue-700"
                >
                  Start Exploring
                  <ArrowRight size={18} />
                </a>

                <a
                  href="#features"
                  className="rounded-xl border border-slate-200 bg-white px-7 py-4 text-sm font-semibold text-slate-700 transition hover:bg-slate-50"
                >
                  Explore Features
                </a>
              </div>

              <div className="mt-10 flex flex-wrap gap-6 text-xs font-medium text-slate-500">
                <span className="flex items-center gap-2">
                  <ShieldCheck size={16} className="text-green-600" />
                  Source-based answers
                </span>
                <span className="flex items-center gap-2">
                  <Zap size={16} className="text-blue-600" />
                  AI-powered search
                </span>
              </div>
            </div>

            {/* Product Preview */}
            <div className="relative mx-auto w-full max-w-xl">
              <div className="landing-preview rounded-3xl border border-white/80 bg-white/90 p-5 shadow-2xl shadow-blue-950/10 backdrop-blur-xl sm:p-7">

                <div className="flex items-center justify-between border-b border-slate-100 pb-5">
                  <div className="flex items-center gap-3">
                    <div className="rounded-lg bg-blue-100 p-2.5 text-blue-600">
                      <BrainCircuit size={22} />
                    </div>
                    <div>
                      <p className="text-sm font-bold">DocuMind Assistant</p>
                      <p className="text-xs text-slate-500">Your AI workspace</p>
                    </div>
                  </div>
                  <span className="rounded-full bg-green-50 px-3 py-1 text-xs font-medium text-green-700">
                    Ready
                  </span>
                </div>

                <div className="mt-6 space-y-5">
                  <div className="flex items-center gap-3 rounded-xl bg-slate-50 p-4">
                    <FileText className="shrink-0 text-blue-600" size={22} />
                    <div className="min-w-0 flex-1">
                      <p className="truncate text-sm font-semibold">
                        Research_Paper.pdf
                      </p>
                      <p className="text-xs text-slate-500">
                        Document processed
                      </p>
                    </div>
                    <span className="text-xs font-medium text-green-600">
                      Ready
                    </span>
                  </div>

                  <div className="ml-auto max-w-[85%] rounded-2xl rounded-br-sm bg-blue-600 p-4 text-sm leading-6 text-white">
                    Summarize the key findings of this document.
                  </div>

                  <div className="max-w-[95%] rounded-2xl rounded-bl-sm border border-slate-200 bg-white p-4">
                    <div className="mb-3 flex items-center gap-2 text-xs font-bold text-blue-600">
                      <Sparkles size={15} />
                      AI Response
                    </div>
                    <p className="text-sm leading-6 text-slate-600">
                      The document discusses its main research objectives,
                      methodology, and findings. Relevant passages can be
                      used to support the summary.
                    </p>
                    <div className="mt-4 rounded-lg bg-blue-50 p-3">
                      <p className="text-xs font-semibold text-blue-700">
                        Source: Research_Paper.pdf
                      </p>
                      <p className="mt-1 text-xs text-blue-600">
                        Reference: Document passage
                      </p>
                    </div>
                  </div>

                  <div className="flex items-center gap-2 rounded-xl border border-slate-200 px-4 py-3">
                    <Search size={17} className="text-slate-400" />
                    <span className="text-sm text-slate-400">
                      Ask anything about your documents...
                    </span>
                  </div>
                </div>
              </div>

              <div className="absolute -bottom-6 -left-5 hidden items-center gap-3 rounded-xl border border-slate-100 bg-white p-4 shadow-xl sm:flex">
                <div className="rounded-lg bg-green-50 p-2 text-green-600">
                  <ShieldCheck size={21} />
                </div>
                <div>
                  <p className="text-xs font-bold text-slate-800">
                    Context-aware AI
                  </p>
                  <p className="text-[11px] text-slate-500">
                    Document-grounded responses
                  </p>
                </div>
              </div>
            </div>

          </div>
        </section>

        {/* Features */}
        <section id="features" className="mx-auto max-w-7xl px-6 py-24 lg:px-8">
          <div className="mx-auto max-w-2xl text-center">
            <p className="text-sm font-bold uppercase tracking-widest text-blue-600">
              Powerful capabilities
            </p>
            <h2 className="mt-4 text-3xl font-bold tracking-tight text-slate-900 sm:text-4xl">
              Everything you need to understand your documents
            </h2>
            <p className="mt-5 leading-7 text-slate-500">
              Bring document management, AI-powered research, and learning
              tools together in one intelligent workspace.
            </p>
          </div>

          <div className="mt-16 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {features.map((feature) => {
              const Icon = feature.icon;

              return (
                <div
                  key={feature.title}
                  className="landing-feature-card rounded-2xl border border-slate-200/80 bg-white p-7 transition duration-300 hover:-translate-y-1 hover:border-blue-200 hover:shadow-xl hover:shadow-blue-900/10"
                >
                  <div className="inline-flex rounded-xl bg-blue-50 p-3 text-blue-600">
                    <Icon size={23} />
                  </div>

                  <h3 className="mt-6 text-lg font-bold text-slate-900">
                    {feature.title}
                  </h3>

                  <p className="mt-3 text-sm leading-7 text-slate-500">
                    {feature.description}
                  </p>
                </div>
              );
            })}
          </div>
        </section>

        {/* How It Works */}
        <section id="how-it-works" className="bg-slate-50 py-24">
          <div className="mx-auto max-w-7xl px-6 lg:px-8">
            <div className="mx-auto max-w-2xl text-center">
              <p className="text-sm font-bold uppercase tracking-widest text-blue-600">
                Simple workflow
              </p>
              <h2 className="mt-4 text-3xl font-bold tracking-tight sm:text-4xl">
                From documents to insights in three steps
              </h2>
            </div>

            <div className="mt-16 grid gap-8 md:grid-cols-3">
              {steps.map((step) => {
                const Icon = step.icon;

                return (
                  <div key={step.number} className="landing-step-card relative rounded-2xl border border-slate-200/80 bg-white p-8 shadow-sm transition duration-300 hover:-translate-y-1 hover:shadow-xl">
                    <div className="flex items-center justify-between">
                      <span className="text-4xl font-extrabold text-blue-100">
                        {step.number}
                      </span>
                      <div className="rounded-xl bg-blue-50 p-3 text-blue-600">
                        <Icon size={24} />
                      </div>
                    </div>

                    <h3 className="mt-7 text-lg font-bold">
                      {step.title}
                    </h3>

                    <p className="mt-3 text-sm leading-7 text-slate-500">
                      {step.description}
                    </p>
                  </div>
                );
              })}
            </div>
          </div>
        </section>

        {/* Call to Action */}
        <section className="px-6 py-24">
          <div className="landing-cta mx-auto max-w-5xl rounded-3xl bg-gradient-to-br from-blue-700 via-blue-600 to-indigo-700 px-8 py-16 text-center text-white shadow-2xl shadow-blue-900/20 sm:px-16">
            <Sparkles className="mx-auto" size={30} />
            <h2 className="mt-6 text-3xl font-bold sm:text-4xl">
              Ready to work smarter with your documents?
            </h2>
            <p className="mx-auto mt-5 max-w-2xl leading-7 text-blue-100">
              Start exploring a smarter way to organize, understand,
              and interact with your documents.
            </p>
            <a
              href="/signup"
              className="mt-9 inline-flex items-center gap-2 rounded-xl bg-white px-7 py-4 text-sm font-bold text-blue-700 transition hover:bg-blue-50"
            >
              Create Your Free Account
              <ArrowRight size={18} />
            </a>
          </div>
        </section>
      </main>

      {/* Footer */}
      <footer className="border-t border-slate-200 bg-white">
        <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-5 px-6 py-8 sm:flex-row lg:px-8">
          <div className="flex items-center gap-3">
            <div className="rounded-lg bg-blue-600 p-2 text-white">
              <BrainCircuit size={19} />
            </div>
            <span className="font-bold text-slate-800">
              DocuMind AI
            </span>
          </div>

          <p className="text-center text-xs text-slate-500">
            Intelligent Document Analysis & Research Assistant.
          </p>

          <p className="text-xs text-slate-400">
            Â© {new Date().getFullYear()} DocuMind AI
          </p>
        </div>
      </footer>

    </div>
  );
}

export default LandingPage;
