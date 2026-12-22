
import { useEffect, useState } from "react";
import ReactMarkdown from "react-markdown";
import {
  Sparkles,
  FileText,
  BrainCircuit,
  Copy,
  Check,
  RefreshCw,
  AlertCircle,
  Clock,
  WandSparkles,
  Zap,
} from "lucide-react";

import AppLayout from "../../components/layout/AppLayout";
import DocumentFileIcon from "../../components/documents/DocumentFileIcon";
import {
  getAllDocuments,
  type DocumentItem,
} from "../../services/api/documentService";
import {
  startDocumentSummary,
  getSummaryJob,
} from "../../services/api/summarizationService";
import {
  generateInstantSummary,
} from "../../services/api/instantSummarizationService";

interface SummaryResult {
  document_name: string;
  total_chunks: number;
  summary: string;
  summary_type: "instant" | "detailed";
}

function SummarizationPage() {
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [selectedDocument, setSelectedDocument] = useState("");

  const [summaryResult, setSummaryResult] =
    useState<SummaryResult | null>(null);

  const [loadingDocuments, setLoadingDocuments] = useState(true);
  const [instantGenerating, setInstantGenerating] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [progress, setProgress] = useState(0);

  const [error, setError] = useState("");
  const [copied, setCopied] = useState(false);

  const busy = instantGenerating || generating;

  useEffect(() => {
    async function loadDocuments() {
      try {
        setLoadingDocuments(true);

        const result = await getAllDocuments();

        const completedDocuments = result.filter(
          (document) => document.processing_status === "completed"
        );

        setDocuments(completedDocuments);
      } catch {
        setError("Unable to load your documents. Please try again.");
      } finally {
        setLoadingDocuments(false);
      }
    }

    loadDocuments();
  }, []);

  function getSelectedDocumentInfo() {
    return documents.find(
      (document) => document.id === selectedDocument
    );
  }

  async function handleInstantSummary() {
    if (!selectedDocument) {
      setError("Please select a document first.");
      return;
    }

    try {
      setInstantGenerating(true);
      setError("");
      setSummaryResult(null);
      setCopied(false);
      setProgress(0);

      const result = await generateInstantSummary(selectedDocument, 8);
      const selectedDoc = getSelectedDocumentInfo();

      setSummaryResult({
        document_name:
          selectedDoc?.original_filename ?? "Document",
        total_chunks: result.total_chunks,
        summary: result.summary,
        summary_type: "instant",
      });
    } catch (err: unknown) {
      const message =
        err instanceof Error
          ? err.message
          : "Unable to generate instant summary.";

      setError(message);
    } finally {
      setInstantGenerating(false);
    }
  }

  async function handleDetailedSummary() {
    if (!selectedDocument) {
      setError("Please select a document first.");
      return;
    }

    try {
      setGenerating(true);
      setProgress(0);
      setError("");
      setSummaryResult(null);
      setCopied(false);

      const startedJob = await startDocumentSummary(selectedDocument);
      const jobId = startedJob.job_id;

      setProgress(startedJob.progress);

      while (true) {
        await new Promise((resolve) =>
          window.setTimeout(resolve, 2500)
        );

        const job = await getSummaryJob(jobId);

        setProgress(job.progress);

        if (job.status === "completed") {
          const selectedDoc = getSelectedDocumentInfo();

          if (!job.summary) {
            throw new Error(
              "The AI completed the job without returning a summary."
            );
          }

          setSummaryResult({
            document_name:
              selectedDoc?.original_filename ?? "Document",
            total_chunks: selectedDoc?.total_chunks ?? 0,
            summary: job.summary,
            summary_type: "detailed",
          });

          setProgress(100);
          break;
        }

        if (job.status === "failed") {
          throw new Error(
            job.error || "Unable to generate the summary."
          );
        }

        if (
          job.status !== "pending" &&
          job.status !== "processing"
        ) {
          throw new Error("Unexpected summarization job status.");
        }
      }
    } catch (err: unknown) {
      const message =
        err instanceof Error
          ? err.message
          : "Unable to generate summary. Please try again.";

      setError(message);
    } finally {
      setGenerating(false);
    }
  }

  async function handleCopy() {
    if (!summaryResult) return;

    try {
      await navigator.clipboard.writeText(
        summaryResult.summary
      );

      setCopied(true);
      window.setTimeout(() => setCopied(false), 2000);
    } catch {
      setError("Unable to copy the summary.");
    }
  }

  return (
    <AppLayout
      title="AI Summarization"
      description="Turn your documents into clear, structured insights."
    >
      <div className="premium-workspace mx-auto max-w-6xl space-y-8 pb-10">

        {/* Premium hero section */}
        <section className="relative overflow-hidden rounded-3xl bg-gradient-to-br from-indigo-700 via-violet-700 to-purple-800 p-8 text-white shadow-xl shadow-indigo-200/40 md:p-10">
          <div className="pointer-events-none absolute -right-20 -top-24 h-72 w-72 rounded-full bg-white/10 blur-3xl" />

          <div className="pointer-events-none absolute -bottom-28 left-1/3 h-64 w-64 rounded-full bg-fuchsia-400/20 blur-3xl" />

          <div className="relative z-10 flex flex-col justify-between gap-8 md:flex-row md:items-center">
            <div className="max-w-2xl">
              <div className="mb-5 inline-flex items-center gap-2 rounded-full border border-white/20 bg-white/10 px-4 py-2 text-sm font-medium backdrop-blur-md">
                <Sparkles size={16} />
                Intelligent Document Analysis
              </div>

              <h2 className="text-3xl font-bold tracking-tight md:text-4xl">
                Understand more.
                <br />
                Read less.
              </h2>

              <p className="mt-4 max-w-xl text-sm leading-7 text-indigo-100 md:text-base">
                Transform lengthy documents into structured summaries,
                important concepts and meaningful insights using your
                local AI model.
              </p>
            </div>

            <div className="hidden h-40 w-40 shrink-0 items-center justify-center rounded-3xl border border-white/20 bg-white/10 shadow-inner backdrop-blur-xl md:flex">
              <BrainCircuit
                size={82}
                strokeWidth={1.2}
                className="animate-pulse"
              />
            </div>
          </div>
        </section>

        {/* Document selection */}
        <section className="premium-panel rounded-2xl p-6 md:p-8">
          <div className="mb-6 flex items-center gap-3">
            <div className="rounded-xl bg-indigo-50 p-3 text-indigo-600">
              <FileText size={22} />
            </div>

            <div>
              <h3 className="text-lg font-bold text-slate-900">
                Choose your document
              </h3>

              <p className="text-sm text-slate-500">
                Select a processed document to generate its summary.
              </p>
            </div>
          </div>

          {loadingDocuments ? (
            <div className="flex items-center gap-3 rounded-xl bg-slate-50 p-5 text-sm text-slate-500">
              <RefreshCw size={18} className="animate-spin" />
              Loading your documents...
            </div>
          ) : documents.length === 0 ? (
            <div className="rounded-xl border border-dashed border-slate-300 bg-slate-50 p-8 text-center">
              <FileText
                className="mx-auto mb-3 text-slate-400"
                size={32}
              />

              <p className="font-semibold text-slate-700">
                No processed documents found
              </p>

              <p className="mt-1 text-sm text-slate-500">
                Upload and process a document before generating a summary.
              </p>
            </div>
          ) : (
            <div className="space-y-5">
              <select
                value={selectedDocument}
                disabled={busy}
                onChange={(event) => {
                  setSelectedDocument(event.target.value);
                  setSummaryResult(null);
                  setError("");
                  setProgress(0);
                }}
                className="w-full rounded-xl border border-slate-200 bg-slate-50 px-4 py-3 text-sm text-slate-800 outline-none transition focus:border-indigo-500 focus:ring-4 focus:ring-indigo-100 disabled:opacity-60"
              >
                <option value="">Select a document</option>

                {documents.map((document) => (
                  <option key={document.id} value={document.id}>
                    {document.original_filename}
                  </option>
                ))}
              </select>
              {getSelectedDocumentInfo() && (
                <div className="flex items-center gap-3 rounded-xl border border-slate-200 bg-white p-3">
                  <DocumentFileIcon
                    fileName={getSelectedDocumentInfo()?.original_filename}
                    size="sm"
                  />
                  <span className="min-w-0 truncate text-sm font-medium text-slate-700">
                    {getSelectedDocumentInfo()?.original_filename}
                  </span>
                </div>
              )}

              {/* Two summarization options */}
              <div className="grid gap-4 md:grid-cols-2">

                <div className="rounded-2xl border border-emerald-100 bg-emerald-50/50 p-5 transition duration-300 hover:-translate-y-1 hover:shadow-lg hover:shadow-emerald-100/60">
                  <div className="mb-3 flex items-center gap-2 text-emerald-700">
                    <Zap size={20} />
                    <h4 className="font-bold">Instant Summary</h4>
                  </div>

                  <p className="mb-5 min-h-12 text-sm leading-6 text-slate-600">
                    Extract important sentences directly from your document
                    without waiting for AI generation.
                  </p>

                  <button
                    onClick={handleInstantSummary}
                    disabled={!selectedDocument || busy}
                    className="flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-emerald-600 to-teal-600 px-5 py-3 font-semibold text-white shadow-md transition duration-300 hover:shadow-lg disabled:cursor-not-allowed disabled:opacity-50"
                  >
                    {instantGenerating ? (
                      <>
                        <RefreshCw size={18} className="animate-spin" />
                        Generating instant summary...
                      </>
                    ) : (
                      <>
                        <Zap size={18} />
                        Generate Instant Summary
                      </>
                    )}
                  </button>
                </div>

                <div className="rounded-2xl border border-indigo-100 bg-indigo-50/50 p-5 transition duration-300 hover:-translate-y-1 hover:shadow-lg hover:shadow-indigo-100/60">
                  <div className="mb-3 flex items-center gap-2 text-indigo-700">
                    <BrainCircuit size={20} />
                    <h4 className="font-bold">Detailed AI Summary</h4>
                  </div>

                  <p className="mb-5 min-h-12 text-sm leading-6 text-slate-600">
                    Use your local AI model to generate a more detailed,
                    structured document summary.
                  </p>

                  <button
                    onClick={handleDetailedSummary}
                    disabled={!selectedDocument || busy}
                    className="flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-indigo-600 to-violet-600 px-5 py-3 font-semibold text-white shadow-md transition duration-300 hover:shadow-lg disabled:cursor-not-allowed disabled:opacity-50"
                  >
                    {generating ? (
                      <>
                        <RefreshCw size={18} className="animate-spin" />
                        Generating AI summary...
                      </>
                    ) : (
                      <>
                        <WandSparkles size={18} />
                        Generate Detailed AI Summary
                      </>
                    )}
                  </button>
                </div>

              </div>
            </div>
          )}
        </section>

        {/* Detailed AI progress */}
        {generating && (
          <section className="overflow-hidden rounded-2xl border border-indigo-100 bg-white p-8 shadow-sm">
            <div className="flex flex-col items-center py-8 text-center">
              <div className="relative mb-6 flex h-20 w-20 items-center justify-center rounded-full bg-indigo-50">
                <div className="absolute inset-0 animate-ping rounded-full border border-indigo-300 opacity-40" />

                <BrainCircuit
                  size={38}
                  className="animate-pulse text-indigo-600"
                />
              </div>

              <h3 className="text-xl font-bold text-slate-900">
                Your AI is analyzing the document
              </h3>

              <p className="mt-2 max-w-md text-sm leading-6 text-slate-500">
                Processing document passages and preparing your
                structured summary.
              </p>

              <div className="mt-7 w-full max-w-md">
                <div className="mb-2 flex justify-between text-sm font-semibold">
                  <span className="text-indigo-700">
                    {progress < 10
                      ? "Preparing document..."
                      : "Generating your summary..."}
                  </span>

                  <span className="tabular-nums text-slate-600">
                    {progress}%
                  </span>
                </div>

                <div
                  className="h-3 overflow-hidden rounded-full bg-indigo-100"
                  role="progressbar"
                  aria-valuenow={progress}
                  aria-valuemin={0}
                  aria-valuemax={100}
                  aria-label="Summary generation progress"
                >
                  <div
                    className="h-full rounded-full bg-gradient-to-r from-indigo-600 to-violet-600 transition-all duration-700 ease-out"
                    style={{ width: `${progress}%` }}
                  />
                </div>
              </div>

              <div className="mt-7 flex items-center gap-2 text-xs font-medium text-indigo-600">
                <span className="h-2 w-2 animate-pulse rounded-full bg-indigo-500" />
                Processing with your local AI model
              </div>
            </div>
          </section>
        )}

        {/* Instant summary loading */}
        {instantGenerating && (
          <section className="rounded-2xl border border-emerald-100 bg-white p-8 shadow-sm">
            <div className="flex items-center justify-center gap-3 text-emerald-700">
              <RefreshCw size={20} className="animate-spin" />
              <span className="font-semibold">
                Extracting important sentences...
              </span>
            </div>
          </section>
        )}

        {/* Error state */}
        {error && (
          <div className="flex items-start gap-3 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
            <AlertCircle size={19} className="mt-0.5 shrink-0" />
            {error}
          </div>
        )}

        {/* Summary result */}
        {summaryResult && !busy && (
          <section className="animate-in fade-in slide-in-from-bottom-4 duration-500 premium-panel overflow-hidden rounded-2xl">
            <div className="flex flex-col justify-between gap-4 border-b border-slate-100 bg-gradient-to-r from-slate-50 to-indigo-50/50 p-6 sm:flex-row sm:items-center">
              <div>
                <div className="mb-2 flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-indigo-600">
                  {summaryResult.summary_type === "instant" ? (
                    <>
                      <Zap size={14} />
                      Instant Extractive Summary
                    </>
                  ) : (
                    <>
                      <Sparkles size={14} />
                      Detailed AI Generated Summary
                    </>
                  )}
                </div>

                <h3 className="flex items-center gap-2 text-lg font-bold text-slate-900">
                  <DocumentFileIcon fileName={summaryResult.document_name} size="md" />
                  <span className="min-w-0 truncate">{summaryResult.document_name}</span>
                </h3>

                <div className="mt-2 flex flex-wrap items-center gap-3 text-xs text-slate-500">
                  

                  <span className="flex items-center gap-1">
                    <Clock size={13} />
                    Generated successfully
                  </span>
                </div>
              </div>

              <button
                onClick={handleCopy}
                className="flex items-center justify-center gap-2 rounded-lg border border-slate-200 bg-white px-4 py-2.5 text-sm font-semibold text-slate-700 transition hover:border-indigo-200 hover:bg-indigo-50 hover:text-indigo-700"
              >
                {copied ? <Check size={16} /> : <Copy size={16} />}
                {copied ? "Copied" : "Copy summary"}
              </button>
            </div>

            <div className="p-6 md:p-9">
              <article className="prose prose-slate max-w-none prose-headings:font-bold prose-headings:tracking-tight prose-h1:text-2xl prose-h2:mt-8 prose-h2:text-xl prose-h2:text-indigo-900 prose-h3:text-lg prose-p:leading-7 prose-li:leading-7 prose-strong:text-slate-900">
                <ReactMarkdown>
                  {summaryResult.summary}
                </ReactMarkdown>
              </article>
            </div>
          </section>
        )}

        {/* Information cards */}
        {!summaryResult && !busy && (
          <section className="grid gap-4 md:grid-cols-3">
            {[
              {
                icon: FileText,
                title: "Document Overview",
                description: "Understand the central topic and purpose.",
              },
              {
                icon: BrainCircuit,
                title: "Important Concepts",
                description: "Identify key terms and important ideas.",
              },
              {
                icon: Sparkles,
                title: "Key Insights",
                description: "Discover the main points and conclusions.",
              },
            ].map((item) => {
              const Icon = item.icon;

              return (
                <div
                  key={item.title}
                  className="group premium-panel rounded-2xl p-5 transition duration-300 hover:-translate-y-1 hover:border-indigo-200 hover:shadow-lg hover:shadow-indigo-100/50"
                >
                  <div className="mb-4 inline-flex rounded-xl bg-indigo-50 p-3 text-indigo-600 transition group-hover:bg-indigo-600 group-hover:text-white">
                    <Icon size={21} />
                  </div>

                  <h4 className="font-bold text-slate-900">
                    {item.title}
                  </h4>

                  <p className="mt-2 text-sm leading-6 text-slate-500">
                    {item.description}
                  </p>
                </div>
              );
            })}
          </section>
        )}
      </div>
    </AppLayout>
  );
}

export default SummarizationPage;
