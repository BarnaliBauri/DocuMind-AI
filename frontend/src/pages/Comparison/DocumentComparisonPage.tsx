
import { useEffect, useState } from "react";
import {
  ArrowRight,
  Check,
  Columns2,
  Download,
  FileText,
  LoaderCircle,
  RefreshCw,
  Sparkles,
  WandSparkles,
  AlertCircle,
} from "lucide-react";
import axios from "axios";
import ReactMarkdown from "react-markdown";

import AppLayout from "../../components/layout/AppLayout";
import FileTypeIcon from "../../components/common/FileTypeIcon";

import {
  exportJSON,
  exportMarkdown,
  exportPDF,
} from "../../services/export/exportService";

import {
  getAllDocuments,
  type DocumentItem,
} from "../../services/api/documentService";

import {
  compareDocuments,
  type DocumentComparisonResponse,
} from "../../services/api/documentComparisonService";

function getErrorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const status = error.response?.status;
    const detail = error.response?.data?.detail;

    if (typeof detail === "string") {
      return status
        ? `Comparison failed (${status}): ${detail}`
        : detail;
    }

    if (
      error.code === "ECONNABORTED" ||
      error.code === "ETIMEDOUT"
    ) {
      return "The AI comparison is taking longer than expected. Please try again.";
    }

    if (!error.response) {
      return "Unable to connect to the DocuMind AI backend. Please try again shortly.";
    }

    if (status === 502 || status === 503 || status === 504) {
      return "The AI service is temporarily unavailable. Please try again in a moment.";
    }

    return `Comparison failed (${status ?? "unknown"}): ${error.message}`;
  }

  if (error instanceof Error) {
    return error.message;
  }

  return "An unexpected error occurred during comparison.";
}

function normalizeMarkdown(content: string): string {
  return content
    .replace(/\\([#*_~`>])/g, "$1")
    .replace(/\\-/g, "-")
    .replace(/\r\n/g, "\n")
    .replace(/^[ \t]+(?=#{1,6}\s)/gm, "")
    .trim();
}

function DocumentComparisonPage() {
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [result, setResult] =
    useState<DocumentComparisonResponse | null>(null);

  const [loadingDocuments, setLoadingDocuments] = useState(true);
  const [comparing, setComparing] = useState(false);
  const [error, setError] = useState("");

  const completedDocuments = documents.filter(
    (document) =>
      document.processing_status.toLowerCase() === "completed"
  );

  useEffect(() => {
    let active = true;

    async function loadDocuments() {
      try {
        setLoadingDocuments(true);
        setError("");

        const data = await getAllDocuments();

        if (active) {
          setDocuments(data);
        }
      } catch (err) {
        console.error("Failed to load documents:", err);

        if (active) {
          setError(getErrorMessage(err));
        }
      } finally {
        if (active) {
          setLoadingDocuments(false);
        }
      }
    }

    void loadDocuments();

    return () => {
      active = false;
    };
  }, []);

  const toggleDocument = (id: string) => {
    setError("");
    setResult(null);

    setSelectedIds((previous) => {
      if (previous.includes(id)) {
        return previous.filter((item) => item !== id);
      }

      if (previous.length >= 2) {
        return previous;
      }

      return [...previous, id];
    });
  };

  const handleCompare = async () => {
    if (selectedIds.length !== 2) {
      setError("Please select exactly two documents.");
      return;
    }

    try {
      setComparing(true);
      setError("");
      setResult(null);

      const response = await compareDocuments(selectedIds);

      setResult(response);
    } catch (err) {
      console.error("Document comparison failed:", err);
      setError(getErrorMessage(err));
    } finally {
      setComparing(false);
    }
  };

  const resetComparison = () => {
    setSelectedIds([]);
    setResult(null);
    setError("");
  };

  return (
    <AppLayout
      title="Document Comparison"
      description="Compare two documents and discover meaningful differences."
    >
      <div className="premium-workspace mx-auto max-w-7xl space-y-7">

        {/* Premium Hero */}
        <section className="relative overflow-hidden rounded-3xl bg-gradient-to-br from-slate-950 via-indigo-950 to-blue-900 p-7 text-white shadow-xl sm:p-10">
          <div className="absolute -right-16 -top-20 h-64 w-64 rounded-full bg-blue-400/20 blur-3xl" />
          <div className="absolute -bottom-20 left-1/3 h-52 w-52 rounded-full bg-purple-500/20 blur-3xl" />

          <div className="relative z-10 max-w-2xl animate-[fadeInUp_0.6s_ease-out]">
            <div className="mb-5 inline-flex items-center gap-2 rounded-full border border-white/20 bg-white/10 px-3 py-1.5 text-xs font-medium text-blue-100 backdrop-blur">
              <Sparkles size={14} />
              AI-powered document intelligence
            </div>

            <h2 className="text-3xl font-bold tracking-tight sm:text-4xl">
              Compare documents.
              <span className="block bg-gradient-to-r from-blue-300 to-purple-300 bg-clip-text text-transparent">
                Discover what matters.
              </span>
            </h2>

            <p className="mt-4 max-w-xl text-sm leading-7 text-slate-300 sm:text-base">
              Select two processed documents and let AI identify
              similarities, differences, important findings, and
              meaningful comparative insights.
            </p>

            <div className="mt-7 flex flex-wrap items-center gap-3 text-xs text-slate-300">
              <span className="flex items-center gap-2">
                <Check size={15} className="text-emerald-400" />
                Two-document analysis
              </span>

              <span className="flex items-center gap-2">
                <Check size={15} className="text-emerald-400" />
                AI-powered analysis
              </span>

              <span className="flex items-center gap-2">
                <Check size={15} className="text-emerald-400" />
                Structured insights
              </span>
            </div>
          </div>
        </section>

        {/* Document Selection */}
        <section className="space-y-4">
          <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-end">
            <div>
              <div className="flex items-center gap-2 text-sm font-semibold text-indigo-600">
                <Columns2 size={17} />
                DOCUMENT SELECTION
              </div>

              <h3 className="mt-2 text-xl font-bold text-slate-900">
                Choose your documents
              </h3>

              <p className="mt-1 text-sm text-slate-500">
                Select two completed documents to start the comparison.
              </p>
            </div>

            <div className="inline-flex items-center gap-2 self-start rounded-xl border border-indigo-100 bg-indigo-50 px-4 py-2 text-sm font-semibold text-indigo-700">
              {selectedIds.length} / 2 selected
            </div>
          </div>

          {error && (
            <div
              role="alert"
              className="flex items-start gap-3 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700"
            >
              <AlertCircle size={18} className="mt-0.5 shrink-0" />
              <p className="break-words">{error}</p>
            </div>
          )}

          {loadingDocuments ? (
            <div className="flex flex-col items-center justify-center rounded-2xl border border-slate-200 bg-white py-16">
              <LoaderCircle
                className="animate-spin text-indigo-600"
                size={30}
              />
              <p className="mt-3 text-sm text-slate-500">
                Loading your documents...
              </p>
            </div>
          ) : completedDocuments.length < 2 ? (
            <div className="rounded-2xl border border-dashed border-slate-300 bg-white px-6 py-14 text-center">
              <FileText size={34} className="mx-auto text-slate-400" />

              <h4 className="mt-4 font-semibold text-slate-800">
                Not enough completed documents
              </h4>

              <p className="mx-auto mt-2 max-w-md text-sm leading-6 text-slate-500">
                You need at least two successfully processed documents.
                Upload and process more documents before comparing them.
              </p>
            </div>
          ) : (
            <div className="grid gap-4 md:grid-cols-2">
              {completedDocuments.map((document, index) => {
                const selected = selectedIds.includes(document.id);
                const selectionNumber =
                  selectedIds.indexOf(document.id) + 1;

                return (
                  <button
                    key={document.id}
                    type="button"
                    onClick={() => toggleDocument(document.id)}
                    disabled={comparing}
                    aria-pressed={selected}
                    className={`group relative flex min-h-36 items-start gap-4 overflow-hidden rounded-2xl border p-5 text-left transition-all duration-300 hover:-translate-y-1 hover:shadow-lg disabled:cursor-not-allowed disabled:opacity-60 ${
                      selected
                        ? "border-indigo-500 bg-indigo-50/70 shadow-md shadow-indigo-100"
                        : "border-slate-200 bg-white hover:border-indigo-300"
                    }`}
                    style={{
                      animation: `fadeInUp 0.45s ease-out ${index * 70}ms both`,
                    }}
                  >
                    <div
                      className={`rounded-xl p-3 transition-colors ${
                        selected
                          ? "bg-indigo-100"
                          : "bg-slate-100 group-hover:bg-indigo-50"
                      }`}
                    >
                      <FileTypeIcon
                        fileType=""
                        filename={document.original_filename}
                        size={23}
                      />
                    </div>

                    <div className="min-w-0 flex-1">
                      <p className="break-words pr-5 text-sm font-semibold text-slate-900">
                        {document.original_filename}
                      </p>

                      <p className="mt-2 text-xs text-slate-500">
                        {document.total_pages} pages
                      </p>

                      <span className="mt-3 inline-flex rounded-full bg-emerald-50 px-2.5 py-1 text-xs font-medium text-emerald-700">
                        Completed
                      </span>
                    </div>

                    <div
                      className={`absolute right-4 top-4 flex h-6 w-6 items-center justify-center rounded-full border text-xs font-bold transition-all ${
                        selected
                          ? "border-indigo-600 bg-indigo-600 text-white"
                          : "border-slate-300 bg-white text-transparent"
                      }`}
                    >
                      {selected ? selectionNumber : ""}
                    </div>
                  </button>
                );
              })}
            </div>
          )}

          {selectedIds.length > 0 && (
            <div className="flex flex-wrap items-center gap-2 text-xs text-slate-500">
              <span className="font-semibold text-slate-700">
                Selected:
              </span>

              {selectedIds.map((id) => {
                const document = documents.find(
                  (item) => item.id === id
                );

                return document ? (
                  <span
                    key={id}
                    className="max-w-full truncate rounded-lg bg-slate-100 px-3 py-1.5"
                  >
                    {document.original_filename}
                  </span>
                ) : null;
              })}
            </div>
          )}

          <div className="flex flex-col gap-3 sm:flex-row">
            <button
              type="button"
              onClick={() => void handleCompare()}
              disabled={selectedIds.length !== 2 || comparing}
              className="inline-flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-indigo-600 to-blue-600 px-6 py-3.5 text-sm font-semibold text-white shadow-lg shadow-indigo-200 transition duration-300 hover:-translate-y-0.5 hover:shadow-xl disabled:cursor-not-allowed disabled:opacity-40 disabled:hover:translate-y-0"
            >
              {comparing ? (
                <>
                  <LoaderCircle size={17} className="animate-spin" />
                  Analyzing documents...
                </>
              ) : (
                <>
                  <WandSparkles size={17} />
                  Compare Documents
                  <ArrowRight size={16} />
                </>
              )}
            </button>

            <button
              type="button"
              onClick={resetComparison}
              disabled={comparing}
              className="inline-flex items-center gap-2 premium-secondary-button rounded-xl px-5 py-3.5 text-sm font-medium transition hover:bg-slate-50 disabled:opacity-50"
            >
              <RefreshCw size={16} />
              Reset
            </button>
          </div>
        </section>

        {/* Loading State */}
        {comparing && (
          <section className="overflow-hidden rounded-2xl border border-indigo-100 bg-white p-8 text-center shadow-sm">
            <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-2xl bg-indigo-50">
              <Sparkles
                size={30}
                className="animate-pulse text-indigo-600"
              />
            </div>

            <h3 className="mt-5 text-lg font-bold text-slate-900">
              Your AI is comparing the documents
            </h3>

            <p className="mx-auto mt-2 max-w-md text-sm leading-6 text-slate-500">
              Relevant passages from both documents are being analyzed
              to generate a structured comparison. This may take a
              little while.
            </p>

            <div className="mx-auto mt-6 h-1.5 max-w-sm overflow-hidden rounded-full bg-slate-100">
              <div className="h-full w-1/2 animate-pulse rounded-full bg-gradient-to-r from-indigo-500 to-blue-500" />
            </div>

            <p className="mt-3 text-xs text-slate-400">
              Please keep this page open while the analysis runs.
            </p>
          </section>
        )}

        {/* Comparison Report */}
        {result && !comparing && (
          <section className="animate-[fadeInUp_0.5s_ease-out] space-y-5">
            <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
              <div>
                <div className="flex items-center gap-2 text-sm font-semibold text-emerald-600">
                  <Check size={17} />
                  COMPARISON COMPLETE
                </div>

                <h3 className="mt-2 text-xl font-bold text-slate-900">
                  Your comparison report
                </h3>
              </div>
            </div>

            {/* Compared Documents */}
            <div className="grid gap-4 md:grid-cols-2">
              {result.documents.map((document, index) => (
                <div
                  key={document.document_id}
                  className="group premium-panel rounded-2xl p-5 transition duration-300 hover:-translate-y-1 hover:border-indigo-200 hover:shadow-lg"
                >
                  <div className="flex items-center gap-3">
                    <div className="rounded-xl bg-indigo-50 p-3 transition group-hover:bg-indigo-100">
                      <FileTypeIcon
                        fileType=""
                        filename={document.document_name}
                        size={23}
                      />
                    </div>

                    <div className="min-w-0">
                      <p className="text-xs font-semibold uppercase tracking-wide text-slate-400">
                        Document {index + 1}
                      </p>

                      <p className="mt-1 break-words text-sm font-semibold text-slate-800">
                        {document.document_name}
                      </p>
                    </div>
                  </div>

                  <p className="mt-4 text-xs text-slate-500">
                    {document.pages} pages
                  </p>
                </div>
              ))}
            </div>

            {/* AI Report */}
            <div className="premium-panel overflow-hidden rounded-3xl">
              <div className="relative overflow-hidden border-b border-indigo-100 bg-gradient-to-r from-slate-950 via-indigo-950 to-blue-900 px-6 py-6 text-white sm:px-8">
                <div className="absolute -right-10 -top-16 h-40 w-40 rounded-full bg-blue-400/20 blur-3xl" />

                <div className="relative flex items-center gap-4">
                  <div className="rounded-2xl border border-white/20 bg-white/10 p-3 backdrop-blur">
                    <Sparkles size={24} className="text-blue-200" />
                  </div>

                  <div>
                    <p className="text-xs font-semibold uppercase tracking-[0.18em] text-blue-200">
                      AI Research Intelligence
                    </p>

                    <h4 className="mt-1 text-xl font-bold sm:text-2xl">
                      Comparative Analysis
                    </h4>

                    <p className="mt-1 text-xs text-slate-300">
                      AI-generated document comparison
                    </p>
                  </div>
                </div>
              </div>

              <div className="comparison-report p-6 sm:p-9">
                <ReactMarkdown
                  components={{
                    h1: ({ children }) => (
                      <h1 className="mb-5 mt-8 border-b border-slate-200 pb-3 text-2xl font-bold tracking-tight text-slate-900 first:mt-0">
                        {children}
                      </h1>
                    ),

                    h2: ({ children }) => (
                      <h2 className="mb-4 mt-8 flex items-center gap-3 text-xl font-bold text-indigo-950">
                        <span className="h-6 w-1 shrink-0 rounded-full bg-gradient-to-b from-indigo-500 to-blue-500" />
                        {children}
                      </h2>
                    ),

                    h3: ({ children }) => (
                      <h3 className="mb-3 mt-6 text-lg font-bold text-slate-900">
                        {children}
                      </h3>
                    ),

                    p: ({ children }) => (
                      <p className="mb-5 text-sm leading-8 text-slate-600">
                        {children}
                      </p>
                    ),

                    strong: ({ children }) => (
                      <strong className="font-bold text-indigo-950">
                        {children}
                      </strong>
                    ),

                    ul: ({ children }) => (
                      <ul className="mb-6 ml-5 list-disc space-y-3 text-sm leading-7 text-slate-600 marker:text-indigo-500">
                        {children}
                      </ul>
                    ),

                    ol: ({ children }) => (
                      <ol className="mb-6 ml-5 list-decimal space-y-3 text-sm leading-7 text-slate-600 marker:font-bold marker:text-indigo-600">
                        {children}
                      </ol>
                    ),

                    li: ({ children }) => (
                      <li className="pl-1">{children}</li>
                    ),

                    blockquote: ({ children }) => (
                      <blockquote className="my-6 rounded-r-2xl border-l-4 border-indigo-500 bg-indigo-50/70 px-5 py-4 text-sm leading-7 text-indigo-950">
                        {children}
                      </blockquote>
                    ),

                    code: ({ children }) => (
                      <code className="rounded-lg bg-slate-100 px-2 py-1 font-mono text-xs font-medium text-indigo-700">
                        {children}
                      </code>
                    ),

                    hr: () => (
                      <hr className="my-8 border-slate-200" />
                    ),
                  }}
                >
                  {normalizeMarkdown(result.comparison)}
                </ReactMarkdown>
              </div>
            </div>

            {/* Export Actions */}
            <div className="flex flex-wrap gap-3">
              <button
                type="button"
                onClick={() =>
                  exportMarkdown(
                    normalizeMarkdown(result.comparison),
                    "document_comparison"
                  )
                }
                className="inline-flex items-center gap-2 premium-secondary-button rounded-xl px-4 py-2.5 text-sm font-semibold hover:bg-slate-50"
              >
                <FileText size={17} />
                Export Markdown
              </button>

              <button
                type="button"
                onClick={() =>
                  exportJSON(result, "document_comparison")
                }
                className="inline-flex items-center gap-2 premium-secondary-button rounded-xl px-4 py-2.5 text-sm font-semibold hover:bg-slate-50"
              >
                Export JSON
              </button>

              <button
                type="button"
                onClick={() =>
                  exportPDF(
                    "Document Comparison",
                    normalizeMarkdown(result.comparison)
                  )
                }
                className="inline-flex items-center gap-2 premium-secondary-button rounded-xl px-4 py-2.5 text-sm font-semibold hover:bg-slate-50"
              >
                <Download size={17} />
                Export PDF
              </button>
            </div>

            {/* Disclaimer */}
            <div className="flex items-start gap-3 rounded-2xl border border-amber-100 bg-amber-50/70 p-4">
              <AlertCircle
                size={18}
                className="mt-0.5 shrink-0 text-amber-600"
              />

              <p className="text-xs leading-6 text-amber-900/80">
                AI-generated analysis is based on representative passages
                selected from the two documents. Review the original files
                before relying on important conclusions.
              </p>
            </div>
          </section>
        )}
      </div>

      <style>{`
        @keyframes fadeInUp {
          from {
            opacity: 0;
            transform: translateY(14px);
          }
          to {
            opacity: 1;
            transform: translateY(0);
          }
        }

        .comparison-report h1,
        .comparison-report h2,
        .comparison-report h3 {
          scroll-margin-top: 2rem;
        }

        .comparison-report > :first-child {
          margin-top: 0;
        }

        @media (prefers-reduced-motion: reduce) {
          .comparison-report * {
            scroll-behavior: auto;
          }
        }
      `}</style>
    </AppLayout>
  );
}

export default DocumentComparisonPage;
