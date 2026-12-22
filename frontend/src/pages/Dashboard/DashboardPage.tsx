import { useCallback, useEffect, useRef, useState } from "react";
import type { ChangeEvent } from "react";
import axios from "axios";

import AppLayout from "../../components/layout/AppLayout";
import apiClient from "../../services/api/client";

import {
  FileText,
  CheckCircle2,
  AlertCircle,
  UploadCloud,
  RefreshCw,
  Eye,
  Download,
  Pencil,
  Trash2,
} from "lucide-react";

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

interface DocumentListResponse {
  total_documents: number;
  current_page: number;
  page_size: number;
  total_pages: number;
  documents: DocumentItem[];
}

const MAX_FILE_SIZE = 10 * 1024 * 1024;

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

  return parsedDate.toLocaleDateString();
}

function normalizeFileType(fileType: string): string {
  return fileType.toLowerCase().trim();
}

function DashboardPage() {
  const fileInputRef = useRef<HTMLInputElement>(null);

  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [totalDocuments, setTotalDocuments] = useState(0);

  const [loadingDocuments, setLoadingDocuments] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [actionLoadingId, setActionLoadingId] = useState<string | null>(null);

  const [message, setMessage] = useState("");
  const [messageType, setMessageType] = useState<
    "success" | "error" | ""
  >("");

  const loadDocuments = useCallback(async () => {
    try {
      const response = await apiClient.get<DocumentListResponse>(
        "/api/documents/",
        {
          params: {
            page: 1,
            page_size: 10,
            sort_by: "uploaded_at",
            sort_order: "desc",
          },
        }
      );

      setDocuments(response.data.documents);
      setTotalDocuments(response.data.total_documents);
    } catch (error) {
      console.error("Unable to load documents:", error);
      setMessage("Unable to load your documents.");
      setMessageType("error");
    } finally {
      setLoadingDocuments(false);
    }
  }, []);

  useEffect(() => {
    void loadDocuments();
  }, [loadDocuments]);

  const handleUpload = async (
    event: ChangeEvent<HTMLInputElement>
  ) => {
    const file = event.target.files?.[0];

    if (!file) return;

    setMessage("");
    setMessageType("");

    const allowedExtensions = [".pdf", ".docx", ".txt"];

    const extension = file.name
      .substring(file.name.lastIndexOf("."))
      .toLowerCase();

    if (!allowedExtensions.includes(extension)) {
      setMessage("Only PDF, DOCX and TXT files are supported.");
      setMessageType("error");
      event.target.value = "";
      return;
    }

    if (file.size === 0) {
      setMessage("Please select a non-empty file.");
      setMessageType("error");
      event.target.value = "";
      return;
    }

    if (file.size > MAX_FILE_SIZE) {
      setMessage("File size must not exceed 10 MB.");
      setMessageType("error");
      event.target.value = "";
      return;
    }

    const formData = new FormData();
    formData.append("file", file);

    try {
      setUploading(true);

      await apiClient.post(
        "/api/documents/upload",
        formData,
        {
          headers: {
            "Content-Type": "multipart/form-data",
          },
          timeout: 120000,
        }
      );

      setMessage(`${file.name} uploaded and processed successfully.`);
      setMessageType("success");

      await loadDocuments();
    } catch (error: unknown) {
      const errorMessage = axios.isAxiosError(error)
        ? error.response?.data?.detail
        : undefined;

      setMessage(
        errorMessage || "Document upload failed. Please try again."
      );

      setMessageType("error");
    } finally {
      setUploading(false);
      event.target.value = "";
    }
  };

  const openFilePicker = () => {
    if (!uploading) {
      fileInputRef.current?.click();
    }
  };

  // Preview PDF, DOCX and TXT documents.
  const handlePreview = async (document: DocumentItem) => {
    const previewWindow = window.open("about:blank", "_blank");

    if (!previewWindow) {
      setMessage(
        "Your browser blocked the preview window. Allow popups and try again."
      );
      setMessageType("error");
      return;
    }

    try {
      setActionLoadingId(document.id);
      setMessage("");

      const response = await apiClient.get(
        `/api/documents/${document.id}/preview`,
        { responseType: "blob" }
      );

      const blobUrl = URL.createObjectURL(response.data);

      previewWindow.location.href = blobUrl;

      // Keep the URL alive while the document is being viewed.
      window.setTimeout(() => {
        URL.revokeObjectURL(blobUrl);
      }, 60000);

    } catch (error: unknown) {
      previewWindow.close();

      const errorMessage = axios.isAxiosError(error)
        ? error.response?.data?.detail
        : undefined;

      setMessage(errorMessage || "Unable to preview this document.");
      setMessageType("error");
    } finally {
      setActionLoadingId(null);
    }
  };

  // Download the original document.
  const handleDownload = async (document: DocumentItem) => {
    try {
      setActionLoadingId(document.id);

      const response = await apiClient.get(
        `/api/documents/${document.id}/download`,
        { responseType: "blob" }
      );

      const blobUrl = URL.createObjectURL(response.data);
      const link = window.document.createElement("a");

      link.href = blobUrl;
      link.download = document.original_filename;

      window.document.body.appendChild(link);
      link.click();
      link.remove();

      URL.revokeObjectURL(blobUrl);

    } catch {
      setMessage("Unable to download this document.");
      setMessageType("error");
    } finally {
      setActionLoadingId(null);
    }
  };

  // Rename a document.
  const handleRename = async (document: DocumentItem) => {
    const extension = normalizeFileType(document.file_type);

    const currentName = document.original_filename;

    const suggestedName = currentName.toLowerCase().endsWith(extension)
      ? currentName.slice(0, -extension.length)
      : currentName;

    const newName = window.prompt(
      `Enter a new filename. Keep the ${extension} extension.`,
      suggestedName
    );

    if (newName === null) return;

    const cleanedName = newName.trim();

    if (!cleanedName) {
      setMessage("Filename cannot be empty.");
      setMessageType("error");
      return;
    }

    const finalFilename = cleanedName.toLowerCase().endsWith(extension)
      ? cleanedName
      : `${cleanedName}${extension}`;

    if (finalFilename.length > 255) {
      setMessage("Filename must not exceed 255 characters.");
      setMessageType("error");
      return;
    }

    try {
      setActionLoadingId(document.id);
      setMessage("");

      await apiClient.patch(
        `/api/documents/${document.id}/rename`,
        { new_filename: finalFilename }
      );

      setMessage("Document renamed successfully.");
      setMessageType("success");

      await loadDocuments();

    } catch (error: unknown) {
      const errorMessage = axios.isAxiosError(error)
        ? error.response?.data?.detail
        : undefined;

      setMessage(errorMessage || "Unable to rename this document.");
      setMessageType("error");
    } finally {
      setActionLoadingId(null);
    }
  };

  // Delete a document and its associated database records.
  const handleDelete = async (document: DocumentItem) => {
    const confirmed = window.confirm(
      `Are you sure you want to delete "${document.original_filename}"?\n\nThis will permanently delete the document, its chunks and embeddings.`
    );

    if (!confirmed) return;

    try {
      setActionLoadingId(document.id);
      setMessage("");

      await apiClient.delete(
        `/api/documents/${document.id}`
      );

      setMessage("Document deleted successfully.");
      setMessageType("success");

      await loadDocuments();

    } catch (error: unknown) {
      const errorMessage = axios.isAxiosError(error)
        ? error.response?.data?.detail
        : undefined;

      setMessage(errorMessage || "Unable to delete this document.");
      setMessageType("error");
    } finally {
      setActionLoadingId(null);
    }
  };

  const recentProcessed = documents.filter(
    (document) => document.processing_status === "completed"
  ).length;

  const recentAttention = documents.filter(
    (document) =>
      ["failed", "pending", "processing"].includes(
        document.processing_status
      )
  ).length;

  const stats = [
    {
      title: "Total Documents",
      value: String(totalDocuments),
      description: "Documents in your workspace",
      icon: FileText,
    },
    {
      title: "Recently Processed",
      value: String(recentProcessed),
      description: "Completed in the latest 10 documents",
      icon: CheckCircle2,
    },
    {
      title: "Needs Attention",
      value: String(recentAttention),
      description: "Pending, processing or failed",
      icon: AlertCircle,
    },
  ];

  return (
    <AppLayout
      title="Dashboard"
      description="Welcome to your DocuMind AI workspace."
    >
      <div className="dashboard-page space-y-7">

        {/* Workspace heading */}
        <section className="dashboard-hero flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div>
            <h3 className="text-2xl font-bold text-slate-900">
              Your knowledge, intelligently organized.
            </h3>

            <p className="mt-1 text-sm text-slate-500">
              Manage, search, and understand your documents with AI.
            </p>
          </div>

          <button
            type="button"
            onClick={openFilePicker}
            disabled={uploading}
            className="inline-flex items-center justify-center gap-2 premium-primary-button px-5 py-3 text-sm font-semibold text-white disabled:cursor-not-allowed disabled:opacity-60"
          >
            <UploadCloud size={18} />
            {uploading ? "Uploading..." : "Upload document"}
          </button>

          <input
            ref={fileInputRef}
            type="file"
            accept=".pdf,.docx,.txt"
            className="hidden"
            onChange={handleUpload}
          />
        </section>

        {/* Upload and action feedback */}
        {message && (
          <div
            role="status"
            className={`rounded-lg border px-4 py-3 text-sm ${
              messageType === "success"
                ? "border-green-200 premium-status-completed"
                : "border-red-200 premium-status-failed"
            }`}
          >
            {message}
          </div>
        )}

        {/* Dashboard statistics */}
        <section className="grid grid-cols-1 gap-5 sm:grid-cols-2 xl:grid-cols-3">
          {stats.map((stat, index) => {
            const Icon = stat.icon;

            return (
              <div
                key={stat.title}
                className={`premium-stat-card dashboard-stat-card dashboard-stat-card-${index + 1}`}
              >
                <div className="flex items-center justify-between">
                  <p className="text-sm font-medium text-slate-500">
                    {stat.title}
                  </p>

                  <div className="premium-icon-tile p-3">
                    <Icon size={21} />
                  </div>
                </div>

                <p className="mt-4 text-3xl font-bold text-slate-900">
                  {stat.value}
                </p>

                <p className="mt-1 text-xs text-slate-500">
                  {stat.description}
                </p>
              </div>
            );
          })}
        </section>

        {/* Document list */}
        <section className="premium-panel dashboard-documents-panel overflow-hidden">

          <div className="dashboard-documents-header flex items-center justify-between gap-4 border-b border-slate-100 px-5 py-5 sm:px-6">
            <div>
              <h3 className="font-semibold text-slate-900">
                Your documents
              </h3>

              <p className="mt-1 text-sm text-slate-500">
                {totalDocuments} document(s) in your workspace
              </p>
            </div>

            <button
              type="button"
              onClick={() => void loadDocuments()}
              disabled={loadingDocuments}
              className="rounded-lg p-2 text-slate-500 transition hover:bg-slate-100 hover:text-blue-600"
              title="Refresh documents"
            >
              <RefreshCw
                size={18}
                className={loadingDocuments ? "animate-spin" : ""}
              />
            </button>
          </div>

          {loadingDocuments ? (
            <div className="p-10 text-center text-sm text-slate-500">
              Loading your documents...
            </div>
          ) : documents.length === 0 ? (
            <div className="p-10 text-center">
              <UploadCloud
                size={34}
                className="mx-auto text-slate-400"
              />

              <h4 className="mt-3 font-semibold text-slate-800">
                No documents yet
              </h4>

              <p className="mt-1 text-sm text-slate-500">
                Upload a PDF, DOCX, or TXT file to get started.
              </p>

              <button
                type="button"
                onClick={openFilePicker}
                className="mt-5 text-sm font-semibold text-blue-600 hover:text-blue-700"
              >
                Choose a document
              </button>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="premium-table w-full text-left text-sm">
                <thead className="bg-slate-50/90 text-[11px] uppercase tracking-wider text-slate-500">
                  <tr>
                    <th className="px-6 py-4 font-semibold">
                      Document
                    </th>

                    <th className="px-6 py-4 font-semibold">
                      Type
                    </th>

                    <th className="px-6 py-4 font-semibold">
                      Size
                    </th>

                    <th className="px-6 py-4 font-semibold">
                      Uploaded
                    </th>

                    <th className="px-6 py-4 font-semibold">
                      Status
                    </th>

                    <th className="px-6 py-4 text-right font-semibold">
                      Actions
                    </th>
                  </tr>
                </thead>

                <tbody className="divide-y divide-slate-100">
                  {documents.map((document) => {
                    const fileType = normalizeFileType(document.file_type);

                    const isPreviewSupported = [
                      ".pdf",
                      ".docx",
                      ".txt",
                    ].includes(fileType);

                    return (
                      <tr
                        key={document.id}
                        className="transition-colors duration-150 hover:bg-blue-50/40"
                      >
                        <td className="px-6 py-4">
                          <div className="flex items-center gap-3">
                            <div
                              className={`relative flex h-12 w-11 shrink-0 flex-col items-center justify-center rounded-xl border ${
                                fileType === ".pdf"
                                  ? "border-red-100 bg-red-50 text-red-600"
                                  : fileType === ".docx"
                                    ? "border-blue-100 bg-blue-50 text-blue-600"
                                    : "border-emerald-100 bg-emerald-50 text-emerald-600"
                              }`}
                              title={`${fileType.replace(".", "").toUpperCase()} document`}
                            >
                              <FileText size={21} strokeWidth={2} />
                              <span className="mt-0.5 text-[8px] font-extrabold tracking-wide">
                                {fileType.replace(".", "").toUpperCase()}
                              </span>
                            </div>

                            <div className="max-w-xs">
                              <p className="truncate font-medium text-slate-800">
                                {document.original_filename}
                              </p>
                            </div>
                          </div>
                        </td>

                        <td className="px-6 py-4 font-medium text-slate-600">
                          {fileType.replace(".", "").toUpperCase()}
                        </td>

                        <td className="px-6 py-4 text-slate-600">
                          {formatFileSize(document.file_size)}
                        </td>

                        <td className="px-6 py-4 text-slate-600">
                          {formatDate(document.uploaded_at)}
                        </td>

                        <td className="px-6 py-4">
                          <span
                            className={`rounded-full border px-3 py-1 text-xs font-semibold ${
                              document.processing_status === "completed"
                                ? "premium-status-completed"
                                : document.processing_status === "failed"
                                  ? "premium-status-failed"
                                  : "premium-status-pending"
                            }`}
                          >
                            {document.processing_status}
                          </span>
                        </td>

                        {/* Document actions */}
                        <td className="px-6 py-4">
                          <div className="flex items-center justify-end gap-1">

                            <button
                              type="button"
                              onClick={() => void handlePreview(document)}
                              disabled={
                                actionLoadingId === document.id ||
                                document.processing_status !== "completed" ||
                                !isPreviewSupported
                              }
                              title={
                                isPreviewSupported
                                  ? "Preview document"
                                  : "Preview not supported"
                              }
                              aria-label={`Preview ${document.original_filename}`}
                              className="rounded-lg p-2 text-slate-500 transition hover:bg-blue-50 hover:text-blue-600 disabled:cursor-not-allowed disabled:opacity-30"
                            >
                              <Eye size={17} />
                            </button>

                            <button
                              type="button"
                              onClick={() => void handleDownload(document)}
                              disabled={actionLoadingId === document.id}
                              title="Download"
                              aria-label={`Download ${document.original_filename}`}
                              className="rounded-lg p-2 text-slate-500 transition hover:bg-blue-50 hover:text-blue-600 disabled:opacity-30"
                            >
                              <Download size={17} />
                            </button>

                            <button
                              type="button"
                              onClick={() => void handleRename(document)}
                              disabled={actionLoadingId === document.id}
                              title="Rename"
                              aria-label={`Rename ${document.original_filename}`}
                              className="rounded-lg p-2 text-slate-500 transition hover:bg-blue-50 hover:text-blue-600 disabled:opacity-30"
                            >
                              <Pencil size={17} />
                            </button>

                            <button
                              type="button"
                              onClick={() => void handleDelete(document)}
                              disabled={actionLoadingId === document.id}
                              title="Delete"
                              aria-label={`Delete ${document.original_filename}`}
                              className="rounded-lg p-2 text-slate-500 transition hover:bg-red-50 hover:text-red-600 disabled:opacity-30"
                            >
                              <Trash2 size={17} />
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
        </section>

      </div>
    </AppLayout>
  );
}

export default DashboardPage;
