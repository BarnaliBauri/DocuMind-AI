
import { useCallback, useEffect, useState } from "react";
import {
  Search,
  FileText,
  RefreshCw,
  ChevronLeft,
  ChevronRight,
  ArrowUpDown,
  Files,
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

function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;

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
  }, [
    currentPage,
    appliedSearch,
    fileType,
    sortBy,
    sortOrder,
  ]);

  useEffect(() => {
    void loadDocuments();
  }, [loadDocuments]);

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
    switch (status.toLowerCase()) {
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
      <div className="mx-auto max-w-7xl space-y-6">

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
            className="inline-flex items-center justify-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm font-medium text-slate-700 transition hover:bg-slate-50 disabled:opacity-50"
          >
            <RefreshCw
              size={16}
              className={loading ? "animate-spin" : ""}
            />
            Refresh
          </button>
        </div>

        {/* Document statistics */}
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center gap-4">
            <div className="rounded-xl bg-blue-50 p-3">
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
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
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
                className="w-full rounded-xl border border-slate-200 bg-white py-3 pl-10 pr-4 text-sm text-slate-700 outline-none transition placeholder:text-slate-400 focus:border-blue-400 focus:ring-2 focus:ring-blue-100"
              />
            </div>

            <button
              type="button"
              onClick={handleSearch}
              className="rounded-xl bg-blue-600 px-6 py-3 text-sm font-medium text-white transition hover:bg-blue-700"
            >
              Search
            </button>

            <select
              value={fileType}
              onChange={(event) =>
                handleFileTypeChange(event.target.value)
              }
              className="rounded-xl border border-slate-200 bg-white px-4 py-3 text-sm text-slate-700 outline-none focus:border-blue-400"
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
              className="rounded-xl border border-slate-200 bg-white px-4 py-3 text-sm text-slate-700 outline-none focus:border-blue-400"
            >
              <option value="uploaded_at">Upload date</option>
              <option value="original_filename">Filename</option>
              <option value="file_size">File size</option>
            </select>

            <button
              type="button"
              onClick={handleSortOrderChange}
              title={`Current order: ${sortOrder}`}
              className="inline-flex items-center justify-center gap-2 rounded-xl border border-slate-200 px-4 py-3 text-sm text-slate-700 transition hover:bg-slate-50"
            >
              <ArrowUpDown size={16} />
              {sortOrder === "desc" ? "Descending" : "Ascending"}
            </button>
          </div>
        </div>

        {/* Document table */}
        <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">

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
                className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700"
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
              <table className="w-full min-w-[750px] text-left">
                <thead className="bg-slate-50 text-xs uppercase tracking-wide text-slate-500">
                  <tr>
                    <th className="px-5 py-4 font-medium">
                      Document
                    </th>

                    <th className="px-5 py-4 font-medium">
                      Size
                    </th>

                    <th className="px-5 py-4 font-medium">
                      Pages
                    </th>

                    <th className="px-5 py-4 font-medium">
                      Uploaded
                    </th>

                    <th className="px-5 py-4 font-medium">
                      Status
                    </th>
                  </tr>
                </thead>

                <tbody className="divide-y divide-slate-100">
                  {documents.map((document) => (
                    <tr
                      key={document.id}
                      className="transition hover:bg-slate-50"
                    >
                      <td className="px-5 py-4">
                        <div className="flex items-center gap-3">
                          <div className="rounded-xl bg-blue-50 p-2.5">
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
                              {document.file_type.replace(".", "")}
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
                          className={`inline-flex rounded-full px-3 py-1 text-xs font-medium capitalize ${getStatusStyle(
                            document.processing_status
                          )}`}
                        >
                          {document.processing_status}
                        </span>
                      </td>
                    </tr>
                  ))}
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
                    setCurrentPage((page) => Math.max(1, page - 1))
                  }
                  disabled={currentPage <= 1}
                  className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-3 py-2 text-sm text-slate-700 hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-40"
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
                  className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-3 py-2 text-sm text-slate-700 hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-40"
                >
                  Next
                  <ChevronRight size={16} />
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    </AppLayout>
  );
}

export default DocumentsPage;