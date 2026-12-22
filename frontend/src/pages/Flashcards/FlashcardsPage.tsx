
import { useEffect, useMemo, useState } from "react";
import {
  AlertCircle,
  ArrowLeft,
  ArrowRight,
  BookOpen,
  BrainCircuit,
  Check,
  ChevronLeft,
  ChevronRight,
  FileText,
  Layers3,
  LoaderCircle,
  RotateCcw,
  Sparkles,
  WandSparkles,
} from "lucide-react";

import AppLayout from "../../components/layout/AppLayout";

import {
  getAllDocuments,
  type DocumentItem,
} from "../../services/api/documentService";

import {
  generateFlashcards,
  getFlashcardSets,
  getFlashcardSet,
  type Flashcard,
  type FlashcardSet,
  type FlashcardGenerationResponse,
} from "../../services/api/flashcardService";

type Difficulty = "easy" | "medium" | "hard";

function getErrorMessage(error: unknown): string {
  if (
    typeof error === "object" &&
    error !== null &&
    "response" in error
  ) {
    const response = (error as {
      response?: { data?: { detail?: string } };
    }).response;

    if (response?.data?.detail) return response.data.detail;
  }

  if (error instanceof Error) return error.message;

  return "Something went wrong. Please try again.";
}

function FlashcardsPage() {
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [selectedDocument, setSelectedDocument] = useState("");
  const [cardCount, setCardCount] = useState(5);
  const [difficulty, setDifficulty] = useState<Difficulty>("medium");

  const [flashcards, setFlashcards] = useState<Flashcard[]>([]);
  const [activeSet, setActiveSet] =
    useState<FlashcardGenerationResponse | null>(null);

  const [savedSets, setSavedSets] = useState<FlashcardSet[]>([]);

  const [currentCard, setCurrentCard] = useState(0);
  const [flipped, setFlipped] = useState(false);

  const [loadingDocuments, setLoadingDocuments] = useState(true);
  const [loadingSets, setLoadingSets] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [openingSet, setOpeningSet] = useState(false);

  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;

    async function loadInitialData() {
      try {
        const [documentResponse, setResponse] = await Promise.all([
          getAllDocuments(),
          getFlashcardSets(),
        ]);

        if (!active) return;

        const completedDocuments = documentResponse.filter(
          (document) => document.processing_status === "completed"
        );

        setDocuments(completedDocuments);
        setSavedSets(setResponse);

        if (completedDocuments.length > 0) {
          setSelectedDocument(completedDocuments[0].id);
        }
      } catch (err) {
        if (active) setError(getErrorMessage(err));
      } finally {
        if (active) {
          setLoadingDocuments(false);
          setLoadingSets(false);
        }
      }
    }

    loadInitialData();

    return () => {
      active = false;
    };
  }, []);

  const progress =
    flashcards.length > 0
      ? ((currentCard + 1) / flashcards.length) * 100
      : 0;

  const currentFlashcard = flashcards[currentCard];

  const selectedDocumentName = useMemo(
    () =>
      documents.find((document) => document.id === selectedDocument)
        ?.original_filename ?? "Choose a document",
    [documents, selectedDocument]
  );

  async function handleGenerate() {
    if (!selectedDocument) {
      setError("Please select a processed document first.");
      return;
    }

    try {
      setError("");
      setGenerating(true);

      setFlashcards([]);
      setActiveSet(null);
      setCurrentCard(0);
      setFlipped(false);

      const response = await generateFlashcards(
        selectedDocument,
        cardCount,
        difficulty
      );

      setActiveSet(response);
      setFlashcards(response.cards);

      const updatedSets = await getFlashcardSets();
      setSavedSets(updatedSets);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setGenerating(false);
    }
  }

  async function handleOpenSet(setId: string) {
    try {
      setError("");
      setOpeningSet(true);

      const response = await getFlashcardSet(setId);

      setActiveSet({
        set_id: response.set_id,
        document_id: response.document_id,
        document_name: response.document_name,
        difficulty: response.difficulty,
        total_cards: response.total_cards,
        cards: response.cards,
      });

      setFlashcards(response.cards);
      setCurrentCard(0);
      setFlipped(false);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setOpeningSet(false);
    }
  }

  function handleNext() {
    if (currentCard < flashcards.length - 1) {
      setCurrentCard((previous) => previous + 1);
      setFlipped(false);
    }
  }

  function handlePrevious() {
    if (currentCard > 0) {
      setCurrentCard((previous) => previous - 1);
      setFlipped(false);
    }
  }

  function handleRestart() {
    setCurrentCard(0);
    setFlipped(false);
  }

  function handleNewSet() {
    setActiveSet(null);
    setFlashcards([]);
    setCurrentCard(0);
    setFlipped(false);
    setError("");
  }

  return (
    <AppLayout
      title="AI Flashcards"
      description="Learn faster with AI-powered active recall and revision."
    >
      <div className="premium-workspace mx-auto w-full max-w-6xl space-y-7 pb-8 sm:space-y-8 sm:pb-12">

        {/* HERO */}
        <section className="relative overflow-hidden rounded-[1.5rem] bg-gradient-to-br from-slate-950 via-indigo-950 to-violet-900 p-8 text-white shadow-2xl shadow-indigo-950/15 sm:rounded-[2rem] md:p-10">
          <div className="pointer-events-none absolute -right-20 -top-24 h-72 w-72 rounded-full bg-violet-500/20 blur-3xl" />
          <div className="pointer-events-none absolute -bottom-28 left-1/3 h-72 w-72 rounded-full bg-blue-500/20 blur-3xl" />

          <div className="relative z-10 flex flex-col justify-between gap-8 md:flex-row md:items-center">
            <div className="max-w-2xl">
              <div className="mb-5 inline-flex items-center gap-2 rounded-full border border-white/15 bg-white/10 px-4 py-2 text-xs font-semibold tracking-wide text-violet-100 backdrop-blur">
                <Sparkles size={14} />
                INTELLIGENT STUDY ASSISTANT
              </div>

              <h2 className="text-3xl font-bold tracking-tight md:text-4xl">
                Learn smarter.
                <span className="mt-1 block bg-gradient-to-r from-violet-300 to-blue-300 bg-clip-text text-transparent">
                  Remember longer.
                </span>
              </h2>

              <p className="mt-4 max-w-xl text-sm leading-7 text-slate-300 md:text-base">
                Transform your documents into intelligent flashcards.
                Practice active recall, strengthen your understanding,
                and revise important concepts at your own pace.
              </p>
            </div>

            <div className="flex h-28 w-28 shrink-0 items-center justify-center self-start rounded-3xl border border-white/15 bg-white/10 shadow-xl backdrop-blur md:self-center">
              <BrainCircuit size={58} className="text-violet-200" />
            </div>
          </div>

          {/* STATISTICS */}
          <div className="relative z-10 mt-9 grid grid-cols-2 gap-3 md:grid-cols-3">
            <div className="rounded-2xl border border-white/10 bg-white/[0.07] p-4 backdrop-blur">
              <FileText className="mb-3 text-blue-300" size={20} />
              <p className="text-2xl font-bold">{documents.length}</p>
              <p className="mt-1 text-xs text-slate-300">
                Ready documents
              </p>
            </div>

            <div className="rounded-2xl border border-white/10 bg-white/[0.07] p-4 backdrop-blur">
              <Layers3 className="mb-3 text-violet-300" size={20} />
              <p className="text-2xl font-bold">{savedSets.length}</p>
              <p className="mt-1 text-xs text-slate-300">
                Saved study sets
              </p>
            </div>

            {/* GROQ AI */}
            <div className="col-span-2 rounded-2xl border border-white/10 bg-white/[0.07] p-4 backdrop-blur md:col-span-1">
              <WandSparkles className="mb-3 text-amber-300" size={20} />
              <p className="text-2xl font-bold">Groq AI</p>
              <p className="mt-1 text-xs text-slate-300">
                Cloud-powered AI
              </p>
            </div>
          </div>
        </section>

        {/* ERROR */}
        {error && (
          <div className="flex items-start gap-3 rounded-2xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
            <AlertCircle className="mt-0.5 shrink-0" size={19} />
            <p className="flex-1">{error}</p>
            <button
              onClick={() => setError("")}
              className="font-semibold hover:text-red-900"
            >
              Dismiss
            </button>
          </div>
        )}

        {/* GENERATION LOADING */}
        {generating && (
          <section className="premium-panel rounded-3xl border border-indigo-100/80 bg-white p-6 text-center shadow-sm md:p-8">
            <div className="mx-auto mb-5 flex h-16 w-16 items-center justify-center rounded-2xl bg-indigo-50">
              <LoaderCircle
                className="animate-spin text-indigo-600"
                size={32}
              />
            </div>

            <h3 className="text-xl font-bold text-slate-900">
              Creating your flashcards
            </h3>

            <p className="mx-auto mt-3 max-w-lg text-sm leading-6 text-slate-500">
              Groq AI is analyzing your document and preparing focused
              questions and answers. This may take a little while.
              Please keep this page open.
            </p>

            <div className="mx-auto mt-6 h-1.5 max-w-xs overflow-hidden rounded-full bg-indigo-100">
              <div className="h-full w-1/2 animate-pulse rounded-full bg-indigo-600" />
            </div>
          </section>
        )}

        {/* GENERATION SETUP */}
        {!activeSet && !generating && (
          <section className="premium-panel rounded-3xl border border-slate-200/80 bg-white p-6 shadow-sm transition-shadow duration-300 hover:shadow-md md:p-8">
            <div className="mb-7 flex items-center gap-3">
              <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-violet-50 text-violet-600">
                <BookOpen size={24} />
              </div>

              <div>
                <h3 className="text-xl font-bold text-slate-900">
                  Create flashcards
                </h3>
                <p className="mt-1 text-sm text-slate-500">
                  Choose a document and customize your study set.
                </p>
              </div>
            </div>

            <div className="space-y-7">
              <div>
                <label className="mb-3 block text-sm font-semibold text-slate-700">
                  Select a document
                </label>

                {loadingDocuments ? (
                  <div className="flex items-center gap-2 rounded-xl border border-slate-200 p-4 text-sm text-slate-500">
                    <LoaderCircle size={17} className="animate-spin" />
                    Loading your documents...
                  </div>
                ) : documents.length === 0 ? (
                  <div className="rounded-2xl border border-dashed border-slate-300 bg-slate-50 p-6 text-center">
                    <FileText
                      className="mx-auto mb-3 text-slate-400"
                      size={28}
                    />
                    <p className="font-semibold text-slate-700">
                      No processed documents found
                    </p>
                    <p className="mt-1 text-sm text-slate-500">
                      Upload and process a document before creating flashcards.
                    </p>
                  </div>
                ) : (
                  <select
                    value={selectedDocument}
                    onChange={(event) =>
                      setSelectedDocument(event.target.value)
                    }
                    className="w-full rounded-xl border border-slate-200 bg-slate-50 px-4 py-3.5 text-sm text-slate-800 outline-none transition focus:border-violet-500 focus:ring-4 focus:ring-violet-100"
                  >
                    {documents.map((document) => (
                      <option key={document.id} value={document.id}>
                        {document.original_filename}
                      </option>
                    ))}
                  </select>
                )}
              </div>

              <div className="grid gap-7 md:grid-cols-2">
                <div>
                  <label className="mb-3 block text-sm font-semibold text-slate-700">
                    Number of flashcards
                  </label>

                  <div className="grid grid-cols-4 gap-2">
                    {[3, 5, 10, 15].map((count) => (
                      <button
                        key={count}
                        onClick={() => setCardCount(count)}
                        className={`rounded-xl border py-3 text-sm font-bold transition-all ${
                          cardCount === count
                            ? "border-violet-600 bg-violet-600 text-white shadow-lg shadow-violet-200"
                            : "border-slate-200 bg-white text-slate-600 hover:border-violet-300 hover:bg-violet-50"
                        }`}
                      >
                        {count}
                      </button>
                    ))}
                  </div>
                </div>

                <div>
                  <label className="mb-3 block text-sm font-semibold text-slate-700">
                    Difficulty level
                  </label>

                  <div className="grid grid-cols-3 gap-2">
                    {(["easy", "medium", "hard"] as Difficulty[]).map(
                      (level) => (
                        <button
                          key={level}
                          onClick={() => setDifficulty(level)}
                          className={`rounded-xl border px-2 py-3 text-sm font-semibold capitalize transition-all ${
                            difficulty === level
                              ? "border-violet-600 bg-violet-600 text-white shadow-lg shadow-violet-200"
                              : "border-slate-200 bg-white text-slate-600 hover:border-violet-300 hover:bg-violet-50"
                          }`}
                        >
                          {level}
                        </button>
                      )
                    )}
                  </div>
                </div>
              </div>

              <div className="flex flex-col justify-between gap-4 rounded-2xl bg-slate-50 p-5 sm:flex-row sm:items-center">
                <div className="min-w-0">
                  <p className="font-semibold text-slate-800">
                    Your study set is ready to create
                  </p>
                  <p className="mt-1 truncate text-sm text-slate-500">
                    {selectedDocumentName} · {cardCount} cards · {difficulty}
                  </p>
                </div>

                <button
                  onClick={handleGenerate}
                  disabled={!selectedDocument || documents.length === 0}
                  className="inline-flex shrink-0 items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-violet-600 to-indigo-600 px-6 py-3.5 text-sm font-bold text-white shadow-lg shadow-violet-200 transition hover:-translate-y-0.5 hover:shadow-xl disabled:cursor-not-allowed disabled:opacity-50"
                >
                  <Sparkles size={18} />
                  Generate Flashcards
                  <ArrowRight size={17} />
                </button>
              </div>
            </div>
          </section>
        )}

        {/* FLASHCARD STUDY AREA */}
        {activeSet && currentFlashcard && !generating && (
          <section className="space-y-6 animate-[fadeInUp_0.4s_ease-out]">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="min-w-0">
                <p className="text-sm font-semibold text-violet-600">
                  YOUR STUDY SESSION
                </p>
                <h3 className="mt-1 truncate text-xl font-bold text-slate-900">
                  {activeSet.document_name}
                </h3>
                <p className="mt-1 text-sm capitalize text-slate-500">
                  {activeSet.difficulty} difficulty · {flashcards.length} cards
                </p>
              </div>

              <button
                onClick={handleNewSet}
                className="inline-flex shrink-0 items-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm font-semibold text-slate-600 transition hover:bg-slate-50"
              >
                <ArrowLeft size={16} />
                New study set
              </button>
            </div>

            <div className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm md:p-8">
              <div className="mb-6 flex items-center justify-between gap-3">
                <span className="rounded-full bg-violet-50 px-3 py-1.5 text-xs font-bold text-violet-700">
                  CARD {String(currentCard + 1).padStart(2, "0")}
                </span>

                <span className="text-sm font-semibold text-slate-500">
                  {currentCard + 1} / {flashcards.length}
                </span>
              </div>

              <div className="mb-7 h-2 overflow-hidden rounded-full bg-slate-100">
                <div
                  className="h-full rounded-full bg-gradient-to-r from-violet-600 to-indigo-500 transition-all duration-500"
                  style={{ width: `${progress}%` }}
                />
              </div>

              <div className="mx-auto max-w-3xl">
                <button
                  type="button"
                  onClick={() => setFlipped((previous) => !previous)}
                  aria-label={flipped ? "Show question" : "Reveal answer"}
                  aria-pressed={flipped}
                  className="group w-full text-left"
                  style={{ perspective: "1200px" }}
                >
                  <div
                    className="relative min-h-[340px] w-full transition-transform duration-700"
                    style={{
                      transformStyle: "preserve-3d",
                      transform: flipped ? "rotateY(180deg)" : "rotateY(0deg)",
                    }}
                  >
                    {/* FRONT */}
                    <div
                      className="absolute inset-0 flex min-h-[340px] flex-col items-center justify-center overflow-hidden rounded-[2rem] border border-violet-200 bg-gradient-to-br from-violet-50 via-white to-indigo-50 p-7 text-center shadow-xl shadow-violet-100/60 md:p-12"
                      style={{ backfaceVisibility: "hidden" }}
                    >
                      <div className="absolute -right-16 -top-16 h-44 w-44 rounded-full bg-violet-200/30 blur-3xl" />

                      <div className="relative mb-7 flex h-14 w-14 items-center justify-center rounded-2xl bg-violet-100 text-violet-600">
                        <BookOpen size={27} />
                      </div>

                      <p className="relative text-xs font-bold uppercase tracking-[0.2em] text-violet-600">
                        QUESTION
                      </p>

                      <h4 className="relative mt-5 max-w-2xl text-xl font-bold leading-relaxed text-slate-900 md:text-2xl">
                        {currentFlashcard.question}
                      </h4>

                      <div className="relative mt-9 inline-flex items-center gap-2 rounded-full border border-violet-200 bg-white/80 px-5 py-2.5 text-sm font-semibold text-violet-700 shadow-sm transition group-hover:-translate-y-1 group-hover:shadow-md">
                        <RotateCcw size={16} />
                        Click to reveal answer
                      </div>
                    </div>

                    {/* BACK */}
                    <div
                      className="absolute inset-0 flex min-h-[340px] flex-col items-center justify-center overflow-hidden rounded-[2rem] border border-indigo-200 bg-gradient-to-br from-indigo-950 via-indigo-900 to-violet-900 p-7 text-center text-white shadow-xl shadow-indigo-200/50 md:p-12"
                      style={{
                        backfaceVisibility: "hidden",
                        transform: "rotateY(180deg)",
                      }}
                    >
                      <div className="absolute -left-16 -bottom-16 h-44 w-44 rounded-full bg-violet-400/20 blur-3xl" />

                      <div className="relative mb-7 flex h-14 w-14 items-center justify-center rounded-2xl border border-white/15 bg-white/10 text-emerald-300">
                        <Check size={27} />
                      </div>

                      <p className="relative text-xs font-bold uppercase tracking-[0.2em] text-indigo-200">
                        ANSWER
                      </p>

                      <p className="relative mt-5 max-w-2xl text-base font-medium leading-8 text-white md:text-lg">
                        {currentFlashcard.answer}
                      </p>

                      <div className="relative mt-9 inline-flex items-center gap-2 rounded-full border border-white/15 bg-white/10 px-5 py-2.5 text-sm font-semibold text-indigo-100 transition group-hover:-translate-y-1">
                        <RotateCcw size={16} />
                        Click to see question
                      </div>
                    </div>
                  </div>
                </button>

                <p className="mt-5 text-center text-xs text-slate-400">
                  Tip: Try answering in your mind before revealing the answer.
                </p>
              </div>

              <div className="mt-8 flex flex-col items-center justify-between gap-4 border-t border-slate-100 pt-6 sm:flex-row">
                <button
                  onClick={handleRestart}
                  className="inline-flex items-center gap-2 text-sm font-semibold text-slate-500 transition hover:text-violet-700"
                >
                  <RotateCcw size={16} />
                  Restart
                </button>

                <div className="flex items-center gap-3">
                  <button
                    onClick={handlePrevious}
                    disabled={currentCard === 0}
                    aria-label="Previous flashcard"
                    className="flex h-11 w-11 items-center justify-center rounded-xl border border-slate-200 text-slate-600 transition hover:border-violet-300 hover:bg-violet-50 disabled:cursor-not-allowed disabled:opacity-40"
                  >
                    <ChevronLeft size={21} />
                  </button>

                  <button
                    onClick={handleNext}
                    disabled={currentCard === flashcards.length - 1}
                    className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-violet-600 to-indigo-600 px-5 py-3 text-sm font-bold text-white shadow-lg shadow-violet-200 transition hover:-translate-y-0.5 disabled:cursor-not-allowed disabled:opacity-40"
                  >
                    {currentCard === flashcards.length - 1
                      ? "Completed"
                      : "Next card"}
                    <ChevronRight size={18} />
                  </button>
                </div>
              </div>
            </div>

            {currentCard === flashcards.length - 1 && (
              <div className="flex flex-col items-center justify-center rounded-3xl border border-emerald-200 bg-emerald-50 p-7 text-center animate-[fadeInUp_0.4s_ease-out]">
                <div className="mb-3 flex h-14 w-14 items-center justify-center rounded-2xl bg-emerald-100 text-emerald-700">
                  <Check size={28} />
                </div>

                <h4 className="text-xl font-bold text-emerald-900">
                  You've reached the final card!
                </h4>

                <p className="mt-2 text-sm text-emerald-700">
                  Review the set again to strengthen your memory.
                </p>

                <button
                  onClick={handleRestart}
                  className="mt-5 inline-flex items-center gap-2 rounded-xl bg-emerald-600 px-5 py-3 text-sm font-bold text-white transition hover:bg-emerald-700"
                >
                  <RotateCcw size={17} />
                  Study again
                </button>
              </div>
            )}
          </section>
        )}

        {/* SAVED FLASHCARD SETS */}
        {!activeSet && (
          <section className="space-y-5">
            <div className="flex items-center justify-between gap-3">
              <div>
                <div className="flex items-center gap-2 text-violet-600">
                  <Layers3 size={19} />
                  <span className="text-xs font-bold uppercase tracking-widest">
                    YOUR LIBRARY
                  </span>
                </div>

                <h3 className="mt-2 text-xl font-bold text-slate-900">
                  Saved study sets
                </h3>

                <p className="mt-1 text-sm text-slate-500">
                  Continue learning from previously generated flashcards.
                </p>
              </div>
            </div>

            {loadingSets || openingSet ? (
              <div className="flex items-center justify-center gap-3 rounded-2xl border border-slate-200 bg-white p-8 text-sm text-slate-500">
                <LoaderCircle
                  size={20}
                  className="animate-spin text-violet-600"
                />
                {openingSet
                  ? "Opening your study set..."
                  : "Loading saved sets..."}
              </div>
            ) : savedSets.length === 0 ? (
              <div className="rounded-3xl border border-dashed border-slate-300 bg-white p-8 text-center">
                <div className="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-slate-100 text-slate-500">
                  <Layers3 size={27} />
                </div>

                <h4 className="font-bold text-slate-800">
                  No saved study sets yet
                </h4>

                <p className="mt-2 text-sm text-slate-500">
                  Generate your first flashcards and they will appear here.
                </p>
              </div>
            ) : (
              <div className="grid gap-4 md:grid-cols-2">
                {savedSets.map((set) => (
                  <button
                    key={set.id}
                    onClick={() => handleOpenSet(set.id)}
                    className="group flex w-full items-center gap-4 rounded-2xl border border-slate-200 bg-white p-5 text-left shadow-sm transition duration-300 hover:-translate-y-1 hover:border-violet-200 hover:shadow-lg hover:shadow-violet-100/50"
                  >
                    <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-violet-50 text-violet-600 transition group-hover:bg-violet-600 group-hover:text-white">
                      <BookOpen size={23} />
                    </div>

                    <div className="min-w-0 flex-1">
                      <h4 className="truncate font-bold text-slate-900">
                        {set.document_name}
                      </h4>

                      <p className="mt-1 text-xs capitalize text-slate-500">
                        {set.total_cards} cards · {set.difficulty}
                      </p>

                      <p className="mt-2 text-xs text-slate-400">
                        {new Date(set.created_at).toLocaleDateString()}
                      </p>
                    </div>

                    <ArrowRight
                      size={19}
                      className="shrink-0 text-slate-400 transition group-hover:translate-x-1 group-hover:text-violet-600"
                    />
                  </button>
                ))}
              </div>
            )}
          </section>
        )}
      </div>
    </AppLayout>
  );
}

export default FlashcardsPage;
