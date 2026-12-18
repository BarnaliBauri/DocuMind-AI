import { useCallback, useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  FolderOpen, Plus, Search, Edit3, Trash2, FileText,
  Send, LoaderCircle, X, ArrowLeft,
  BrainCircuit, User, Sparkles, RefreshCw, AlertCircle,
  BookOpen, CheckCircle2
} from "lucide-react";

import AppLayout from "../../components/layout/AppLayout";
import {
  getCollections,
  createCollection,
  updateCollection,
  deleteCollection,
  getCollectionDocuments,
  addDocumentToCollection,
  removeDocumentFromCollection,
  type Collection,
  type CollectionDocument,
} from "../../services/api/collectionService";
import {
  getAllDocuments,
  type DocumentItem,
} from "../../services/api/documentService";
import { askQuestion, type ChatSource } from "../../services/api/chatService";

interface Message {
  id: string;
  role: "user" | "assistant";
  content: string;
  sources?: ChatSource[];
}

function CollectionsPage() {
  const navigate = useNavigate();

  const [collections, setCollections] = useState<Collection[]>([]);
  const [allDocuments, setAllDocuments] = useState<DocumentItem[]>([]);
  const [activeCollection, setActiveCollection] = useState<Collection | null>(null);
  const [collectionDocuments, setCollectionDocuments] = useState<CollectionDocument[]>([]);
  const [collectionMemberDocuments, setCollectionMemberDocuments] = useState<CollectionDocument[]>([]);

  const [loading, setLoading] = useState(true);
  const [detailLoading, setDetailLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const [modalOpen, setModalOpen] = useState(false);
  const [editingCollection, setEditingCollection] = useState<Collection | null>(null);
  const [collectionName, setCollectionName] = useState("");
  const [collectionDescription, setCollectionDescription] = useState("");

  const [documentSearch, setDocumentSearch] = useState("");
  const [availableDocumentId, setAvailableDocumentId] = useState("");

  const [messages, setMessages] = useState<Message[]>([]);
  const [question, setQuestion] = useState("");
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [chatLoading, setChatLoading] = useState(false);
  const [chatError, setChatError] = useState("");

  const loadCollections = useCallback(async () => {
    try {
      setLoading(true);
      setError("");
      const [collectionResult, documentResult] = await Promise.all([
        getCollections(),
        getAllDocuments(),
      ]);
      setCollections(collectionResult);
      setAllDocuments(documentResult);
    } catch (err) {
      console.error("Failed to load collections:", err);
      setError("Unable to load your collections. Please try again.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadCollections();
  }, [loadCollections]);

  const loadCollectionDetails = useCallback(async (
    collection: Collection,
    search = ""
  ) => {
    try {
      setDetailLoading(true);
      setError("");
      const members = await getCollectionDocuments(collection.id);
      const visibleDocuments = search
        ? await getCollectionDocuments(collection.id, search)
        : members;

      setCollectionMemberDocuments(members);
      setCollectionDocuments(visibleDocuments);
    } catch (err) {
      console.error("Failed to load collection documents:", err);
      setError("Unable to load documents in this collection.");
    } finally {
      setDetailLoading(false);
    }
  }, []);

  const openCollection = async (collection: Collection) => {
    setActiveCollection(collection);
    setMessages([]);
    setQuestion("");
    setConversationId(null);
    setChatError("");
    setDocumentSearch("");
    setAvailableDocumentId("");
    await loadCollectionDetails(collection);
  };

  const returnToCollections = () => {
    setActiveCollection(null);
    setCollectionDocuments([]);
    setCollectionMemberDocuments([]);
    setMessages([]);
    setQuestion("");
    setConversationId(null);
    setError("");
    setSuccess("");
    void loadCollections();
  };

  const openCreateModal = () => {
    setEditingCollection(null);
    setCollectionName("");
    setCollectionDescription("");
    setModalOpen(true);
  };

  const openEditModal = (collection: Collection) => {
    setEditingCollection(collection);
    setCollectionName(collection.name);
    setCollectionDescription(collection.description);
    setModalOpen(true);
  };

  const handleSaveCollection = async () => {
    const name = collectionName.trim();
    if (!name) {
      setError("Please enter a collection name.");
      return;
    }

    try {
      setSaving(true);
      setError("");

      if (editingCollection) {
        await updateCollection(editingCollection.id, {
          name,
          description: collectionDescription.trim(),
        });

        setActiveCollection((current) =>
          current?.id === editingCollection.id
            ? {
                ...current,
                name,
                description: collectionDescription.trim(),
              }
            : current
        );
      } else {
        await createCollection({
          name,
          description: collectionDescription.trim(),
        });
      }

      setModalOpen(false);
      setSuccess(editingCollection ? "Collection updated." : "Collection created.");
      await loadCollections();
    } catch (err: any) {
      console.error("Failed to save collection:", err);
      setError(
        err?.response?.data?.detail ||
        "Unable to save the collection. Check whether its name is already in use."
      );
    } finally {
      setSaving(false);
    }
  };

  const handleDeleteCollection = async (collection: Collection) => {
    if (!window.confirm(`Delete "${collection.name}"? Its documents will remain in your workspace.`)) {
      return;
    }

    try {
      setError("");
      await deleteCollection(collection.id);
      if (activeCollection?.id === collection.id) {
        setActiveCollection(null);
        setCollectionDocuments([]);
        setCollectionMemberDocuments([]);
      }
      setSuccess("Collection deleted. Your original documents were kept.");
      await loadCollections();
    } catch (err) {
      console.error("Failed to delete collection:", err);
      setError("Unable to delete this collection.");
    }
  };

  const handleAddDocument = async () => {
    if (!activeCollection || !availableDocumentId) return;

    try {
      setSaving(true);
      setError("");
      await addDocumentToCollection(activeCollection.id, availableDocumentId);
      setAvailableDocumentId("");
      await loadCollectionDetails(activeCollection, documentSearch);
      await loadCollections();
      setSuccess("Document added to collection.");
    } catch (err: any) {
      console.error("Failed to add document:", err);
      setError(err?.response?.data?.detail || "Unable to add this document.");
    } finally {
      setSaving(false);
    }
  };

  const handleRemoveDocument = async (documentId: string) => {
    if (!activeCollection) return;

    try {
      setError("");
      await removeDocumentFromCollection(activeCollection.id, documentId);
      await loadCollectionDetails(activeCollection, documentSearch);
      await loadCollections();
      setSuccess("Document removed from collection. The original file remains in Documents.");
    } catch (err) {
      console.error("Failed to remove document:", err);
      setError("Unable to remove this document.");
    }
  };

  const memberIds = useMemo(
    () => new Set(collectionMemberDocuments.map((document) => document.id)),
    [collectionMemberDocuments]
  );

  const availableDocuments = allDocuments.filter(
    (document) =>
      document.processing_status.toLowerCase() === "completed" &&
      !memberIds.has(document.id)
  );

  const hasProcessedCollectionDocuments = collectionMemberDocuments.some(
    (document) => document.processing_status.toLowerCase() === "completed"
  );

  const handleSendQuestion = async () => {
    const trimmed = question.trim();
    if (!trimmed || !activeCollection || chatLoading) return;

    const userMessage: Message = {
      id: crypto.randomUUID(),
      role: "user",
      content: trimmed,
    };

    setMessages((previous) => [...previous, userMessage]);
    setQuestion("");
    setChatError("");
    setChatLoading(true);

    try {
      const response = await askQuestion({
        question: trimmed,
        conversation_id: conversationId,
        top_k: 5,
        min_similarity: 0.30,
        collection_id: activeCollection.id,
      });

      setConversationId(response.conversation_id);

      setMessages((previous) => [
        ...previous,
        {
          id: crypto.randomUUID(),
          role: "assistant",
          content: response.answer,
          sources: response.sources,
        },
      ]);
    } catch (err: any) {
      console.error("Collection chat failed:", err);

      setMessages((previous) =>
        previous.filter((message) => message.id !== userMessage.id)
      );
      setQuestion(trimmed);

      setChatError(
        err?.response?.data?.detail ||
        "Unable to generate an answer. Your question has been restored so you can retry."
      );
    } finally {
      setChatLoading(false);
    }
  };

  const handleNewChat = () => {
    if (chatLoading) return;
    setMessages([]);
    setQuestion("");
    setConversationId(null);
    setChatError("");
  };

  return (
    <AppLayout
      title="Collections"
      description="Organize documents into focused workspaces and explore them with AI."
    >
      <div className="collections-page mx-auto max-w-7xl space-y-7">

        {(error || success) && (
          <div className={`flex items-start gap-2 rounded-xl border p-3 text-sm ${
            error
              ? "border-red-200 bg-red-50 text-red-700"
              : "border-emerald-200 bg-emerald-50 text-emerald-700"
          }`}>
            {error ? <AlertCircle size={17} /> : <CheckCircle2 size={17} />}
            <p className="min-w-0 flex-1">{error || success}</p>
            <button type="button" onClick={() => { setError(""); setSuccess(""); }}>
              <X size={16} />
            </button>
          </div>
        )}

        {!activeCollection ? (
          <>
            <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
              <div>
                <h2 className="text-xl font-semibold text-slate-900">Your Collections</h2>
                <p className="mt-1 text-sm text-slate-500">
                  Group related documents and chat with their combined knowledge.
                </p>
              </div>
              <button
                type="button"
                onClick={openCreateModal}
                className="inline-flex items-center justify-center gap-2 premium-primary-button"
              >
                <Plus size={17} /> Create Collection
              </button>
            </div>

            {loading ? (
              <div className="flex items-center justify-center gap-2 py-20 text-sm text-slate-500">
                <LoaderCircle size={19} className="animate-spin" /> Loading collections...
              </div>
            ) : collections.length === 0 ? (
              <div className="premium-empty-state rounded-2xl border border-dashed border-slate-300 px-6 py-16 text-center">
                <FolderOpen size={42} className="mx-auto text-slate-300" />
                <h3 className="mt-4 text-lg font-semibold text-slate-800">No collections yet</h3>
                <p className="mx-auto mt-2 max-w-md text-sm text-slate-500">
                  Create your first collection to organize research papers, project files, or technical documents.
                </p>
                <button
                  type="button"
                  onClick={openCreateModal}
                  className="mt-5 inline-flex items-center gap-2 premium-primary-button"
                >
                  <Plus size={16} /> Create your first collection
                </button>
              </div>
            ) : (
              <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
                {collections.map((collection) => (
                  <article
                    key={collection.id}
                    className="collection-card premium-panel p-5 transition-all duration-200 hover:-translate-y-1 hover:border-blue-200 hover:shadow-lg"
                  >
                    <div className="flex items-start justify-between gap-3">
                      <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-blue-50 text-blue-600">
                        <FolderOpen size={22} />
                      </div>
                      <div className="flex items-center gap-1">
                        <button
                          type="button"
                          title="Rename collection"
                          onClick={() => openEditModal(collection)}
                          className="rounded-lg p-2 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
                        >
                          <Edit3 size={16} />
                        </button>
                        <button
                          type="button"
                          title="Delete collection"
                          onClick={() => void handleDeleteCollection(collection)}
                          className="rounded-lg p-2 text-slate-400 hover:bg-red-50 hover:text-red-600"
                        >
                          <Trash2 size={16} />
                        </button>
                      </div>
                    </div>

                    <button
                      type="button"
                      onClick={() => void openCollection(collection)}
                      className="mt-4 block w-full text-left"
                    >
                      <h3 className="truncate text-base font-semibold text-slate-900 hover:text-blue-700">
                        {collection.name}
                      </h3>
                      <p className="mt-1 min-h-10 text-sm text-slate-500">
                        {collection.description || "No description provided."}
                      </p>
                      <div className="mt-4 flex items-center justify-between border-t border-slate-100 pt-3">
                        <span className="flex items-center gap-2 text-xs text-slate-500">
                          <FileText size={15} />
                          {collection.document_count} document(s)
                        </span>
                        <span className="text-xs font-semibold text-blue-600">Open workspace â†’</span>
                      </div>
                    </button>
                  </article>
                ))}
              </div>
            )}
          </>
        ) : (
          <>
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex min-w-0 items-center gap-3">
                <button
                  type="button"
                  onClick={returnToCollections}
                  className="premium-secondary-button p-2"
                  title="Back to collections"
                >
                  <ArrowLeft size={18} />
                </button>
                <div className="min-w-0">
                  <h2 className="truncate text-xl font-semibold text-slate-900">
                    {activeCollection.name}
                  </h2>
                  <p className="text-sm text-slate-500">
                    {activeCollection.description || "Collection workspace"}
                  </p>
                </div>
              </div>
              <button
                type="button"
                onClick={() => openEditModal(activeCollection)}
                className="inline-flex items-center gap-2 premium-secondary-button"
              >
                <Edit3 size={15} /> Edit collection
              </button>
            </div>

            <div className="grid items-start gap-6 xl:grid-cols-[minmax(0,0.9fr)_minmax(0,1.1fr)]">

              <section className="min-w-0 premium-panel overflow-hidden">
                <div className="border-b border-slate-200 p-5">
                  <div className="flex items-center justify-between gap-2">
                    <div>
                      <h3 className="font-semibold text-slate-900">Collection Documents</h3>
                      <p className="mt-1 text-xs text-slate-500">
                        {collectionDocuments.length} document(s) in this collection
                      </p>
                    </div>
                    <button
                      type="button"
                      onClick={() => void loadCollectionDetails(activeCollection, documentSearch)}
                      disabled={detailLoading}
                      className="rounded-lg p-2 text-slate-500 hover:bg-slate-100"
                      title="Refresh documents"
                    >
                      <RefreshCw size={16} className={detailLoading ? "animate-spin" : ""} />
                    </button>
                  </div>

                  <div className="relative mt-4">
                    <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
                    <input
                      value={documentSearch}
                      onChange={(event) => {
                        const value = event.target.value;
                        setDocumentSearch(value);
                        void loadCollectionDetails(activeCollection, value);
                      }}
                      placeholder="Search collection documents..."
                      className="premium-input w-full py-2.5 pl-9 pr-3"
                    />
                  </div>

                  <div className="mt-3 flex flex-col gap-2 sm:flex-row">
                    <select
                      value={availableDocumentId}
                      onChange={(event) => setAvailableDocumentId(event.target.value)}
                      className="premium-input min-w-0 flex-1 px-3 py-2.5"
                    >
                      <option value="">Choose a completed document...</option>
                      {availableDocuments.map((document) => (
                        <option key={document.id} value={document.id}>
                          {document.original_filename}
                        </option>
                      ))}
                    </select>
                    <button
                      type="button"
                      onClick={() => void handleAddDocument()}
                      disabled={!availableDocumentId || saving}
                      className="inline-flex items-center justify-center gap-2 premium-primary-button disabled:opacity-50"
                    >
                      {saving ? <LoaderCircle size={15} className="animate-spin" /> : <Plus size={15} />}
                      Add
                    </button>
                  </div>
                  {availableDocuments.length === 0 && (
                    <p className="mt-2 text-xs text-slate-500">
                      No other completed documents are available to add.
                    </p>
                  )}
                </div>

                <div className="max-h-[520px] overflow-y-auto p-3">
                  {detailLoading ? (
                    <div className="flex items-center justify-center gap-2 py-10 text-sm text-slate-500">
                      <LoaderCircle size={17} className="animate-spin" /> Loading documents...
                    </div>
                  ) : collectionDocuments.length === 0 ? (
                    <div className="py-10 text-center">
                      <BookOpen size={30} className="mx-auto text-slate-300" />
                      <p className="mt-3 text-sm text-slate-500">
                        {documentSearch ? "No matching documents found." : "This collection is empty. Add a completed document above."}
                      </p>
                    </div>
                  ) : (
                    <div className="space-y-2">
                      {collectionDocuments.map((document) => (
                        <div
                          key={document.id}
                          className="flex items-center gap-3 collection-document-row rounded-xl p-3"
                        >
                          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-blue-50 text-blue-600">
                            <FileText size={17} />
                          </div>
                          <div className="min-w-0 flex-1">
                            <p className="truncate text-sm font-medium text-slate-800">
                              {document.original_filename}
                            </p>
                            <p className="mt-1 text-xs text-slate-500">
                              {document.total_pages} page(s)
                            </p>
                          </div>
                          <button
                            type="button"
                            onClick={() => navigate(`/documents`)}
                            title="Open documents workspace"
                            className="rounded-lg p-2 text-slate-400 hover:bg-blue-50 hover:text-blue-600"
                          >
                            <FolderOpen size={15} />
                          </button>
                          <button
                            type="button"
                            onClick={() => void handleRemoveDocument(document.id)}
                            title="Remove from collection"
                            className="rounded-lg p-2 text-slate-400 hover:bg-red-50 hover:text-red-600"
                          >
                            <X size={16} />
                          </button>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </section>

              <section className="flex min-h-[650px] min-w-0 flex-col overflow-hidden premium-panel overflow-hidden">
                <div className="flex items-center justify-between border-b border-slate-200 p-4">
                  <div className="flex items-center gap-3">
                    <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-violet-50 text-violet-600">
                      <BrainCircuit size={21} />
                    </div>
                    <div>
                      <h3 className="font-semibold text-slate-900">Chat with Collection</h3>
                      <p className="text-xs text-slate-500">Answers grounded in this collection</p>
                    </div>
                  </div>
                  <button
                    type="button"
                    onClick={handleNewChat}
                    disabled={chatLoading}
                    className="rounded-lg border border-slate-200 px-3 py-2 text-xs font-medium text-slate-600 hover:bg-slate-50 disabled:opacity-50"
                  >
                    New chat
                  </button>
                </div>

                <div className="flex-1 space-y-5 overflow-y-auto p-4">
                  {messages.length === 0 ? (
                    <div className="flex min-h-[430px] flex-col items-center justify-center text-center">
                      <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-violet-50 text-violet-600">
                        <Sparkles size={27} />
                      </div>
                      <h4 className="mt-4 font-semibold text-slate-900">Explore this collection</h4>
                      <p className="mt-2 max-w-sm text-sm leading-6 text-slate-500">
                        Ask questions across the documents in this collection. Answers include clickable evidence sources.
                      </p>
                      <div className="mt-6 grid w-full gap-2">
                        {[
                          "Summarize the key ideas across these documents.",
                          "What common themes appear in this collection?",
                          "Compare the main findings in these documents.",
                        ].map((suggestion) => (
                          <button
                            key={suggestion}
                            type="button"
                            onClick={() => setQuestion(suggestion)}
                            className="rounded-xl border border-slate-200 p-3 text-left text-xs text-slate-600 hover:border-blue-300 hover:bg-blue-50"
                          >
                            {suggestion}
                          </button>
                        ))}
                      </div>
                    </div>
                  ) : (
                    messages.map((message) => (
                      <div
                        key={message.id}
                        className={`flex gap-2 ${message.role === "user" ? "flex-row-reverse" : ""}`}
                      >
                        <div className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full ${
                          message.role === "user" ? "bg-blue-100 text-blue-700" : "bg-slate-100 text-slate-700"
                        }`}>
                          {message.role === "user" ? <User size={16} /> : <BrainCircuit size={16} />}
                        </div>
                        <div className="min-w-0 max-w-[88%]">
                          <div className={`whitespace-pre-wrap rounded-2xl px-4 py-3 text-sm leading-6 ${
                            message.role === "user" ? "bg-blue-600 text-white" : "border border-slate-200 bg-slate-50 text-slate-800"
                          }`}>
                            {message.content}
                          </div>
                          {message.role === "assistant" && message.sources && message.sources.length > 0 && (
                            <div className="mt-2 space-y-2">
                              <p className="text-xs font-semibold text-slate-500">
                                Evidence ({message.sources.length})
                              </p>
                              {message.sources.map((source, index) => (
                                <button
                                  key={`${source.document_id}-${source.chunk_index}-${index}`}
                                  type="button"
                                  onClick={() => navigate(
                                    `/source-explorer?document_id=${encodeURIComponent(source.document_id)}&chunk_index=${source.chunk_index}`
                                  )}
                                  className="flex w-full items-start gap-2 premium-evidence-card rounded-xl p-3 text-left"
                                >
                                  <FileText size={16} className="mt-0.5 shrink-0 text-blue-600" />
                                  <span className="min-w-0">
                                    <span className="block truncate text-xs font-medium text-slate-800">
                                      {source.document_name}
                                    </span>
                                    <span className="mt-1 block text-xs text-slate-500">
                                      {source.page_number !== null ? `Page ${source.page_number}` : "Page unavailable"}
                                    </span>
                                    <span className="mt-1 block text-xs font-medium text-blue-600">
                                      Open source passage â†’
                                    </span>
                                  </span>
                                </button>
                              ))}
                            </div>
                          )}
                        </div>
                      </div>
                    ))
                  )}

                  {chatLoading && (
                    <div className="flex items-center gap-2 text-sm text-slate-500">
                      <LoaderCircle size={17} className="animate-spin" />
                      Analyzing collection documents...
                    </div>
                  )}
                </div>

                {chatError && (
                  <div className="mx-4 mb-2 flex gap-2 rounded-lg bg-red-50 p-3 text-xs text-red-700">
                    <AlertCircle size={15} className="shrink-0" />
                    {chatError}
                  </div>
                )}

                <div className="border-t border-slate-200 p-3">
                  <div className="flex items-end gap-2 premium-chat-composer rounded-xl p-2">
                    <textarea
                      value={question}
                      onChange={(event) => setQuestion(event.target.value)}
                      onKeyDown={(event) => {
                        if (event.key === "Enter" && !event.shiftKey) {
                          event.preventDefault();
                          void handleSendQuestion();
                        }
                      }}
                      rows={2}
                      maxLength={2000}
                      disabled={chatLoading || !hasProcessedCollectionDocuments}
                      placeholder={
                        hasProcessedCollectionDocuments
                          ? "Ask about this collection..."
                          : "Add a processed document to start chatting..."
                      }
                      className="max-h-28 min-h-12 flex-1 resize-none bg-transparent px-2 py-2 text-sm outline-none disabled:opacity-50"
                    />
                    <button
                      type="button"
                      onClick={() => void handleSendQuestion()}
                      disabled={!question.trim() || chatLoading || !hasProcessedCollectionDocuments}
                      className="flex h-10 w-10 shrink-0 items-center justify-center premium-send-button text-white disabled:opacity-40"
                      title="Send question"
                    >
                      {chatLoading ? <LoaderCircle size={17} className="animate-spin" /> : <Send size={17} />}
                    </button>
                  </div>
                  <p className="mt-2 text-center text-[11px] text-slate-400">
                    Verify important answers against the linked source passages.
                  </p>
                </div>
              </section>
            </div>
          </>
        )}
      </div>

      {modalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/40 p-4">
          <div className="w-full max-w-md rounded-2xl bg-white p-6 shadow-xl">
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-semibold text-slate-900">
                {editingCollection ? "Edit Collection" : "Create Collection"}
              </h3>
              <button
                type="button"
                onClick={() => setModalOpen(false)}
                className="rounded-lg p-2 text-slate-400 hover:bg-slate-100"
              >
                <X size={18} />
              </button>
            </div>

            <div className="mt-5 space-y-4">
              <div>
                <label htmlFor="collection-name" className="mb-1.5 block text-sm font-medium text-slate-700">
                  Collection name
                </label>
                <input
                  id="collection-name"
                  value={collectionName}
                  onChange={(event) => setCollectionName(event.target.value)}
                  maxLength={100}
                  placeholder="e.g. Machine Learning Research"
                  className="premium-input w-full px-3 py-2.5"
                />
              </div>
              <div>
                <label htmlFor="collection-description" className="mb-1.5 block text-sm font-medium text-slate-700">
                  Description <span className="font-normal text-slate-400">(optional)</span>
                </label>
                <textarea
                  id="collection-description"
                  value={collectionDescription}
                  onChange={(event) => setCollectionDescription(event.target.value)}
                  maxLength={500}
                  rows={3}
                  placeholder="What are these documents about?"
                  className="premium-input w-full resize-none px-3 py-2.5"
                />
              </div>
            </div>

            <div className="mt-6 flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setModalOpen(false)}
                className="premium-secondary-button"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={() => void handleSaveCollection()}
                disabled={saving || !collectionName.trim()}
                className="inline-flex items-center gap-2 premium-primary-button disabled:opacity-50"
              >
                {saving && <LoaderCircle size={15} className="animate-spin" />}
                {editingCollection ? "Save changes" : "Create collection"}
              </button>
            </div>
          </div>
        </div>
      )}
    </AppLayout>
  );
}

export default CollectionsPage;
