
import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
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
  FolderKanban,
  Trash2,
} from "lucide-react";
import axios from "axios";

import AppLayout from "../../components/layout/AppLayout";
import FileTypeIcon from "../../components/common/FileTypeIcon";

import {
  askQuestion,
  listConversations,
  getConversationHistory,
  deleteConversation,
  type ChatSource,
  type ConversationListItem,
  type ChatMessage as StoredChatMessage,
} from "../../services/api/chatService";

import {
  getAllDocuments,
  type DocumentItem,
} from "../../services/api/documentService";

import {
  getCollections,
  type Collection,
} from "../../services/api/collectionService";

interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  sources?: ChatSource[];
}

type DocumentScope = "all" | "selected" | "single" | "collection";

/**
 * Normalize Markdown returned with escaped punctuation.
 */
function normalizeMarkdown(content: string): string {
  let normalized = content;

  for (let i = 0; i < 3; i++) {
    normalized = normalized.replace(
      /\\([\\`*_{}\[\]()#+\-.!>|])/g,
      "$1"
    );
  }

  normalized = normalized.replace(/\r\n?/g, "\n");

  normalized = normalized.replace(
    /(\|[^|\n]+(?:\|[^|\n]+)+\|?)\s+(\|[-:\s|]+\|)\s+(\|[^|\n]+(?:\|[^|\n]+)+\|?)/g,
    "$1\n$2\n$3"
  );

  normalized = normalized.replace(
    /^[ \t]+(?=#{1,6}\s)/gm,
    ""
  );

  return normalized.trim();
}

/**
 * Clean Markdown formatting for compact conversation previews.
 * The complete original message remains unchanged in storage.
 */
function cleanConversationPreview(content: string): string {
  return normalizeMarkdown(content)
    .replace(/^#{1,6}\s+/gm, "")
    .replace(/\*\*(.*?)\*\*/g, "$1")
    .replace(/__(.*?)__/g, "$1")
    .replace(/\*(.*?)\*/g, "$1")
    .replace(/_(.*?)_/g, "$1")
    .replace(/~~(.*?)~~/g, "$1")
    .replace(/`{1,3}([^`]+)`{1,3}/g, "$1")
    .replace(/^\s*[-*+]\s+/gm, "")
    .replace(/^\s*\d+\.\s+/gm, "")
    .replace(/\n+/g, " ")
    .replace(/\s+/g, " ")
    .trim();
}

/**
 * Render assistant responses with GitHub-flavoured Markdown.
 */
function AssistantMarkdown({ content }: { content: string }) {
  const normalizedContent = normalizeMarkdown(content);

  return (
    <div className="assistant-markdown min-w-0 break-words text-sm leading-7 text-slate-700 [&>*:first-child]:mt-0">
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        components={{
          h1: ({ children }) => (
            <h1 className="mb-3 mt-5 text-xl font-bold tracking-tight text-slate-900 first:mt-0">
              {children}
            </h1>
          ),

          h2: ({ children }) => (
            <h2 className="mb-2 mt-5 border-b border-slate-200 pb-2 text-lg font-bold text-slate-900 first:mt-0">
              {children}
            </h2>
          ),

          h3: ({ children }) => (
            <h3 className="mb-2 mt-4 text-base font-bold text-slate-800">
              {children}
            </h3>
          ),

          h4: ({ children }) => (
            <h4 className="mb-2 mt-3 text-sm font-bold text-slate-800">
              {children}
            </h4>
          ),

          p: ({ children }) => (
            <p className="mb-3 last:mb-0">
              {children}
            </p>
          ),

          strong: ({ children }) => (
            <strong className="font-bold text-slate-900">
              {children}
            </strong>
          ),

          em: ({ children }) => (
            <em className="italic text-slate-700">
              {children}
            </em>
          ),

          ul: ({ children }) => (
            <ul className="mb-3 ml-5 list-disc space-y-1.5">
              {children}
            </ul>
          ),

          ol: ({ children }) => (
            <ol className="mb-3 ml-5 list-decimal space-y-1.5">
              {children}
            </ol>
          ),

          li: ({ children }) => (
            <li className="pl-1">
              {children}
            </li>
          ),

          blockquote: ({ children }) => (
            <blockquote className="my-3 border-l-4 border-blue-400 bg-blue-50/70 py-2 pl-4 pr-3 text-slate-600">
              {children}
            </blockquote>
          ),

          a: ({ href, children }) => (
            <a
              href={href}
              target="_blank"
              rel="noopener noreferrer"
              className="font-medium text-blue-600 underline decoration-blue-300 underline-offset-2 transition hover:text-blue-800"
            >
              {children}
            </a>
          ),

          hr: () => (
            <hr className="my-5 border-slate-200" />
          ),

          table: ({ children }) => (
            <div className="my-4 w-full overflow-x-auto rounded-xl border border-slate-200">
              <table className="w-full border-collapse text-left text-sm">
                {children}
              </table>
            </div>
          ),

          thead: ({ children }) => (
            <thead className="bg-slate-100 text-slate-800">
              {children}
            </thead>
          ),

          tbody: ({ children }) => (
            <tbody className="divide-y divide-slate-100">
              {children}
            </tbody>
          ),

          tr: ({ children }) => (
            <tr className="transition hover:bg-slate-50">
              {children}
            </tr>
          ),

          th: ({ children }) => (
            <th className="border-b border-slate-200 px-3 py-2.5 font-semibold">
              {children}
            </th>
          ),

          td: ({ children }) => (
            <td className="px-3 py-2.5 align-top text-slate-700">
              {children}
            </td>
          ),

          code: ({ className, children }) => (
            <code
              className={`rounded-md bg-slate-200/80 px-1.5 py-0.5 font-mono text-[0.85em] text-blue-800 ${
                className || ""
              }`}
            >
              {children}
            </code>
          ),

          pre: ({ children }) => (
            <pre className="my-4 overflow-x-auto rounded-xl border border-slate-700 bg-slate-900 p-4 text-sm leading-6 text-slate-100">
              {children}
            </pre>
          ),
        }}
      >
        {normalizedContent}
      </ReactMarkdown>
    </div>
  );
}

function ChatPage() {
  const navigate = useNavigate();

  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [question, setQuestion] = useState("");
  const [conversationId, setConversationId] = useState<string | null>(null);

  const [conversations, setConversations] = useState<ConversationListItem[]>([]);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [historyError, setHistoryError] = useState("");
  const [deletingConversationId, setDeletingConversationId] = useState<string | null>(null);

  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [loading, setLoading] = useState(false);

  const [error, setError] = useState("");
  const [failedQuestion, setFailedQuestion] = useState("");

  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [documentsLoading, setDocumentsLoading] = useState(true);
  const [documentsError, setDocumentsError] = useState("");

  const [documentScope, setDocumentScope] =
    useState<DocumentScope>("all");

  const [scopeExpanded, setScopeExpanded] = useState(false);

  const [selectedDocumentIds, setSelectedDocumentIds] =
    useState<string[]>([]);

  const [singleDocumentId, setSingleDocumentId] = useState("");

  const [collections, setCollections] = useState<Collection[]>([]);
  const [collectionsLoading, setCollectionsLoading] = useState(true);
  const [collectionsError, setCollectionsError] = useState("");
  const [selectedCollectionId, setSelectedCollectionId] = useState("");

  const loadConversations = useCallback(async () => {
    try {
      setHistoryError("");

      const result = await listConversations();
      setConversations(result.conversations);
    } catch (err) {
      console.error("Failed to load conversation history:", err);
      setHistoryError("Unable to load conversation history.");
    }
  }, []);

  useEffect(() => {
    void loadConversations();
  }, [loadConversations]);

  const loadDocuments = useCallback(async () => {
    try {
      setDocumentsLoading(true);
      setDocumentsError("");

      const result = await getAllDocuments();

      setDocuments(result);

      const completedIds = new Set(
        result
          .filter(
            (document) =>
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

  const loadCollections = useCallback(async () => {
    try {
      setCollectionsLoading(true);
      setCollectionsError("");

      const result = await getCollections();
      setCollections(result);

      setSelectedCollectionId((previous) =>
        result.some((collection) => collection.id === previous)
          ? previous
          : ""
      );
    } catch (err) {
      console.error("Failed to load collections:", err);
      setCollectionsError(
        "Unable to load your collections. Please try again."
      );
    } finally {
      setCollectionsLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadCollections();
  }, [loadCollections]);

  const completedDocuments = documents.filter(
    (document) =>
      document.processing_status.toLowerCase() === "completed"
  );

  const handleNewChat = () => {
    if (loading || historyLoading) return;

    setMessages([]);
    setQuestion("");
    setConversationId(null);
    setError("");
    setFailedQuestion("");
    setHistoryError("");
  };

  const handleSelectConversation = async (id: string) => {
    if (loading || historyLoading || id === conversationId) return;

    try {
      setHistoryLoading(true);
      setHistoryError("");
      setError("");
      setFailedQuestion("");

      const history = await getConversationHistory(id);

      const restoredMessages: ChatMessage[] = history.messages.map(
        (message: StoredChatMessage) => ({
          id: String(message.id),
          role: message.role,
          content: message.content,
        })
      );

      setMessages(restoredMessages);
      setConversationId(history.conversation_id);
      setQuestion("");
    } catch (err) {
      console.error("Failed to restore conversation:", err);
      setHistoryError(
        "Unable to open this conversation. Please try again."
      );
    } finally {
      setHistoryLoading(false);
    }
  };

  const handleDeleteConversation = async (id: string) => {
    if (loading || historyLoading || deletingConversationId !== null) {
      return;
    }

    const confirmed = window.confirm(
      "Delete this conversation permanently? All its messages will also be deleted."
    );

    if (!confirmed) return;

    setDeletingConversationId(id);
    setHistoryError("");

    try {
      await deleteConversation(id);

      setConversations((previous) =>
        previous.filter(
          (conversation) => conversation.conversation_id !== id
        )
      );

      if (conversationId === id) {
        setMessages([]);
        setQuestion("");
        setConversationId(null);
        setError("");
        setFailedQuestion("");
      }
    } catch (err) {
      console.error("Failed to delete conversation:", err);
      setHistoryError(
        "Unable to delete this conversation. Please try again."
      );
    } finally {
      setDeletingConversationId(null);
    }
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

    if (!trimmedQuestion || loading || historyLoading) return;

    if (
      documentScope === "selected" &&
      selectedDocumentIds.length === 0
    ) {
      setError("Please select at least one completed document.");
      return;
    }

    if (documentScope === "single" && !singleDocumentId) {
      setError("Please select a document before asking your question.");
      return;
    }

    if (
      documentScope === "collection" &&
      !selectedCollectionId
    ) {
      setError("Please select a collection before asking your question.");
      return;
    }

    const documentIds =
      documentScope === "all"
        ? undefined
        : documentScope === "selected"
          ? selectedDocumentIds
          : documentScope === "single"
            ? [singleDocumentId]
            : undefined;

    const collectionId =
      documentScope === "collection"
        ? selectedCollectionId
        : undefined;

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
        collection_id: collectionId,
      });

      setConversationId(response.conversation_id);

      const assistantMessage: ChatMessage = {
        id: crypto.randomUUID(),
        role: "assistant",
        content: response.answer,
        sources: response.sources,
      };

      setMessages((previous) => [...previous, assistantMessage]);

      void loadConversations();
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
            "Cannot connect to the DocuMind AI backend. Please try again shortly.";
        } else if (err.response.status === 401) {
          errorMessage =
            "Your session has expired. Please log in again.";
        } else if (err.response.status === 503) {
          errorMessage =
            "The AI service is temporarily unavailable. Please try again shortly.";
        }
      }

      setError(errorMessage);
      setFailedQuestion(trimmedQuestion);

      void loadConversations();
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
      <div className="chat-workspace flex h-[calc(100dvh-140px)] min-h-[560px] overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-xl shadow-slate-200/50">

        {/* Conversation sidebar */}
        {sidebarOpen && (
          <aside className="chat-history-sidebar hidden w-72 shrink-0 flex-col border-r border-slate-200/80 bg-slate-50/80 sm:flex">
            <div className="border-b border-slate-200/80 p-4">
              <button
                type="button"
                onClick={handleNewChat}
                disabled={loading || historyLoading}
                className="premium-primary-button flex w-full items-center justify-center gap-2 rounded-xl px-4 py-3 text-sm font-semibold text-white disabled:opacity-50"
              >
                <Plus size={18} />
                New Chat
              </button>
            </div>

            <div className="chat-history-list min-h-0 flex-1 overflow-y-auto p-3">
              <div className="mb-3 flex items-center justify-between px-1">
                <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                  Recent Conversations
                </p>

                <button
                  type="button"
                  onClick={() => void loadConversations()}
                  disabled={historyLoading}
                  title="Refresh conversations"
                  className="rounded-lg p-1.5 text-slate-400 transition hover:bg-slate-200 hover:text-slate-700 disabled:opacity-50"
                >
                  <RefreshCw
                    size={14}
                    className={historyLoading ? "animate-spin" : ""}
                  />
                </button>
              </div>

              {historyError && (
                <div className="mb-3 rounded-lg bg-red-50 p-2.5 text-xs text-red-600">
                  {historyError}
                  <button
                    type="button"
                    onClick={() => void loadConversations()}
                    className="ml-1 font-semibold underline"
                  >
                    Retry
                  </button>
                </div>
              )}

              {historyLoading ? (
                <div className="flex items-center justify-center gap-2 py-8 text-xs text-slate-500">
                  <LoaderCircle size={15} className="animate-spin" />
                  Loading conversation...
                </div>
              ) : conversations.length === 0 ? (
                <div className="py-10 text-center">
                  <MessageSquare
                    size={25}
                    className="mx-auto text-slate-300"
                  />
                  <p className="mt-3 text-sm text-slate-500">
                    No previous conversations
                  </p>
                  <p className="mt-1 text-xs text-slate-400">
                    Start a new chat to begin.
                  </p>
                </div>
              ) : (
                <div className="space-y-1">
                  {conversations.map((conversation) => {
                    const isActive =
                      conversation.conversation_id === conversationId;

                    const isDeleting =
                      deletingConversationId === conversation.conversation_id;

                    const preview = cleanConversationPreview(
                      conversation.preview || "No messages"
                    );

                    return (
                      <div
                        key={conversation.conversation_id}
                        className={`chat-history-item flex items-center gap-1 rounded-xl p-2 transition ${
                          isActive
                            ? "border border-blue-200 bg-blue-50"
                            : "border border-transparent hover:bg-white hover:shadow-sm"
                        }`}
                      >
                        <button
                          type="button"
                          disabled={
                            loading ||
                            historyLoading ||
                            deletingConversationId !== null
                          }
                          onClick={() =>
                            void handleSelectConversation(
                              conversation.conversation_id
                            )
                          }
                          className="min-w-0 flex-1 rounded-lg p-1 text-left disabled:cursor-not-allowed disabled:opacity-60"
                        >
                          <div className="flex items-start gap-2.5">
                            <MessageSquare
                              size={16}
                              className={`mt-0.5 shrink-0 ${
                                isActive
                                  ? "text-blue-600"
                                  : "text-slate-400"
                              }`}
                            />

                            <div className="min-w-0 flex-1">
                              <p
                                className={`truncate text-sm font-medium ${
                                  isActive
                                    ? "text-blue-700"
                                    : "text-slate-700"
                                }`}
                              >
                                {conversation.title || "New conversation"}
                              </p>

                              {/* Clean Markdown preview */}
                              <p
                                className="mt-1 truncate text-xs text-slate-500"
                                title={preview}
                              >
                                {preview || "No messages"}
                              </p>

                              <p className="mt-2 text-[10px] text-slate-400">
                                {conversation.message_count} messages
                              </p>
                            </div>
                          </div>
                        </button>

                        <button
                          type="button"
                          disabled={
                            loading ||
                            historyLoading ||
                            deletingConversationId !== null
                          }
                          onClick={() =>
                            void handleDeleteConversation(
                              conversation.conversation_id
                            )
                          }
                          title="Delete conversation"
                          aria-label={`Delete conversation: ${conversation.title}`}
                          className="shrink-0 rounded-lg p-2 text-slate-400 transition hover:bg-red-50 hover:text-red-600 disabled:cursor-not-allowed disabled:opacity-40"
                        >
                          {isDeleting ? (
                            <LoaderCircle size={16} className="animate-spin" />
                          ) : (
                            <Trash2 size={16} />
                          )}
                        </button>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          </aside>
        )}

        {/* Main chat area */}
        <div className="flex min-w-0 flex-1 flex-col">

          {/* Chat header */}
          <div className="chat-topbar flex flex-wrap items-center justify-between gap-3 border-b border-slate-200/80 px-4 py-4 sm:px-5">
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
                AI Assistant
              </span>
            </div>
          </div>

          {/* Document scope selector */}
          <div className="chat-scope-panel border-b border-slate-200/80 bg-slate-50/70 px-4 py-3 sm:px-5">
            <div className="mx-auto max-w-4xl space-y-2.5">
              <div className="flex items-center justify-between gap-3">
                <button
                  type="button"
                  onClick={() =>
                    setScopeExpanded((previous) => !previous)
                  }
                  aria-expanded={scopeExpanded}
                  className="flex min-w-0 flex-1 items-center gap-3 rounded-lg py-1 text-left"
                >
                  <div className="min-w-0">
                    <p className="text-sm font-semibold text-slate-800">
                      Search scope
                    </p>
                    <p className="truncate text-xs text-slate-500">
                      {documentScope === "all"
                        ? `All documents · ${completedDocuments.length} available`
                        : documentScope === "selected"
                          ? `${selectedDocumentIds.length} documents selected`
                          : documentScope === "single"
                            ? completedDocuments.find(
                                (document) => document.id === singleDocumentId
                              )?.original_filename || "Choose one document"
                            : collections.find(
                                (collection) =>
                                  collection.id === selectedCollectionId
                              )?.name || "Choose a collection"}
                    </p>
                  </div>

                  <span className="shrink-0 text-xs font-medium text-blue-600">
                    {scopeExpanded ? "Hide options ↑" : "Change scope ↓"}
                  </span>
                </button>

                <button
                  type="button"
                  onClick={() => void loadDocuments()}
                  disabled={documentsLoading || loading}
                  title="Refresh documents"
                  aria-label="Refresh documents"
                  className="shrink-0 rounded-lg p-2 text-slate-500 transition hover:bg-white hover:text-blue-600 disabled:opacity-50"
                >
                  <RefreshCw
                    size={15}
                    className={documentsLoading ? "animate-spin" : ""}
                  />
                </button>
              </div>

              {scopeExpanded && (
                <>
                  <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 xl:grid-cols-4">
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

                    <button
                      type="button"
                      disabled={loading}
                      onClick={() => {
                        setDocumentScope("collection");
                        setError("");
                      }}
                      className={`flex items-center justify-center gap-2 rounded-xl border px-3 py-2.5 text-sm font-medium transition ${
                        documentScope === "collection"
                          ? "border-blue-300 bg-blue-50 text-blue-700"
                          : "border-slate-200 bg-white text-slate-600 hover:bg-slate-50"
                      } disabled:opacity-50`}
                    >
                      <FolderKanban size={15} />
                      Collection
                      {documentScope === "collection" && <Check size={15} />}
                    </button>
                  </div>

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

                                  <FileTypeIcon
                                    fileType={document.file_type}
                                    filename={document.original_filename}
                                    size={15}
                                    className="!h-8 !w-7 !rounded-lg"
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
                            <option value="">Select a document...</option>

                            {completedDocuments.map((document) => (
                              <option key={document.id} value={document.id}>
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

                      {/* Collection selection */}
                      {documentScope === "collection" && (
                        <div className="space-y-2 rounded-xl border border-slate-200 bg-white p-3">
                          <div className="flex items-center justify-between">
                            <label
                              htmlFor="chat-collection"
                              className="text-xs font-semibold text-slate-700"
                            >
                              Choose a collection
                            </label>

                            <button
                              type="button"
                              onClick={() => void loadCollections()}
                              disabled={collectionsLoading || loading}
                              className="text-xs font-medium text-blue-600 hover:underline disabled:opacity-50"
                            >
                              Refresh collections
                            </button>
                          </div>

                          {collectionsLoading ? (
                            <div className="flex items-center gap-2 py-2 text-xs text-slate-500">
                              <LoaderCircle size={14} className="animate-spin" />
                              Loading collections...
                            </div>
                          ) : collectionsError ? (
                            <div className="flex flex-wrap items-center gap-2 text-xs text-red-600">
                              <AlertCircle size={14} />
                              {collectionsError}
                              <button
                                type="button"
                                onClick={() => void loadCollections()}
                                className="font-semibold text-blue-600 hover:underline"
                              >
                                Try again
                              </button>
                            </div>
                          ) : collections.length === 0 ? (
                            <p className="py-2 text-xs text-slate-500">
                              You haven't created any collections yet. Create one from the Collections page first.
                            </p>
                          ) : (
                            <>
                              <select
                                id="chat-collection"
                                value={selectedCollectionId}
                                disabled={loading}
                                onChange={(event) =>
                                  setSelectedCollectionId(event.target.value)
                                }
                                className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2.5 text-sm text-slate-700 outline-none focus:border-blue-400 focus:ring-2 focus:ring-blue-100 disabled:opacity-50"
                              >
                                <option value="">Select a collection...</option>
                                {collections.map((collection) => (
                                  <option
                                    key={collection.id}
                                    value={collection.id}
                                    disabled={collection.document_count === 0}
                                  >
                                    {collection.name} ({collection.document_count} documents)
                                  </option>
                                ))}
                              </select>

                              {selectedCollectionId && (
                                <p className="text-xs text-slate-500">
                                  {collections.find(
                                    (collection) =>
                                      collection.id === selectedCollectionId
                                  )?.description ||
                                    "The AI will search documents in this collection."}
                                </p>
                              )}

                              {collections.every(
                                (collection) => collection.document_count === 0
                              ) && (
                                <p className="text-xs text-amber-700">
                                  Add documents to a collection before starting a collection chat.
                                </p>
                              )}
                            </>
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
                </>
              )}
            </div>
          </div>

          {/* Messages */}
          <div className="chat-messages min-h-0 flex-1 overflow-y-auto p-4 sm:p-6">
            {historyLoading ? (
              <div className="flex h-full items-center justify-center gap-2 text-sm text-slate-500">
                <LoaderCircle size={18} className="animate-spin" />
                Restoring conversation...
              </div>
            ) : messages.length === 0 ? (
              <div className="flex h-full flex-col items-center justify-center text-center">
                <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-blue-50">
                  <BrainCircuit size={32} className="text-blue-600" />
                </div>

                <h3 className="mt-3 text-xl font-semibold text-slate-900">
                  How can I help you today?
                </h3>

                <p className="mt-1 max-w-md text-sm leading-5 text-slate-500">
                  Ask questions about your uploaded documents.
                  I'll find relevant information and provide
                  answers with source references.
                </p>

                <div className="mt-5 grid w-full max-w-xl gap-2 sm:grid-cols-2">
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
                      className="flex items-center gap-2 rounded-xl border border-slate-200 bg-white p-3 text-left text-sm text-slate-700 transition hover:border-blue-300 hover:bg-blue-50"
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
              <div className="mx-auto max-w-4xl space-y-7">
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

                    <div className="max-w-[88%] min-w-0">
                      <div
                        className={`rounded-2xl px-4 py-3 ${
                          message.role === "user"
                            ? "whitespace-pre-wrap bg-blue-600 text-sm leading-7 text-white"
                            : "border border-slate-200 bg-slate-50 px-5 py-4 shadow-sm"
                        }`}
                      >
                        {message.role === "user" ? (
                          message.content
                        ) : (
                          <AssistantMarkdown content={message.content} />
                        )}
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
                              <button
                                type="button"
                                key={`${source.document_id}-${source.chunk_index}-${index}`}
                                onClick={() =>
                                  navigate(
                                    `/source-explorer?document_id=${encodeURIComponent(source.document_id)}&chunk_index=${source.chunk_index}`
                                  )
                                }
                                className="group flex w-full items-start gap-3 rounded-2xl border border-slate-200/90 bg-white p-4 text-left shadow-sm transition duration-200 hover:-translate-y-0.5 hover:border-blue-300 hover:shadow-md"
                              >
                                <div className="shrink-0">
                                  <FileTypeIcon
                                    filename={source.document_name}
                                    size={19}
                                    className="!h-10 !w-10 !rounded-xl"
                                  />
                                </div>

                                <div className="min-w-0 flex-1">
                                  <div className="flex flex-wrap items-center justify-between gap-2">
                                    <p className="min-w-0 truncate text-sm font-semibold text-slate-800">
                                      {source.document_name}
                                    </p>

                                    <span className="rounded-full bg-emerald-50 px-2.5 py-1 text-[11px] font-semibold text-emerald-700">
                                      {(source.similarity_score * 100).toFixed(1)}% match
                                    </span>
                                  </div>

                                  <p className="mt-1.5 text-xs text-slate-500">
                                    {source.page_number !== null
                                      ? `Page ${source.page_number}`
                                      : "Page information unavailable"}
                                  </p>

                                  <div className="mt-3 h-1.5 overflow-hidden rounded-full bg-slate-100">
                                    <div
                                      className="h-full rounded-full bg-blue-500"
                                      style={{
                                        width: `${Math.min(100, Math.max(0, source.similarity_score * 100))}%`,
                                      }}
                                    />
                                  </div>

                                  <div className="mt-3 flex items-center justify-between">
                                    <span className="text-xs font-semibold text-blue-600 group-hover:text-blue-700">
                                      Open source passage →
                                    </span>
                                    <span className="text-blue-500 transition-transform group-hover:translate-x-1">
                                      →
                                    </span>
                                  </div>
                                </div>
                              </button>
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
          <div className="chat-composer-area border-t border-slate-200/80 bg-white p-4 sm:p-5">
            <div className="mx-auto max-w-3xl">
              <div className="chat-composer flex items-end gap-3 rounded-2xl border border-slate-200 bg-white p-2 shadow-sm transition focus-within:border-blue-400 focus-within:ring-4 focus-within:ring-blue-100/70">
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
                  disabled={loading || historyLoading}
                  className="max-h-32 min-h-[48px] flex-1 resize-none bg-transparent px-3 py-3 text-sm text-slate-700 outline-none placeholder:text-slate-400 disabled:opacity-50"
                />

                <button
                  type="button"
                  onClick={() => void handleSend()}
                  disabled={!question.trim() || loading || historyLoading}
                  className="premium-send-button flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-blue-600 text-white transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-40"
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

function FilesIcon() {
  return <FileText size={15} />;
}

export default ChatPage;
