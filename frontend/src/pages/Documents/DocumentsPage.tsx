
import { useCallback, useEffect, useState } from "react";
import {
  Search,
  FileText,
  RefreshCw,
  ChevronLeft,
  ChevronRight,
  ArrowUpDown,
  Files,
  Eye,
  Download,
  X,
  Loader2,
} from "lucide-react";

import AppLayout from "../../components/layout/AppLayout";
import apiClient from "../../services/api/client";

interface DocumentItem {
  id: string;
  original_filename: string;
  file_type: string;
  file_size: number;
  total_pages: number;
  total_chunks: number;
  processing_status: string;
  uploaded_at: string;
}

interface DocumentsResponse {
  total_documents: number;
  current_page: number;
  page_size: number;
  total_pages: number;
  documents: DocumentItem[];
}

// Detect file type using file_type, MIME type or filename.
function normalizeFileType(
  fileType: string,
  filename: string = ""
): string {
  const type = (fileType || "").toLowerCase().trim();

  // MIME type detection
  if (
    type.includes("wordprocessingml") ||
    type.includes("msword")
  ) {
    return "docx";
  }

  if (type.includes("pdf")) return "pdf";
  if (type.includes("text/plain")) return "txt";

  // Extension detection
  const normalized = type.replace(/^\./, "");

  if (["pdf", "docx", "txt"].includes(normalized)) {
    return normalized;
  }

  // Filename fallback
  const name = (filename || "").toLowerCase().trim();

  if (name.endsWith(".docx")) return "docx";
  if (name.endsWith(".pdf")) return "pdf";
  if (name.endsWith(".txt")) return "txt";

  return "";
}

function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;

  if (bytes < 1024 * 1024) {
    return `${(bytes / 1024).toFixed(1)} KB`;
  }

  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function formatDate(date: string): string {
  const parsedDate = new Date(date);

  if (Number.isNaN(parsedDate.getTime())) {
    return "Unknown date";
  }

  return parsedDate.toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

function DocumentsPage() {
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [totalDocuments, setTotalDocuments] = useState(0);
  const [currentPage, setCurrentPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);

  const [searchInput, setSearchInput] = useState("");
  const [appliedSearch, setAppliedSearch] = useState("");
  const [fileType, setFileType] = useState("");
  const [sortBy, setSortBy] = useState("uploaded_at");
  const [sortOrder, setSortOrder] = useState("desc");

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [previewLoading, setPreviewLoading] = useState<string | null>(null);
  const [previewError, setPreviewError] = useState("");
  const [previewDocument, setPreviewDocument] =
    useState<DocumentItem | null>(null);
  const [previewUrl, setPreviewUrl] = useState("");

  const pageSize = 10;

  const loadDocuments = useCallback(async () => {
    try {
      setLoading(true);
      setError("");

      const response = await apiClient.get<DocumentsResponse>(
        "/api/documents/",
        {
          params: {
            page: currentPage,
            page_size: pageSize,
            search: appliedSearch || undefined,
            file_type: fileType || undefined,
            sort_by: sortBy,
            sort_order: sortOrder,
          },
        }
      );

      setDocuments(response.data.documents);
      setTotalDocuments(response.data.total_documents);
      setTotalPages(Math.max(response.data.total_pages, 1));
    } catch (err) {
      console.error("Failed to load documents:", err);
      setError("Unable to load your documents. Please try again.");
    } finally {
      setLoading(false);
    }
  }, [currentPage, appliedSearch, fileType, sortBy, sortOrder]);

  useEffect(() => {
    void loadDocuments();
  }, [loadDocuments]);

  // Revoke preview URL when it changes or the component unmounts.
  useEffect(() => {
    return () => {
      if (previewUrl) {
        URL.revokeObjectURL(previewUrl);
      }
    };
  }, [previewUrl]);

  // Preview PDF, DOCX and TXT documents.
  const handlePreview = async (document: DocumentItem) => {
    try {
      setPreviewLoading(document.id);
      setPreviewError("");

      const extension = normalizeFileType(
        document.file_type,
        document.original_filename
      );

      if (!["pdf", "docx", "txt"].includes(extension)) {
        setPreviewError("Preview is not supported for this file type.");
        return;
      }

      setPreviewDocument(null);

      const response = await apiClient.get(
        `/api/documents/${document.id}/preview`,
        {
          responseType: "blob",
        }
      );

      const mimeTypes: Record<string, string> = {
        pdf: "application/pdf",
        docx: "text/html;charset=utf-8",
        txt: "text/plain;charset=utf-8",
      };

      const blob = new Blob([response.data], {
        type: mimeTypes[extension],
      });

      setPreviewUrl(URL.createObjectURL(blob));
      setPreviewDocument(document);
    } catch (err) {
      console.error("Document preview failed:", err);
      setPreviewError(
        "Unable to preview this document. Please try again."
      );
    } finally {
      setPreviewLoading(null);
    }
  };

  const closePreview = () => {
    setPreviewUrl("");
    setPreviewDocument(null);
    setPreviewError("");
  };

  // Download documents using the authenticated API client.
  const handleDownload = async (document: DocumentItem) => {
    try {
      const response = await apiClient.get(
        `/api/documents/${document.id}/download`,
        {
          responseType: "blob",
        }
      );

      const objectUrl = URL.createObjectURL(response.data);
      const link = window.document.createElement("a");

      link.href = objectUrl;
      link.download = document.original_filename;

      window.document.body.appendChild(link);
      link.click();
      link.remove();

      URL.revokeObjectURL(objectUrl);
    } catch (err) {
      console.error("Document download failed:", err);
      setPreviewError("Unable to download this document.");
    }
  };

  const handleSearch = () => {
    setCurrentPage(1);
    setAppliedSearch(searchInput.trim());
  };

  const handleFileTypeChange = (value: string) => {
    setFileType(value);
    setCurrentPage(1);
  };

  const handleSortChange = (value: string) => {
    setSortBy(value);
    setCurrentPage(1);
  };

  const handleSortOrderChange = () => {
    setSortOrder((previous) =>
      previous === "desc" ? "asc" : "desc"
    );
    setCurrentPage(1);
  };

  const getStatusStyle = (status: string) => {
    switch ((status || "").toLowerCase()) {
      case "completed":
        return "bg-emerald-50 text-emerald-700";
      case "processing":
        return "bg-amber-50 text-amber-700";
      case "failed":
        return "bg-red-50 text-red-700";
      default:
        return "bg-slate-100 text-slate-600";
    }
  };

  return (
    <AppLayout
      title="Documents"
      description="Manage, search and organize your uploaded documents."
    >
      <div className="documents-page mx-auto max-w-7xl space-y-7">

        {/* Page heading */}
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h2 className="text-2xl font-semibold text-slate-900">
              Your Documents
            </h2>
            <p className="mt-1 text-sm text-slate-500">
              Access and manage all your uploaded files in one place.
            </p>
          </div>

          <button
            type="button"
            onClick={() => void loadDocuments()}
            disabled={loading}
            className="inline-flex items-center justify-center gap-2 premium-secondary-button disabled:opacity-50"
          >
            <RefreshCw
              size={16}
              className={loading ? "animate-spin" : ""}
            />
            Refresh
          </button>
        </div>

        {/* Statistics */}
        <div className="premium-panel p-5">
          <div className="flex items-center gap-4">
            <div className="premium-icon-tile">
              <Files className="text-blue-600" size={23} />
            </div>

            <div>
              <p className="text-sm text-slate-500">
                Total Documents
              </p>
              <p className="text-2xl font-semibold text-slate-900">
                {totalDocuments}
              </p>
            </div>
          </div>
        </div>

        {/* Search and filters */}
        <div className="premium-panel p-5">
          <div className="flex flex-col gap-3 lg:flex-row">
            <div className="relative flex-1">
              <Search
                size={18}
                className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400"
              />

              <input
                type="text"
                value={searchInput}
                onChange={(event) =>
                  setSearchInput(event.target.value)
                }
                onKeyDown={(event) => {
                  if (event.key === "Enter") handleSearch();
                }}
                placeholder="Search documents by filename..."
                className="w-full premium-input py-3 pl-10 pr-4"
              />
            </div>

            <button
              type="button"
              onClick={handleSearch}
              aria-label="Search documents"
              title="Search documents"
              className="premium-primary-button flex h-[42px] w-[46px] shrink-0 items-center justify-center rounded-xl"
            >
              <Search size={19} />
            </button>

            <select
              value={fileType}
              onChange={(event) =>
                handleFileTypeChange(event.target.value)
              }
              className="premium-input px-4 py-3"
            >
              <option value="">All file types</option>
              <option value=".pdf">PDF</option>
              <option value=".docx">DOCX</option>
              <option value=".txt">TXT</option>
            </select>

            <select
              value={sortBy}
              onChange={(event) =>
                handleSortChange(event.target.value)
              }
              className="premium-input px-4 py-3"
            >
              <option value="uploaded_at">Upload date</option>
              <option value="original_filename">Filename</option>
              <option value="file_size">File size</option>
            </select>

            <button
              type="button"
              onClick={handleSortOrderChange}
              title={`Current order: ${sortOrder}`}
              className="premium-secondary-button"
            >
              <ArrowUpDown size={16} />
              {sortOrder === "desc" ? "Descending" : "Ascending"}
            </button>
          </div>
        </div>

        {/* Document table */}
        <div className="premium-panel overflow-hidden">
          <div className="border-b border-slate-100 px-5 py-4">
            <h3 className="font-semibold text-slate-900">
              All Documents
            </h3>
            <p className="mt-1 text-xs text-slate-500">
              {totalDocuments} document(s) found
            </p>
          </div>

          {loading ? (
            <div className="flex flex-col items-center justify-center gap-3 py-16">
              <RefreshCw
                size={25}
                className="animate-spin text-blue-600"
              />
              <p className="text-sm text-slate-500">
                Loading your documents...
              </p>
            </div>
          ) : error ? (
            <div className="flex flex-col items-center gap-3 px-5 py-16 text-center">
              <p className="text-sm text-red-600">{error}</p>
              <button
                type="button"
                onClick={() => void loadDocuments()}
                className="premium-primary-button"
              >
                Try again
              </button>
            </div>
          ) : documents.length === 0 ? (
            <div className="flex flex-col items-center justify-center px-5 py-16 text-center">
              <div className="rounded-2xl bg-slate-100 p-4">
                <FileText size={30} className="text-slate-400" />
              </div>

              <h4 className="mt-4 font-semibold text-slate-800">
                No documents found
              </h4>

              <p className="mt-1 max-w-sm text-sm text-slate-500">
                Try changing your search or file type filter.
                Uploaded documents will appear here.
              </p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="premium-table w-full min-w-[850px] text-left">
                <thead className="bg-slate-50/80 text-xs uppercase tracking-wider text-slate-500">
                  <tr>
                    <th className="px-5 py-4 font-medium">Document</th>
                    <th className="px-5 py-4 font-medium">Size</th>
                    <th className="px-5 py-4 font-medium">Pages</th>
                    <th className="px-5 py-4 font-medium">Uploaded</th>
                    <th className="px-5 py-4 font-medium">Status</th>
                    <th className="px-5 py-4 text-right font-medium">
                      Actions
                    </th>
                  </tr>
                </thead>

                <tbody className="divide-y divide-slate-100">
                  {documents.map((document) => {
                    const normalizedType = normalizeFileType(
                      document.file_type,
                      document.original_filename
                    );

                    const supported = [
                      "pdf",
                      "docx",
                      "txt",
                    ].includes(normalizedType);

                    return (
                      <tr
                        key={document.id}
                        className="transition-colors duration-200 hover:bg-blue-50/50"
                      >
                        <td className="px-5 py-4">
                          <div className="flex items-center gap-3">
                            <div className="premium-icon-tile">
                              <FileText
                                size={19}
                                className="text-blue-600"
                              />
                            </div>

                            <div>
                              <p className="max-w-[280px] truncate text-sm font-medium text-slate-800">
                                {document.original_filename}
                              </p>
                              <p className="mt-1 text-xs uppercase text-slate-400">
                                {normalizedType || document.file_type}
                              </p>
                            </div>
                          </div>
                        </td>

                        <td className="px-5 py-4 text-sm text-slate-600">
                          {formatFileSize(document.file_size)}
                        </td>

                        <td className="px-5 py-4 text-sm text-slate-600">
                          {document.total_pages ?? "—"}
                        </td>

                        <td className="px-5 py-4 text-sm text-slate-600">
                          {formatDate(document.uploaded_at)}
                        </td>

                        <td className="px-5 py-4">
                          <span
                            className={`inline-flex rounded-full px-3 py-1.5 text-xs font-semibold capitalize ${getStatusStyle(
                              document.processing_status
                            )}`}
                          >
                            {document.processing_status}
                          </span>
                        </td>

                        <td className="px-5 py-4">
                          <div className="flex items-center justify-end gap-2">
                            <button
                              type="button"
                              onClick={() =>
                                void handlePreview(document)
                              }
                              disabled={
                                !supported ||
                                previewLoading === document.id
                              }
                              title={
                                supported
                                  ? "Preview document"
                                  : `Preview not supported: ${document.file_type}`
                              }
                              aria-label={`Preview ${document.original_filename}`}
                              className="rounded-lg border border-blue-100 bg-blue-50 p-2.5 text-blue-600 transition hover:bg-blue-100 disabled:cursor-not-allowed disabled:opacity-40"
                            >
                              {previewLoading === document.id ? (
                                <Loader2
                                  size={17}
                                  className="animate-spin"
                                />
                              ) : (
                                <Eye size={17} />
                              )}
                            </button>

                            <button
                              type="button"
                              onClick={() =>
                                void handleDownload(document)
                              }
                              title="Download document"
                              aria-label={`Download ${document.original_filename}`}
                              className="rounded-lg border border-slate-200 bg-white p-2.5 text-slate-600 transition hover:bg-slate-100"
                            >
                              <Download size={17} />
                            </button>
                          </div>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}

          {/* Pagination */}
          {!loading && !error && documents.length > 0 && (
            <div className="flex flex-col gap-3 border-t border-slate-100 px-5 py-4 sm:flex-row sm:items-center sm:justify-between">
              <p className="text-sm text-slate-500">
                Page {currentPage} of {totalPages}
              </p>

              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() =>
                    setCurrentPage((page) =>
                      Math.max(1, page - 1)
                    )
                  }
                  disabled={currentPage <= 1}
                  className="inline-flex items-center gap-1 premium-secondary-button disabled:cursor-not-allowed disabled:opacity-40"
                >
                  <ChevronLeft size={16} />
                  Previous
                </button>

                <button
                  type="button"
                  onClick={() =>
                    setCurrentPage((page) =>
                      Math.min(totalPages, page + 1)
                    )
                  }
                  disabled={currentPage >= totalPages}
                  className="inline-flex items-center gap-1 premium-secondary-button disabled:cursor-not-allowed disabled:opacity-40"
                >
                  Next
                  <ChevronRight size={16} />
                </button>
              </div>
            </div>
          )}
        </div>

        {/* Preview and download errors */}
        {previewError && (
          <div
            role="alert"
            className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700"
          >
            {previewError}

            <button
              type="button"
              onClick={() => setPreviewError("")}
              className="ml-3 font-semibold underline"
            >
              Dismiss
            </button>
          </div>
        )}

        {/* Document preview modal */}
        {previewDocument && previewUrl && (
          <div
            className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/70 p-3 backdrop-blur-sm sm:p-6"
            onClick={closePreview}
          >
            <div
              className="flex h-[90vh] w-full max-w-6xl flex-col overflow-hidden rounded-2xl bg-white shadow-2xl"
              onClick={(event) => event.stopPropagation()}
            >
              <div className="flex items-center justify-between gap-3 border-b border-slate-200 px-4 py-3 sm:px-6">
                <div className="min-w-0">
                  <h3 className="truncate text-sm font-semibold text-slate-900 sm:text-base">
                    {previewDocument.original_filename}
                  </h3>

                  <p className="text-xs text-slate-500">
                    Document preview
                  </p>
                </div>

                <button
                  type="button"
                  onClick={closePreview}
                  aria-label="Close preview"
                  className="rounded-lg p-2 text-slate-500 transition hover:bg-slate-100 hover:text-slate-900"
                >
                  <X size={20} />
                </button>
              </div>

              <div className="min-h-0 flex-1 bg-slate-100">
                {normalizeFileType(
                  previewDocument.file_type,
                  previewDocument.original_filename
                ) === "pdf" ? (
                  <iframe
                    src={previewUrl}
                    title="PDF preview"
                    className="h-full w-full border-0"
                  />
                ) : normalizeFileType(
                    previewDocument.file_type,
                    previewDocument.original_filename
                  ) === "docx" ? (
                  <iframe
                    src={previewUrl}
                    title="DOCX preview"
                    sandbox=""
                    className="h-full w-full border-0 bg-white"
                  />
                ) : (
                  <iframe
                    src={previewUrl}
                    title="TXT preview"
                    className="h-full w-full border-0 bg-white"
                  />
                )}
              </div>
            </div>
          </div>
        )}
      </div>
    </AppLayout>
  );
}

export default DocumentsPage;
