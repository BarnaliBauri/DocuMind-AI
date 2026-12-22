import { useEffect, useMemo, useState } from "react";
import {
  AlertCircle,
  CheckCircle2,
  Download,
  FileText,
  FileSpreadsheet,
  Info,
  LoaderCircle,
  RefreshCw,
  Scan,
  Sparkles,
} from "lucide-react";

import AppLayout from "../../components/layout/AppLayout";
import DocumentFileIcon from "../../components/documents/DocumentFileIcon";
import {
  exportCSV,
  exportJSON,
} from "../../services/export/exportService";

import {
  getAllDocuments,
  type DocumentItem,
} from "../../services/api/documentService";

import {
  extractDocumentInformation,
  type ExtractionCategory,
  type ExtractedInformationItem,
  type InformationExtractionResponse,
} from "../../services/api/informationExtractionService";

const extractionCategories: {
  value: ExtractionCategory;
  label: string;
  description: string;
}[] = [
  {
    value: "people",
    label: "People",
    description: "Authors, researchers and other individuals.",
  },
  {
    value: "organizations",
    label: "Organizations",
    description: "Companies, universities and institutions.",
  },
  {
    value: "locations",
    label: "Locations",
    description: "Countries, cities and geographical places.",
  },
  {
    value: "dates_and_events",
    label: "Dates & Events",
    description: "Important dates, milestones and events.",
  },
  {
    value: "technical_concepts",
    label: "Technical Concepts",
    description: "Technologies, methods and technical terminology.",
  },
  {
    value: "key_facts",
    label: "Key Facts",
    description: "Important statements and findings.",
  },
  {
    value: "numerical_values",
    label: "Numerical Values",
    description: "Statistics, measurements and numerical results.",
  },
];

function getErrorMessage(error: unknown): string {
  if (
    typeof error === "object" &&
    error !== null &&
    "response" in error
  ) {
    const response = (
      error as {
        response?: { data?: { detail?: string } };
      }
    ).response;

    if (response?.data?.detail) {
      return response.data.detail;
    }
  }

  if (error instanceof Error) {
    return error.message;
  }

  return "Something went wrong. Please try again.";
}

function InformationExtractionPage() {
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [selectedDocument, setSelectedDocument] = useState("");

  const [selectedCategories, setSelectedCategories] =
    useState<ExtractionCategory[]>(
      extractionCategories.map((category) => category.value)
    );

  const [result, setResult] =
    useState<InformationExtractionResponse | null>(null);

  const [loadingDocuments, setLoadingDocuments] = useState(true);
  const [extracting, setExtracting] = useState(false);

  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const completedDocuments = useMemo(
    () =>
      documents.filter(
        (document) =>
          document.processing_status?.toLowerCase() === "completed"
      ),
    [documents]
  );

  const selectedDocumentName = useMemo(
    () =>
      completedDocuments.find(
        (document) => document.id === selectedDocument
      )?.original_filename ?? "Choose a document",
    [completedDocuments, selectedDocument]
  );

  useEffect(() => {
    let active = true;

    async function loadDocuments() {
      try {
        const response = await getAllDocuments();

        if (!active) return;

        const completed = response.filter(
          (document) =>
            document.processing_status?.toLowerCase() === "completed"
        );

        setDocuments(response);

        if (completed.length > 0) {
          setSelectedDocument(completed[0].id);
        }
      } catch (err) {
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

  function toggleCategory(category: ExtractionCategory) {
    setSelectedCategories((previous) =>
      previous.includes(category)
        ? previous.filter((item) => item !== category)
        : [...previous, category]
    );

    setResult(null);
    setError("");
    setSuccess("");
  }

  function selectAllCategories() {
    setSelectedCategories(
      extractionCategories.map((category) => category.value)
    );

    setResult(null);
    setError("");
  }

  function clearCategories() {
    setSelectedCategories([]);
    setResult(null);
    setError("");
  }

  async function handleExtract() {
    if (!selectedDocument) {
      setError("Please select a processed document.");
      return;
    }

    if (selectedCategories.length === 0) {
      setError("Please select at least one extraction category.");
      return;
    }

    try {
      setError("");
      setSuccess("");
      setResult(null);
      setExtracting(true);

      const response = await extractDocumentInformation(
        selectedDocument,
        selectedCategories
      );

      setResult(response);
      setSuccess("Information extraction completed successfully.");
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setExtracting(false);
    }
  }

  function handleExport() {
    if (!result) return;

    exportJSON(
      result,
      `${result.document_name}_extracted_information`
    );
  }

  function handleExportCSV() {
    if (!result) return;

    const rows = Object.entries(result.extracted_information).flatMap(
      ([category, items]) =>
        (items as ExtractedInformationItem[]).map((item) => [
          category,
          item.value,
          item.description ?? "",
          item.source_page ?? "",
          item.source_chunk ?? "",
          item.confidence,
        ])
    );

    exportCSV(
      [
        "Category",
        "Value",
        "Description",
        "Source Page",
        "Source Chunk",
        "AI Confidence",
      ],
      rows,
      `${result.document_name}_extracted_information`
    );
  }

  const resultCategories = result
    ? Object.entries(result.extracted_information)
    : [];

  return (
    <AppLayout
      title="Information Extraction"
      description="Discover structured insights and important information in your documents."
    >
      <div className="premium-workspace mx-auto max-w-6xl space-y-8 pb-12">

        {/* HERO */}
        <section className="relative overflow-hidden rounded-[2rem] bg-gradient-to-br from-slate-950 via-indigo-950 to-violet-900 p-8 text-white shadow-2xl shadow-indigo-950/15 md:p-10">
          <div className="pointer-events-none absolute -right-20 -top-24 h-72 w-72 rounded-full bg-violet-500/20 blur-3xl" />

          <div className="pointer-events-none absolute -bottom-28 left-1/3 h-72 w-72 rounded-full bg-blue-500/20 blur-3xl" />

          <div className="relative z-10 flex flex-col justify-between gap-8 md:flex-row md:items-center">
            <div className="max-w-2xl">
              <div className="mb-5 inline-flex items-center gap-2 rounded-full border border-white/15 bg-white/10 px-4 py-2 text-xs font-semibold tracking-wide text-violet-100 backdrop-blur">
                <Sparkles size={14} />
                INTELLIGENT DOCUMENT ANALYSIS
              </div>

              <h2 className="text-3xl font-bold tracking-tight md:text-4xl">
                Turn documents into
                <span className="mt-1 block bg-gradient-to-r from-violet-300 to-blue-300 bg-clip-text text-transparent">
                  structured knowledge.
                </span>
              </h2>

              <p className="mt-4 max-w-xl text-sm leading-7 text-slate-300 md:text-base">
                Automatically identify people, organizations, technical
                concepts, important facts and numerical information
                from your documents using local AI.
              </p>
            </div>

            <div className="flex h-28 w-28 shrink-0 items-center justify-center self-start rounded-3xl border border-white/15 bg-white/10 shadow-xl backdrop-blur md:self-center">
              <Scan size={58} className="text-violet-200" />
            </div>
          </div>
        </section>

        {/* ERROR */}
        {error && (
          <div className="flex items-start gap-3 rounded-2xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
            <AlertCircle size={20} className="mt-0.5 shrink-0" />
            <p>{error}</p>
          </div>
        )}

        {/* SUCCESS */}
        {success && (
          <div className="flex items-start gap-3 rounded-2xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-700">
            <CheckCircle2 size={20} className="mt-0.5 shrink-0" />
            <p>{success}</p>
          </div>
        )}

        {/* CONFIGURATION */}
        <section className="grid gap-6 lg:grid-cols-5">

          {/* DOCUMENT SELECTION */}
          <div className="space-y-6 lg:col-span-2">
            <div className="premium-panel rounded-3xl p-6">
              <div className="mb-5 flex items-center gap-3">
                <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-indigo-50 text-indigo-600">
                  <FileText size={22} />
                </div>

                <div>
                  <h3 className="font-bold text-slate-900">
                    Select document
                  </h3>
                  <p className="text-xs text-slate-500">
                    Choose a processed document
                  </p>
                </div>
              </div>

              {loadingDocuments ? (
                <div className="flex items-center gap-2 py-4 text-sm text-slate-500">
                  <LoaderCircle size={17} className="animate-spin" />
                  Loading documents...
                </div>
              ) : completedDocuments.length > 0 ? (
                <>
                  <label
                    htmlFor="extraction-document"
                    className="mb-2 block text-sm font-medium text-slate-700"
                  >
                    Available documents
                  </label>

                  <select
                    id="extraction-document"
                    value={selectedDocument}
                    onChange={(event) => {
                      setSelectedDocument(event.target.value);
                      setResult(null);
                      setError("");
                      setSuccess("");
                    }}
                    disabled={extracting}
                    className="w-full rounded-xl border border-slate-200 bg-slate-50 px-4 py-3 text-sm text-slate-800 outline-none transition focus:border-indigo-400 focus:ring-4 focus:ring-indigo-100 disabled:opacity-60"
                  >
                    {completedDocuments.map((document) => (
                      <option key={document.id} value={document.id}>
                        {document.original_filename}
                      </option>
                    ))}
                  </select>

                  {completedDocuments.find((document) => document.id === selectedDocument) && (
                    <div className="mt-3 flex items-center gap-3 rounded-xl border border-slate-200 bg-white p-3">
                      <DocumentFileIcon fileName={selectedDocumentName} size="sm" />
                      <span className="min-w-0 truncate text-sm font-medium text-slate-700">
                        {selectedDocumentName}
                      </span>
                    </div>
                  )}
                  <div className="mt-4 flex items-center gap-2 text-xs text-slate-500">
                    <CheckCircle2 size={15} className="text-emerald-500" />
                    {completedDocuments.length} processed document(s) available
                  </div>
                </>
              ) : (
                <div className="rounded-xl bg-slate-50 p-5 text-center">
                  <FileText
                    size={30}
                    className="mx-auto mb-3 text-slate-400"
                  />
                  <p className="text-sm font-semibold text-slate-700">
                    No processed documents
                  </p>
                  <p className="mt-1 text-xs leading-5 text-slate-500">
                    Upload and process a document before using
                    information extraction.
                  </p>
                </div>
              )}
            </div>

            {/* EXTRACTION INFO */}
            <div className="rounded-3xl border border-indigo-100 bg-indigo-50/70 p-5">
              <div className="flex items-start gap-3">
                <Info
                  size={19}
                  className="mt-0.5 shrink-0 text-indigo-600"
                />

                <div>
                  <h4 className="text-sm font-semibold text-indigo-950">
                    How extraction works
                  </h4>

                  <p className="mt-2 text-xs leading-6 text-indigo-800">
                    The local AI model analyzes selected document
                    content and returns structured results. Results
                    are checked against stored document chunks before
                    source references are displayed.
                  </p>

                  <p className="mt-2 text-xs leading-6 text-indigo-800">
                    Confidence scores are AI estimates, not
                    statistically calibrated probabilities.
                  </p>
                </div>
              </div>
            </div>
          </div>

          {/* CATEGORY SELECTION */}
          <div className="premium-panel rounded-3xl p-6 lg:col-span-3">
            <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
              <div>
                <h3 className="text-lg font-bold text-slate-900">
                  Extraction categories
                </h3>
                <p className="mt-1 flex items-center gap-2 text-sm text-slate-500">
                  Choose what information the AI should identify.
                </p>
              </div>

              <div className="flex gap-3 text-xs font-semibold">
                <button
                  type="button"
                  onClick={selectAllCategories}
                  disabled={extracting}
                  className="text-indigo-600 transition hover:text-indigo-800 disabled:opacity-50"
                >
                  Select all
                </button>

                <button
                  type="button"
                  onClick={clearCategories}
                  disabled={extracting}
                  className="text-slate-500 transition hover:text-slate-800 disabled:opacity-50"
                >
                  Clear
                </button>
              </div>
            </div>

            <div className="mt-6 grid gap-3 sm:grid-cols-2">
              {extractionCategories.map((category) => {
                const checked = selectedCategories.includes(
                  category.value
                );

                return (
                  <label
                    key={category.value}
                    className={`flex cursor-pointer items-start gap-3 rounded-2xl border p-4 transition-all duration-200 ${
                      checked
                        ? "border-indigo-300 bg-indigo-50/70 shadow-sm"
                        : "border-slate-200 bg-white hover:border-slate-300 hover:bg-slate-50"
                    } ${extracting ? "cursor-not-allowed opacity-60" : ""}`}
                  >
                    <input
                      type="checkbox"
                      checked={checked}
                      disabled={extracting}
                      onChange={() => toggleCategory(category.value)}
                      className="mt-1 h-4 w-4 accent-indigo-600"
                    />

                    <span className="min-w-0">
                      <span className="block text-sm font-semibold text-slate-800">
                        {category.label}
                      </span>

                      <span className="mt-1 block text-xs leading-5 text-slate-500">
                        {category.description}
                      </span>
                    </span>
                  </label>
                );
              })}
            </div>

            <div className="mt-6 border-t border-slate-100 pt-5">
              <div className="mb-4 flex flex-wrap items-center justify-between gap-2 text-xs text-slate-500">
                <span>
                  {selectedCategories.length} of{" "}
                  {extractionCategories.length} categories selected
                </span>

                <span>
                  <DocumentFileIcon fileName={selectedDocumentName} size="sm" />
                  {selectedDocumentName.length > 30
                    ? `${selectedDocumentName.slice(0, 30)}...`
                    : selectedDocumentName}
                </span>
              </div>

              <button
                type="button"
                onClick={handleExtract}
                disabled={
                  extracting ||
                  loadingDocuments ||
                  !selectedDocument ||
                  selectedCategories.length === 0
                }
                className="flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-indigo-600 to-violet-600 px-5 py-3.5 text-sm font-semibold text-white shadow-lg shadow-indigo-600/20 transition-all duration-200 hover:-translate-y-0.5 hover:shadow-xl hover:shadow-indigo-600/25 disabled:cursor-not-allowed disabled:opacity-50 disabled:hover:translate-y-0"
              >
                {extracting ? (
                  <>
                    <LoaderCircle size={18} className="animate-spin" />
                    Extracting information...
                  </>
                ) : (
                  <>
                    <Sparkles size={18} />
                    Extract Information
                  </>
                )}
              </button>
            </div>
          </div>
        </section>

        {/* RESULTS */}
        {extracting && (
          <section className="rounded-3xl border border-indigo-100 bg-white p-10 text-center shadow-sm">
            <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-2xl bg-indigo-50 text-indigo-600">
              <LoaderCircle size={32} className="animate-spin" />
            </div>

            <h3 className="mt-5 text-lg font-bold text-slate-900">
              Analyzing your document
            </h3>

            <p className="mx-auto mt-2 max-w-md text-sm leading-6 text-slate-500">
              The local AI model is identifying information and
              validating its source references. This may take a few
              minutes on a CPU-only system.
            </p>

            <div className="mx-auto mt-6 h-2 max-w-sm overflow-hidden rounded-full bg-slate-100">
              <div className="h-full w-1/2 animate-pulse rounded-full bg-gradient-to-r from-indigo-500 to-violet-500" />
            </div>
          </section>
        )}

        {result && !extracting && (
          <section className="space-y-6">

            {/* RESULT HEADER */}
            <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
              <div>
                <div className="flex items-center gap-2">
                  <CheckCircle2
                    size={21}
                    className="text-emerald-500"
                  />

                  <h3 className="text-xl font-bold text-slate-900">
                    Extraction results
                  </h3>
                </div>

                <p className="mt-1 flex items-center gap-2 text-sm text-slate-500">
                  <DocumentFileIcon fileName={result.document_name} size="sm" />
                  <span>Results for {result.document_name}</span>
                </p>
              </div>

              <div className="flex flex-wrap gap-3">
                <button
                  type="button"
                  onClick={handleExport}
                  className="inline-flex items-center gap-2 premium-secondary-button rounded-xl px-4 py-2.5 text-sm font-semibold shadow-sm transition hover:bg-slate-50"
                >
                  <Download size={17} />
                  Export JSON
                </button>
                <button
                  type="button"
                  onClick={handleExportCSV}
                  className="inline-flex items-center gap-2 premium-secondary-button rounded-xl px-4 py-2.5 text-sm font-semibold shadow-sm transition hover:bg-slate-50"
                >
                  <FileSpreadsheet size={17} />
                  Export CSV
                </button>

                <button
                  type="button"
                  onClick={() => {
                    setResult(null);
                    setSuccess("");
                    setError("");
                  }}
                  className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-indigo-700"
                >
                  <RefreshCw size={17} />
                  New extraction
                </button>
              </div>
            </div>

            {/* RESULT SUMMARY */}
            <div className="grid gap-4 sm:grid-cols-2">
              <div className="premium-panel rounded-2xl p-5">
                <p className="text-sm text-slate-500">
                  Total extracted items
                </p>

                <p className="mt-2 text-3xl font-bold text-slate-900">
                  {result.total_items}
                </p>
              </div>

              <div className="premium-panel rounded-2xl p-5">
                <p className="text-sm text-slate-500">
                  Categories analyzed
                </p>

                <p className="mt-2 text-3xl font-bold text-slate-900">
                  {resultCategories.length}
                </p>
              </div>
            </div>

            {/* CATEGORY RESULTS */}
            <div className="space-y-5">
              {resultCategories.map(([categoryKey, items]) => {
                const categoryInfo = extractionCategories.find(
                  (category) => category.value === categoryKey
                );

                const categoryItems =
                  items as ExtractedInformationItem[];

                return (
                  <div
                    key={categoryKey}
                    className="overflow-hidden rounded-3xl border border-slate-200 bg-white shadow-sm"
                  >
                    <div className="flex items-center justify-between border-b border-slate-100 bg-slate-50/70 px-6 py-4">
                      <div>
                        <h4 className="font-bold text-slate-900">
                          {categoryInfo?.label ?? categoryKey}
                        </h4>

                        <p className="mt-1 text-xs text-slate-500">
                          {categoryItems.length} item(s) found
                        </p>
                      </div>

                      <span className="rounded-full bg-indigo-100 px-3 py-1 text-xs font-semibold text-indigo-700">
                        {categoryItems.length}
                      </span>
                    </div>

                    {categoryItems.length === 0 ? (
                      <div className="px-6 py-8 text-center text-sm text-slate-500">
                        No verifiable information found in this category.
                      </div>
                    ) : (
                      <div className="divide-y divide-slate-100">
                        {categoryItems.map((item, index) => (
                          <div
                            key={`${categoryKey}-${item.value}-${index}`}
                            className="px-6 py-5 transition hover:bg-slate-50/70"
                          >
                            <div className="flex flex-col justify-between gap-3 sm:flex-row">
                              <div className="min-w-0">
                                <h5 className="break-words font-semibold text-slate-900">
                                  {item.value}
                                </h5>

                                {item.description && (
                                  <p className="mt-2 text-sm leading-6 text-slate-600">
                                    {item.description}
                                  </p>
                                )}
                              </div>

                              <div className="flex shrink-0 flex-wrap items-start gap-2">
                                <span className="rounded-full bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-700">
                                  {Math.round(item.confidence * 100)}%
                                  AI estimate
                                </span>
                              </div>
                            </div>

                            <div className="mt-4 flex flex-wrap gap-2">
                              {item.source_page !== null && (
                                <span className="rounded-lg bg-slate-100 px-3 py-1.5 text-xs font-medium text-slate-600">
                                  Page {item.source_page}
                                </span>
                              )}

                              
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>

            <div className="flex items-start gap-3 rounded-2xl border border-amber-200 bg-amber-50 p-4 text-xs leading-6 text-amber-800">
              <Info size={17} className="mt-0.5 shrink-0" />

              <p>
                AI-generated information should be reviewed before
                being used in formal research. Confidence scores are
                estimates, and extraction may not cover every section
                of a long document.
              </p>
            </div>
          </section>
        )}

        {/* EMPTY STATE */}
        {!result && !extracting && (
          <section className="rounded-3xl border border-dashed border-slate-300 bg-white p-10 text-center">
            <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-2xl bg-slate-100 text-slate-500">
              <Scan size={32} />
            </div>

            <h3 className="mt-5 text-lg font-bold text-slate-900">
              Your extracted insights will appear here
            </h3>

            <p className="mx-auto mt-2 max-w-md text-sm leading-6 text-slate-500">
              Select a processed document, choose the information
              categories you need, and start your first extraction.
            </p>
          </section>
        )}
      </div>
    </AppLayout>
  );
}

export default InformationExtractionPage;



