
import { useCallback, useEffect, useState } from "react";
import {
  BrainCircuit,
  MessageSquare,
  Plus,
  Send,
  Sparkles,
  User,
  PanelLeftClose,
  PanelLeftOpen,
  FileText,
  LoaderCircle,
  AlertCircle,
  RefreshCw,
  Check,
} from "lucide-react";
import axios from "axios";

import AppLayout from "../../components/layout/AppLayout";

import {
  askQuestion,
  type ChatSource,
} from "../../services/api/chatService";

import {
  getAllDocuments,
  type DocumentItem,
} from "../../services/api/documentService";


interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  sources?: ChatSource[];
}

type DocumentScope = "all" | "selected" | "single";


function ChatPage() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [question, setQuestion] = useState("");
  const [conversationId, setConversationId] = useState<string | null>(null);

  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [loading, setLoading] = useState(false);

  const [error, setError] = useState("");
  const [failedQuestion, setFailedQuestion] = useState("");

  // Document selection state.
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [documentsLoading, setDocumentsLoading] = useState(true);
  const [documentsError, setDocumentsError] = useState("");

  const [documentScope, setDocumentScope] =
    useState<DocumentScope>("all");

  const [selectedDocumentIds, setSelectedDocumentIds] =
    useState<string[]>([]);

  const [singleDocumentId, setSingleDocumentId] = useState("");


  // Load the authenticated user's documents.
  const loadDocuments = useCallback(async () => {
    try {
      setDocumentsLoading(true);
      setDocumentsError("");

      const result = await getAllDocuments();

      setDocuments(result);

      // Keep only selections that still exist and are completed.
      const completedIds = new Set(
        result
          .filter((document) =>
            document.processing_status.toLowerCase() === "completed"
          )
          .map((document) => document.id)
      );

      setSelectedDocumentIds((previous) =>
        previous.filter((id) => completedIds.has(id))
      );

      setSingleDocumentId((previous) =>
        completedIds.has(previous) ? previous : ""
      );

    } catch (err) {
      console.error("Failed to load chat documents:", err);
      setDocumentsError(
        "Unable to load your documents. Please try again."
      );
    } finally {
      setDocumentsLoading(false);
    }
  }, []);


  useEffect(() => {
    void loadDocuments();
  }, [loadDocuments]);


  // Only completed documents can be used for AI retrieval.
  const completedDocuments = documents.filter(
    (document) =>
      document.processing_status.toLowerCase() === "completed"
  );


  const handleNewChat = () => {
    if (loading) return;

    setMessages([]);
    setQuestion("");
    setConversationId(null);
    setError("");
    setFailedQuestion("");
  };


  const toggleDocumentSelection = (documentId: string) => {
    setSelectedDocumentIds((previous) =>
      previous.includes(documentId)
        ? previous.filter((id) => id !== documentId)
        : [...previous, documentId]
    );
  };


  const handleSend = async (retryQuestion?: string) => {
    const trimmedQuestion = (retryQuestion ?? question).trim();

    if (!trimmedQuestion || loading) return;

    // Validate document selection before sending.
    if (
      documentScope === "selected" &&
      selectedDocumentIds.length === 0
    ) {
      setError("Please select at least one completed document.");
      return;
    }

    if (
      documentScope === "single" &&
      !singleDocumentId
    ) {
      setError("Please select a document before asking your question.");
      return;
    }

    const documentIds =
      documentScope === "all"
        ? undefined
        : documentScope === "selected"
          ? selectedDocumentIds
          : [singleDocumentId];


    const userMessage: ChatMessage = {
      id: crypto.randomUUID(),
      role: "user",
      content: trimmedQuestion,
    };

    setMessages((previous) => [...previous, userMessage]);
    setQuestion("");
    setError("");
    setFailedQuestion("");
    setLoading(true);

    try {
      const response = await askQuestion({
        question: trimmedQuestion,
        conversation_id: conversationId,
        top_k: 5,
        min_similarity: 0.30,
        document_ids: documentIds,
      });

      setConversationId(response.conversation_id);

      const assistantMessage: ChatMessage = {
        id: crypto.randomUUID(),
        role: "assistant",
        content: response.answer,
        sources: response.sources,
      };

      setMessages((previous) => [...previous, assistantMessage]);

    } catch (err) {
      console.error("AI Chat request failed:", err);

      let errorMessage =
        "Unable to generate an answer. Please try again.";

      if (axios.isAxiosError(err)) {
        const detail = err.response?.data?.detail;

        if (typeof detail === "string") {
          errorMessage = detail;
        } else if (err.code === "ECONNABORTED") {
          errorMessage =
            "The AI is taking longer than expected. Please try again.";
        } else if (!err.response) {
          errorMessage =
            "Cannot connect to the backend. Make sure FastAPI is running.";
        } else if (err.response.status === 401) {
          errorMessage =
            "Your session has expired. Please log in again.";
        } else if (err.response.status === 503) {
          errorMessage =
            "The local AI service is unavailable. Make sure Ollama is running.";
        }
      }

      setError(errorMessage);
      setFailedQuestion(trimmedQuestion);

    } finally {
      setLoading(false);
    }
  };


  const handleSuggestion = (suggestion: string) => {
    setQuestion(suggestion);
  };


  return (
    <AppLayout
      title="AI Chat"
      description="Ask questions and explore insights from your documents."
    >
      <div className="flex h-[calc(100vh-150px)] min-h-[550px] overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">

        {/* Conversation sidebar */}
        {sidebarOpen && (
          <aside className="hidden w-72 shrink-0 flex-col border-r border-slate-200 bg-slate-50 sm:flex">
            <div className="border-b border-slate-200 p-4">
              <button
                type="button"
                onClick={handleNewChat}
                disabled={loading}
                className="flex w-full items-center justify-center gap-2 rounded-xl bg-blue-600 px-4 py-3 text-sm font-medium text-white transition hover:bg-blue-700 disabled:opacity-50"
              >
                <Plus size={18} />
                New Chat
              </button>
            </div>

            <div className="flex-1 overflow-y-auto p-4">
              <p className="mb-3 text-xs font-semibold uppercase tracking-wider text-slate-400">
                Recent Conversations
              </p>

              {conversationId ? (
                <div className="rounded-lg bg-blue-50 p-3 text-sm font-medium text-blue-700">
                  <MessageSquare size={16} className="mb-2" />
                  Current conversation
                </div>
              ) : (
                <div className="py-10 text-center">
                  <MessageSquare
                    size={25}
                    className="mx-auto text-slate-300"
                  />
                  <p className="mt-3 text-sm text-slate-500">
                    No conversations yet
                  </p>
                </div>
              )}
            </div>
          </aside>
        )}


        {/* Main chat area */}
        <div className="flex min-w-0 flex-1 flex-col">

          {/* Chat header */}
          <div className="flex items-center justify-between border-b border-slate-200 px-5 py-4">
            <div className="flex items-center gap-3">
              <button
                type="button"
                onClick={() => setSidebarOpen((open) => !open)}
                className="rounded-lg p-2 text-slate-500 transition hover:bg-slate-100 hover:text-slate-800"
                title={sidebarOpen ? "Hide sidebar" : "Show sidebar"}
              >
                {sidebarOpen ? (
                  <PanelLeftClose size={19} />
                ) : (
                  <PanelLeftOpen size={19} />
                )}
              </button>

              <div>
                <h2 className="font-semibold text-slate-900">
                  Document Assistant
                </h2>
                <p className="text-xs text-slate-500">
                  Powered by DocuMind AI
                </p>
              </div>
            </div>

            <div className="flex items-center gap-2 rounded-full bg-emerald-50 px-3 py-1.5">
              <span className="h-2 w-2 rounded-full bg-emerald-500" />
              <span className="text-xs font-medium text-emerald-700">
                Local AI
              </span>
            </div>
          </div>


          {/* Document scope selector */}
          <div className="border-b border-slate-200 bg-slate-50/70 px-5 py-4">
            <div className="mx-auto max-w-3xl space-y-3">

              <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
                <div>
                  <p className="text-sm font-semibold text-slate-800">
                    Search scope
                  </p>
                  <p className="text-xs text-slate-500">
                    Choose which documents the AI should use.
                  </p>
                </div>

                <button
                  type="button"
                  onClick={() => void loadDocuments()}
                  disabled={documentsLoading || loading}
                  className="inline-flex items-center gap-1.5 self-start rounded-lg px-2 py-1.5 text-xs font-medium text-blue-600 transition hover:bg-blue-50 disabled:opacity-50 sm:self-auto"
                >
                  <RefreshCw
                    size={13}
                    className={documentsLoading ? "animate-spin" : ""}
                  />
                  Refresh documents
                </button>
              </div>


              {/* Scope options */}
              <div className="grid grid-cols-1 gap-2 sm:grid-cols-3">
                <button
                  type="button"
                  disabled={loading}
                  onClick={() => {
                    setDocumentScope("all");
                    setError("");
                  }}
                  className={`flex items-center justify-center gap-2 rounded-xl border px-3 py-2.5 text-sm font-medium transition ${
                    documentScope === "all"
                      ? "border-blue-300 bg-blue-50 text-blue-700"
                      : "border-slate-200 bg-white text-slate-600 hover:bg-slate-50"
                  } disabled:opacity-50`}
                >
                  <FilesIcon />
                  All Documents
                  {documentScope === "all" && <Check size={15} />}
                </button>

                <button
                  type="button"
                  disabled={loading}
                  onClick={() => {
                    setDocumentScope("selected");
                    setError("");
                  }}
                  className={`flex items-center justify-center gap-2 rounded-xl border px-3 py-2.5 text-sm font-medium transition ${
                    documentScope === "selected"
                      ? "border-blue-300 bg-blue-50 text-blue-700"
                      : "border-slate-200 bg-white text-slate-600 hover:bg-slate-50"
                  } disabled:opacity-50`}
                >
                  <Check size={15} />
                  Selected Documents
                  {documentScope === "selected" && <Check size={15} />}
                </button>

                <button
                  type="button"
                  disabled={loading}
                  onClick={() => {
                    setDocumentScope("single");
                    setError("");
                  }}
                  className={`flex items-center justify-center gap-2 rounded-xl border px-3 py-2.5 text-sm font-medium transition ${
                    documentScope === "single"
                      ? "border-blue-300 bg-blue-50 text-blue-700"
                      : "border-slate-200 bg-white text-slate-600 hover:bg-slate-50"
                  } disabled:opacity-50`}
                >
                  <FileText size={15} />
                  Single Document
                  {documentScope === "single" && <Check size={15} />}
                </button>
              </div>


              {/* Document loading/error states */}
              {documentsLoading ? (
                <div className="flex items-center gap-2 py-2 text-xs text-slate-500">
                  <LoaderCircle size={14} className="animate-spin" />
                  Loading your documents...
                </div>
              ) : documentsError ? (
                <div className="flex flex-wrap items-center gap-2 text-xs text-red-600">
                  <AlertCircle size={14} />
                  {documentsError}
                  <button
                    type="button"
                    onClick={() => void loadDocuments()}
                    className="font-semibold text-blue-600 hover:underline"
                  >
                    Try again
                  </button>
                </div>
              ) : (
                <>
                  {documentScope === "all" && (
                    <p className="text-xs text-slate-500">
                      The AI will search all your accessible completed documents
                      ({completedDocuments.length} available).
                    </p>
                  )}


                  {/* Multiple document selection */}
                  {documentScope === "selected" && (
                    <div className="rounded-xl border border-slate-200 bg-white p-3">
                      <div className="mb-2 flex items-center justify-between">
                        <p className="text-xs font-semibold text-slate-700">
                          Choose documents
                        </p>
                        <span className="text-xs text-slate-500">
                          {selectedDocumentIds.length} selected
                        </span>
                      </div>

                      {completedDocuments.length === 0 ? (
                        <p className="py-2 text-xs text-slate-500">
                          No completed documents available yet.
                        </p>
                      ) : (
                        <div className="max-h-32 space-y-1 overflow-y-auto">
                          {completedDocuments.map((document) => (
                            <label
                              key={document.id}
                              className="flex cursor-pointer items-center gap-2 rounded-lg px-2 py-2 text-sm text-slate-700 transition hover:bg-slate-50"
                            >
                              <input
                                type="checkbox"
                                checked={selectedDocumentIds.includes(document.id)}
                                disabled={loading}
                                onChange={() =>
                                  toggleDocumentSelection(document.id)
                                }
                                className="h-4 w-4 rounded border-slate-300 text-blue-600 focus:ring-blue-500"
                              />

                              <FileText
                                size={15}
                                className="shrink-0 text-blue-500"
                              />

                              <span className="min-w-0 flex-1 truncate">
                                {document.original_filename}
                              </span>
                            </label>
                          ))}
                        </div>
                      )}
                    </div>
                  )}


                  {/* Single document selection */}
                  {documentScope === "single" && (
                    <div className="space-y-2">
                      <label
                        htmlFor="single-document"
                        className="block text-xs font-medium text-slate-600"
                      >
                        Choose one document
                      </label>

                      <select
                        id="single-document"
                        value={singleDocumentId}
                        disabled={loading || completedDocuments.length === 0}
                        onChange={(event) =>
                          setSingleDocumentId(event.target.value)
                        }
                        className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2.5 text-sm text-slate-700 outline-none focus:border-blue-400 focus:ring-2 focus:ring-blue-100 disabled:opacity-50"
                      >
                        <option value="">
                          Select a document...
                        </option>

                        {completedDocuments.map((document) => (
                          <option
                            key={document.id}
                            value={document.id}
                          >
                            {document.original_filename}
                          </option>
                        ))}
                      </select>

                      {completedDocuments.length === 0 && (
                        <p className="text-xs text-slate-500">
                          No completed documents available yet.
                        </p>
                      )}
                    </div>
                  )}

                  {documents.length > completedDocuments.length && (
                    <p className="text-xs text-amber-700">
                      {documents.length - completedDocuments.length} document(s)
                      are still processing or have failed and cannot be selected.
                    </p>
                  )}
                </>
              )}
            </div>
          </div>


          {/* Messages */}
          <div className="flex-1 overflow-y-auto p-5 sm:p-8">
            {messages.length === 0 ? (
              <div className="flex h-full flex-col items-center justify-center text-center">
                <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-blue-50">
                  <BrainCircuit size={32} className="text-blue-600" />
                </div>

                <h3 className="mt-5 text-2xl font-semibold text-slate-900">
                  How can I help you today?
                </h3>

                <p className="mt-2 max-w-md text-sm leading-6 text-slate-500">
                  Ask questions about your uploaded documents.
                  I'll find relevant information and provide
                  answers with source references.
                </p>

                <div className="mt-8 grid w-full max-w-xl gap-3 sm:grid-cols-2">
                  {[
                    "Summarize my document",
                    "Explain the key findings",
                    "What are the important topics?",
                    "Find specific information",
                  ].map((suggestion) => (
                    <button
                      key={suggestion}
                      type="button"
                      onClick={() => handleSuggestion(suggestion)}
                      className="flex items-center gap-3 rounded-xl border border-slate-200 bg-white p-4 text-left text-sm text-slate-700 transition hover:border-blue-300 hover:bg-blue-50"
                    >
                      <Sparkles
                        size={17}
                        className="shrink-0 text-blue-500"
                      />
                      {suggestion}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              <div className="mx-auto max-w-3xl space-y-6">
                {messages.map((message) => (
                  <div
                    key={message.id}
                    className={`flex gap-3 ${
                      message.role === "user" ? "flex-row-reverse" : ""
                    }`}
                  >
                    <div
                      className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-full ${
                        message.role === "user"
                          ? "bg-blue-100 text-blue-700"
                          : "bg-slate-100 text-slate-700"
                      }`}
                    >
                      {message.role === "user" ? (
                        <User size={18} />
                      ) : (
                        <BrainCircuit size={18} />
                      )}
                    </div>

                    <div className="max-w-[85%] min-w-0">
                      <div
                        className={`rounded-2xl px-4 py-3 text-sm leading-7 whitespace-pre-wrap ${
                          message.role === "user"
                            ? "bg-blue-600 text-white"
                            : "border border-slate-200 bg-slate-50 text-slate-800"
                        }`}
                      >
                        {message.content}
                      </div>

                      {/* Source citations */}
                      {message.role === "assistant" &&
                        message.sources &&
                        message.sources.length > 0 && (
                          <div className="mt-3 space-y-2">
                            <p className="text-xs font-semibold text-slate-500">
                              Sources ({message.sources.length})
                            </p>

                            {message.sources.map((source, index) => (
                              <div
                                key={`${source.document_id}-${source.chunk_index}-${index}`}
                                className="flex items-start gap-3 rounded-xl border border-slate-200 bg-white p-3"
                              >
                                <FileText
                                  size={18}
                                  className="mt-0.5 shrink-0 text-blue-600"
                                />

                                <div className="min-w-0 flex-1">
                                  <p className="truncate text-sm font-medium text-slate-800">
                                    {source.document_name}
                                  </p>

                                  <p className="mt-1 text-xs text-slate-500">
                                    {source.page_number !== null
                                      ? `Page ${source.page_number}`
                                      : "Page information unavailable"}
                                    {" · "}
                                    Chunk {source.chunk_index}
                                  </p>

                                  <p className="mt-1 text-xs text-slate-400">
                                    Relevance:{" "}
                                    {(source.similarity_score * 100).toFixed(1)}%
                                  </p>
                                </div>
                              </div>
                            ))}
                          </div>
                        )}
                    </div>
                  </div>
                ))}

                {/* AI loading indicator */}
                {loading && (
                  <div className="flex items-center gap-3">
                    <div className="flex h-9 w-9 items-center justify-center rounded-full bg-slate-100">
                      <BrainCircuit size={18} className="text-slate-700" />
                    </div>

                    <div className="flex items-center gap-2 rounded-2xl border border-slate-200 bg-slate-50 px-4 py-3 text-sm text-slate-500">
                      <LoaderCircle size={16} className="animate-spin" />
                      Analyzing your documents...
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>


          {/* Error message and retry */}
          {error && (
            <div className="mx-auto flex w-full max-w-3xl items-start gap-2 px-5 pb-3 text-sm text-red-600">
              <AlertCircle size={17} className="mt-0.5 shrink-0" />

              <div className="flex-1">
                <p>{error}</p>

                {failedQuestion && (
                  <button
                    type="button"
                    onClick={() => void handleSend(failedQuestion)}
                    disabled={loading}
                    className="mt-2 inline-flex items-center gap-1.5 font-medium text-blue-600 hover:text-blue-700 disabled:opacity-50"
                  >
                    <RefreshCw size={14} />
                    Retry question
                  </button>
                )}
              </div>
            </div>
          )}


          {/* Question input */}
          <div className="border-t border-slate-200 bg-white p-4 sm:p-5">
            <div className="mx-auto max-w-3xl">
              <div className="flex items-end gap-3 rounded-2xl border border-slate-200 bg-white p-2 shadow-sm transition focus-within:border-blue-400 focus-within:ring-2 focus-within:ring-blue-100">
                <textarea
                  value={question}
                  onChange={(event) => setQuestion(event.target.value)}
                  onKeyDown={(event) => {
                    if (event.key === "Enter" && !event.shiftKey) {
                      event.preventDefault();
                      void handleSend();
                    }
                  }}
                  placeholder="Ask a question about your documents..."
                  rows={2}
                  maxLength={2000}
                  disabled={loading}
                  className="max-h-32 min-h-[48px] flex-1 resize-none bg-transparent px-3 py-3 text-sm text-slate-700 outline-none placeholder:text-slate-400 disabled:opacity-50"
                />

                <button
                  type="button"
                  onClick={() => void handleSend()}
                  disabled={!question.trim() || loading}
                  className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-blue-600 text-white transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-40"
                  title="Send message"
                >
                  {loading ? (
                    <LoaderCircle size={18} className="animate-spin" />
                  ) : (
                    <Send size={18} />
                  )}
                </button>
              </div>

              <p className="mt-2 text-center text-xs text-slate-400">
                DocuMind AI can make mistakes. Verify important
                information against your sources.
              </p>
            </div>
          </div>
        </div>
      </div>
    </AppLayout>
  );
}


// Small icon component for the All Documents selector.
function FilesIcon() {
  return <FileText size={15} />;
}

export default ChatPage;