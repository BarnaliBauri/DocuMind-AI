import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import {
  ArrowLeft,
  FileText,
  LoaderCircle,
  AlertCircle,
  ExternalLink,
  Search,
} from "lucide-react";

import AppLayout from "../../components/layout/AppLayout";
import DocumentFileIcon from "../../components/documents/DocumentFileIcon";
import apiClient from "../../services/api/client";

interface SourceChunk {
  document_id: string;
  chunk_index: number;
  page_number: number | null;
  text: string;
}

interface SourceDocument {
  id: string;
  original_filename: string;
  file_type: string;
  total_pages: number;
}

function SourceExplorerPage() {
  const [searchParams] = useSearchParams();

  const documentId = searchParams.get("document_id") ?? "";
  const chunkIndexValue = searchParams.get("chunk_index");
  const chunkIndex = Number(chunkIndexValue);

  const [chunk, setChunk] = useState<SourceChunk | null>(null);
  const [document, setDocument] = useState<SourceDocument | null>(null);
  const [previewUrl, setPreviewUrl] = useState("");
  const [loading, setLoading] = useState(true);
  const [previewLoading, setPreviewLoading] = useState(false);
  const [error, setError] = useState("");

  const hasNoReference = !documentId && chunkIndexValue === null;

  useEffect(() => {
    let active = true;
    let objectUrl = "";

    async function loadSource() {
      if (hasNoReference) {
        setChunk(null);
        setDocument(null);
        setPreviewUrl("");
        setError("");
        setLoading(false);
        return;
      }

      if (
        !documentId ||
        chunkIndexValue === null ||
        !Number.isInteger(chunkIndex) ||
        chunkIndex < 0
      ) {
        setError("This source reference is incomplete or invalid.");
        setLoading(false);
        return;
      }

      setLoading(true);
      setError("");
      setChunk(null);
      setDocument(null);
      setPreviewUrl("");

      try {
        const [chunkResponse, documentResponse] = await Promise.all([
          apiClient.get(
            `/api/documents/${encodeURIComponent(documentId)}/chunks/${chunkIndex}`
          ),
          apiClient.get(
            `/api/documents/${encodeURIComponent(documentId)}`
          ),
        ]);

        if (!active) return;

        setChunk(chunkResponse.data);
        setDocument(documentResponse.data);

        if (
          documentResponse.data.file_type?.toLowerCase() === ".pdf"
        ) {
          setPreviewLoading(true);

          try {
            const previewResponse = await apiClient.get(
              `/api/documents/${encodeURIComponent(documentId)}/preview`,
              { responseType: "blob" }
            );

            if (!active) return;

            objectUrl = URL.createObjectURL(previewResponse.data);
            setPreviewUrl(
              `${objectUrl}#page=${chunkResponse.data.page_number ?? 1}`
            );
          } catch (previewError) {
            console.error("PDF preview failed:", previewError);
          } finally {
            if (active) setPreviewLoading(false);
          }
        }
      } catch (requestError) {
        console.error("Source Explorer loading failed:", requestError);

        if (active) {
          setError(
            "Unable to load this source. It may not exist or you may not have access to it."
          );
        }
      } finally {
        if (active) setLoading(false);
      }
    }

    void loadSource();

    return () => {
      active = false;
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [documentId, chunkIndex, chunkIndexValue, hasNoReference]);

  return (
    <AppLayout
      title="Source Explorer"
      description="Inspect the original evidence behind AI-generated answers."
    >
      <div className="premium-workspace mx-auto w-full max-w-6xl space-y-6 sm:space-y-7">
        {!hasNoReference && (
          <button
            type="button"
            onClick={() => window.history.back()}
            className="inline-flex items-center gap-2 rounded-lg px-3 py-2 text-sm font-medium text-slate-600 transition hover:bg-slate-100"
          >
            <ArrowLeft size={16} />
            Back
          </button>
        )}

        {loading ? (
          <div className="flex items-center justify-center gap-3 rounded-2xl border border-slate-200 bg-white p-12 text-sm text-slate-500">
            <LoaderCircle size={20} className="animate-spin" />
            Loading source evidence...
          </div>
        ) : hasNoReference ? (
          <section className="premium-panel rounded-3xl border border-slate-200/80 bg-white px-5 py-14 text-center shadow-sm sm:px-8 sm:py-16">
            <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-2xl bg-blue-50">
              <FileText size={30} className="text-blue-600" />
            </div>

            <h2 className="mt-5 text-xl font-semibold text-slate-900">
              Explore your document evidence
            </h2>

            <p className="mx-auto mt-2 max-w-lg text-sm leading-6 text-slate-500">
              Source Explorer connects AI-generated answers to the original
              passages in your documents. Open a citation from AI Chat or
              Semantic Search to inspect its supporting evidence.
            </p>

            <div className="mx-auto mt-8 flex max-w-md items-start gap-3 rounded-2xl border border-slate-200/70 bg-slate-50/80 p-4 text-left">
              <Search size={20} className="mt-0.5 shrink-0 text-slate-500" />
              <div>
                <p className="text-sm font-medium text-slate-800">
                  How to get started
                </p>
                <p className="mt-1 text-sm leading-6 text-slate-500">
                  Ask a question in AI Chat or search for information in
                  Semantic Search, then select a source citation.
                </p>
              </div>
            </div>
          </section>
        ) : error ? (
          <div className="flex items-start gap-3 rounded-2xl border border-red-200 bg-red-50 p-5 text-sm text-red-700">
            <AlertCircle size={19} className="mt-0.5 shrink-0" />
            {error}
          </div>
        ) : chunk && document ? (
          <>
            <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="flex items-start gap-3">
                <DocumentFileIcon fileName={document.original_filename} fileType={document.file_type} size="lg" />

                <div className="min-w-0 flex-1">
                  <h2 className="break-words font-semibold text-slate-900">
                    {document.original_filename}
                  </h2>

                  <p className="mt-1 text-sm text-slate-500">
                    {document.file_type?.toUpperCase().replace(".", "")} document
                    {" · "}
                    {document.total_pages} pages
                  </p>

                  <div className="mt-3">
                    <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-medium text-slate-600">
                      {chunk.page_number !== null
                        ? `Page ${chunk.page_number}`
                        : "Page information unavailable"}
                    </span>
                  </div>
                </div>
              </div>
            </section>

            <section className="rounded-2xl border border-blue-200/80 bg-gradient-to-br from-blue-50/80 to-white p-5 shadow-sm sm:p-6">
              <div className="mb-4">
                <h2 className="font-semibold text-slate-900">
                  Retrieved evidence
                </h2>
                <p className="mt-1 text-sm text-slate-500">
                  Exact passage retrieved by the AI during document search.
                </p>
              </div>

              <div className="whitespace-pre-wrap rounded-2xl border border-blue-100 bg-white p-5 text-sm leading-7 text-slate-800 shadow-sm sm:p-6">
                {chunk.text}
              </div>

              <p className="mt-3 text-xs text-slate-500">
                This passage is the evidence retrieved by the AI. It does
                not modify or annotate the original document.
              </p>
            </section>

            {document.file_type?.toLowerCase() === ".pdf" && (
              <section className="premium-panel overflow-hidden rounded-2xl border border-slate-200/80 bg-white shadow-sm">
                <div className="flex items-center justify-between border-b border-slate-200 p-4">
                  <div>
                    <h2 className="font-semibold text-slate-900">
                      Original PDF
                    </h2>
                    <p className="text-xs text-slate-500">
                      Opens at the source page when page information is available.
                    </p>
                  </div>

                  {previewUrl && (
                    <a
                      href={previewUrl}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 text-xs font-medium text-blue-600 hover:underline"
                    >
                      Open separately
                      <ExternalLink size={13} />
                    </a>
                  )}
                </div>

                {previewLoading ? (
                  <div className="flex items-center justify-center gap-2 p-10 text-sm text-slate-500">
                    <LoaderCircle size={17} className="animate-spin" />
                    Loading PDF preview...
                  </div>
                ) : previewUrl ? (
                  <iframe
                    title="Original document PDF preview"
                    src={previewUrl}
                    className="h-[700px] w-full"
                  />
                ) : (
                  <p className="p-6 text-sm text-slate-500">
                    PDF preview is unavailable. You can still inspect the
                    retrieved evidence above.
                  </p>
                )}
              </section>
            )}

            {document.file_type?.toLowerCase() !== ".pdf" && (
              <section className="premium-panel rounded-xl border border-slate-200/80 bg-white p-4 shadow-sm transition-shadow duration-300 hover:shadow-md">
                <p className="text-sm text-slate-600">
                  Original inline preview is currently supported only
                  for PDF files. Your extracted source passage is displayed above.
                </p>
              </section>
            )}
          </>
        ) : null}
      </div>
    </AppLayout>
  );
}

export default SourceExplorerPage;

