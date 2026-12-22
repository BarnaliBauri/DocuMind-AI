import { useEffect, useMemo, useState } from "react";
import {
  AlertCircle,
  ArrowLeft,
  ArrowRight,
  BookOpen,
  BrainCircuit,
  CheckCircle2,
  CircleHelp,
  Clock3,
  FileText,
  LoaderCircle,
  RotateCcw,
  Sparkles,
  Target,
  Trophy,
  XCircle,
  Zap,
} from "lucide-react";

import AppLayout from "../../components/layout/AppLayout";
import DocumentFileIcon from "../../components/documents/DocumentFileIcon";
import { getAllDocuments, type DocumentItem } from "../../services/api/documentService";
import {
  generateMCQs,
  submitMCQQuiz,
  type MCQGenerationResponse,
  type MCQResultResponse,
} from "../../services/api/mcqService";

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

function MCQPage() {
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [selectedDocument, setSelectedDocument] = useState("");
  const [questionCount, setQuestionCount] = useState(5);
  const [difficulty, setDifficulty] = useState<Difficulty>("medium");

  const [quiz, setQuiz] = useState<MCQGenerationResponse | null>(null);
  const [answers, setAnswers] = useState<Record<number, string>>({});
  const [currentQuestion, setCurrentQuestion] = useState(0);
  const [result, setResult] = useState<MCQResultResponse | null>(null);

  const [loadingDocuments, setLoadingDocuments] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;

    async function loadDocuments() {
      try {
        setLoadingDocuments(true);
        const response = await getAllDocuments();

        if (!active) return;

        const completedDocuments = response.filter(
          (document) => document.processing_status === "completed"
        );

        setDocuments(completedDocuments);

        if (completedDocuments.length > 0) {
          setSelectedDocument(completedDocuments[0].id);
        }
      } catch (err) {
        if (active) setError(getErrorMessage(err));
      } finally {
        if (active) setLoadingDocuments(false);
      }
    }

    loadDocuments();

    return () => {
      active = false;
    };
  }, []);

  const activeQuestion = quiz?.questions[currentQuestion];

  const answeredCount = useMemo(
    () => Object.keys(answers).length,
    [answers]
  );

  const progress = quiz
    ? ((currentQuestion + 1) / quiz.total_questions) * 100
    : 0;

  async function handleGenerate() {
    if (!selectedDocument) {
      setError("Please select a processed document first.");
      return;
    }

    try {
      setError("");
      setGenerating(true);
      setQuiz(null);
      setResult(null);
      setAnswers({});
      setCurrentQuestion(0);

      const response = await generateMCQs(
        selectedDocument,
        questionCount,
        difficulty
      );

      setQuiz(response);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setGenerating(false);
    }
  }

  function handleAnswer(option: string) {
    if (!activeQuestion || result) return;

    setAnswers((previous) => ({
      ...previous,
      [activeQuestion.id]: option,
    }));
  }

  async function handleSubmit() {
    if (!quiz) return;

    if (answeredCount !== quiz.total_questions) {
      setError(
        `Please answer all ${quiz.total_questions} questions before submitting.`
      );
      return;
    }

    try {
      setError("");
      setSubmitting(true);

      const response = await submitMCQQuiz(
        quiz.session_id,
        answers
      );

      setResult(response);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  }

  function handleReset() {
    setQuiz(null);
    setResult(null);
    setAnswers({});
    setCurrentQuestion(0);
    setError("");
  }

  return (
    <AppLayout
      title="AI MCQ Generator"
      description="Turn your documents into interactive AI-powered quizzes."
    >
      <div className="premium-workspace mx-auto w-full max-w-6xl space-y-7 pb-8 sm:space-y-8 sm:pb-12">

        {/* HERO */}
        <section className="relative overflow-hidden rounded-[1.5rem] sm:rounded-[2rem] bg-gradient-to-br from-slate-950 via-indigo-950 to-blue-900 p-8 text-white shadow-2xl shadow-indigo-950/15 md:p-10">
          <div className="pointer-events-none absolute -right-20 -top-24 h-72 w-72 rounded-full bg-blue-500/20 blur-3xl" />
          <div className="pointer-events-none absolute -bottom-28 left-1/3 h-72 w-72 rounded-full bg-violet-500/20 blur-3xl" />

          <div className="relative z-10 flex flex-col justify-between gap-8 md:flex-row md:items-center">
            <div className="max-w-2xl">
              <div className="mb-5 inline-flex items-center gap-2 rounded-full border border-white/15 bg-white/10 px-4 py-2 text-xs font-semibold tracking-wide text-indigo-100 backdrop-blur">
                <Sparkles size={14} />
                AI-POWERED LEARNING
              </div>

              <h2 className="text-3xl font-bold tracking-tight md:text-4xl">
                Test your knowledge.
                <span className="mt-1 block bg-gradient-to-r from-blue-300 to-violet-300 bg-clip-text text-transparent">
                  Master every concept.
                </span>
              </h2>

              <p className="mt-4 max-w-xl text-sm leading-7 text-slate-300 md:text-base">
                Generate personalized multiple-choice quizzes from your
                uploaded documents using your local AI model.
              </p>
            </div>

            <div className="flex h-28 w-28 shrink-0 items-center justify-center self-start rounded-3xl border border-white/15 bg-white/10 shadow-xl backdrop-blur md:self-center">
              <BrainCircuit size={58} className="text-blue-200" />
            </div>
          </div>

          <div className="relative z-10 mt-9 grid grid-cols-2 gap-3 md:grid-cols-3">
            <div className="rounded-2xl border border-white/10 bg-white/[0.07] p-4 backdrop-blur">
              <FileText className="mb-3 text-blue-300" size={20} />
              <p className="text-2xl font-bold">{documents.length}</p>
              <p className="mt-1 text-xs text-slate-300">Ready documents</p>
            </div>

            <div className="rounded-2xl border border-white/10 bg-white/[0.07] p-4 backdrop-blur">
              <CircleHelp className="mb-3 text-violet-300" size={20} />
              <p className="text-2xl font-bold">1–15</p>
              <p className="mt-1 text-xs text-slate-300">Questions per quiz</p>
            </div>

            <div className="col-span-2 rounded-2xl border border-white/10 bg-white/[0.07] p-4 backdrop-blur md:col-span-1">
              <Zap className="mb-3 text-amber-300" size={20} />
              <p className="text-2xl font-bold">Local AI</p>
              <p className="mt-1 text-xs text-slate-300">Powered by Ollama</p>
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
          <div className="premium-panel rounded-3xl border border-indigo-100/80 bg-white p-6 text-center shadow-sm md:p-8">
            <div className="mx-auto mb-5 flex h-16 w-16 items-center justify-center rounded-2xl bg-indigo-50">
              <LoaderCircle className="animate-spin text-indigo-600" size={32} />
            </div>

            <h3 className="text-xl font-bold text-slate-900">
              Creating your personalized quiz
            </h3>

            <p className="mx-auto mt-3 max-w-lg text-sm leading-6 text-slate-500">
              Your local AI model is analyzing the document and generating
              questions. This can take a couple of minutes on CPU-based systems.
              Please keep this page open.
            </p>

            <div className="mx-auto mt-6 h-1.5 max-w-xs overflow-hidden rounded-full bg-indigo-100">
              <div className="h-full w-1/2 animate-pulse rounded-full bg-indigo-600" />
            </div>
          </div>
        )}

        {/* QUIZ SETUP */}
        {!quiz && !generating && (
          <section className="premium-panel rounded-3xl border border-slate-200/80 bg-white p-6 shadow-sm transition-shadow duration-300 hover:shadow-md md:p-8">
            <div className="mb-7 flex items-center gap-3">
              <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-indigo-50 text-indigo-600">
                <BookOpen size={24} />
              </div>
              <div>
                <h3 className="text-xl font-bold text-slate-900">
                  Create your quiz
                </h3>
                <p className="mt-1 text-sm text-slate-500">
                  Customize your questions before generating.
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
                    <FileText className="mx-auto mb-3 text-slate-400" size={28} />
                    <p className="font-semibold text-slate-700">
                      No processed documents found
                    </p>
                    <p className="mt-1 text-sm text-slate-500">
                      Upload and process a document before creating a quiz.
                    </p>
                  </div>
                ) : (
                  <><select
                    value={selectedDocument}
                    onChange={(event) => setSelectedDocument(event.target.value)}
                    className="w-full rounded-xl border border-slate-200 bg-slate-50 px-4 py-3.5 text-sm text-slate-800 outline-none transition focus:border-indigo-500 focus:ring-4 focus:ring-indigo-100"
                  >
                    {documents.map((document) => (
                      <option key={document.id} value={document.id}>
                        {document.original_filename}
                      </option>
                    ))}
                  </select>
                  {documents.find((document) => document.id === selectedDocument) && (
                    <div className="mt-3 flex items-center gap-3 rounded-xl border border-slate-200 bg-white p-3">
                      <DocumentFileIcon
                        fileName={documents.find((document) => document.id === selectedDocument)?.original_filename}
                        size="sm"
                      />
                      <span className="min-w-0 truncate text-sm font-medium text-slate-700">
                        {documents.find((document) => document.id === selectedDocument)?.original_filename}
                      </span>
                    </div>
                  )}
                  </>
                )}
              </div>

              <div className="grid gap-7 md:grid-cols-2">
                <div>
                  <label className="mb-3 block text-sm font-semibold text-slate-700">
                    Number of questions
                  </label>

                  <div className="grid grid-cols-4 gap-2">
                    {[3, 5, 10, 15].map((count) => (
                      <button
                        key={count}
                        onClick={() => setQuestionCount(count)}
                        className={`rounded-xl border py-3 text-sm font-bold transition-all ${
                          questionCount === count
                            ? "border-indigo-600 bg-indigo-600 text-white shadow-lg shadow-indigo-200"
                            : "border-slate-200 bg-white text-slate-600 hover:border-indigo-300 hover:bg-indigo-50"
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
                              ? "border-indigo-600 bg-indigo-600 text-white shadow-lg shadow-indigo-200"
                              : "border-slate-200 bg-white text-slate-600 hover:border-indigo-300 hover:bg-indigo-50"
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
                <div>
                  <p className="font-semibold text-slate-800">
                    Ready to challenge yourself?
                  </p>
                  <p className="mt-1 text-sm text-slate-500">
                    {questionCount} questions · {difficulty} difficulty
                  </p>
                </div>

                <button
                  onClick={handleGenerate}
                  disabled={!selectedDocument || documents.length === 0}
                  className="inline-flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-indigo-600 to-blue-600 px-6 py-3.5 text-sm font-bold text-white shadow-lg shadow-indigo-200 transition hover:-translate-y-0.5 hover:shadow-xl disabled:cursor-not-allowed disabled:opacity-50"
                >
                  <Sparkles size={18} />
                  Generate Quiz
                  <ArrowRight size={17} />
                </button>
              </div>
            </div>
          </section>
        )}

        {/* ACTIVE QUIZ */}
        {quiz && !result && activeQuestion && (
          <section className="space-y-6 animate-[fadeInUp_0.4s_ease-out]">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <p className="text-sm font-semibold text-indigo-600">
                  YOUR AI QUIZ
                </p>
                <h3 className="mt-1 flex items-center gap-2 text-xl font-bold text-slate-900">
                  <DocumentFileIcon fileName={quiz.document_name} size="md" />
                  <span className="min-w-0 truncate">{quiz.document_name}</span>
                </h3>
              </div>

              <button
                onClick={handleReset}
                className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm font-semibold text-slate-600 transition hover:bg-slate-50"
              >
                <RotateCcw size={16} />
                Exit quiz
              </button>
            </div>

            <div className="premium-panel rounded-3xl border border-slate-200/80 bg-white p-6 shadow-sm transition-shadow duration-300 hover:shadow-md md:p-8">
              <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
                <span className="rounded-full bg-indigo-50 px-3 py-1.5 text-xs font-bold capitalize text-indigo-700">
                  {quiz.difficulty} difficulty
                </span>
                <span className="text-sm font-semibold text-slate-500">
                  Question {currentQuestion + 1} of {quiz.total_questions}
                </span>
              </div>

              <div className="mb-8 h-2 overflow-hidden rounded-full bg-slate-100">
                <div
                  className="h-full rounded-full bg-gradient-to-r from-indigo-600 to-blue-500 transition-all duration-500"
                  style={{ width: `${progress}%` }}
                />
              </div>

              <div className="mb-8">
                <p className="mb-3 text-xs font-bold uppercase tracking-widest text-indigo-500">
                  Question {String(currentQuestion + 1).padStart(2, "0")}
                </p>
                <h4 className="text-xl font-bold leading-relaxed text-slate-900 md:text-2xl">
                  {activeQuestion.question}
                </h4>
              </div>

              <div className="space-y-3">
                {Object.entries(activeQuestion.options).map(([key, value]) => {
                  const selected = answers[activeQuestion.id] === key;

                  return (
                    <button
                      key={key}
                      onClick={() => handleAnswer(key)}
                      className={`group flex w-full items-center gap-4 rounded-2xl border p-4 text-left transition-all duration-200 ${
                        selected
                          ? "border-indigo-500 bg-indigo-50 shadow-md shadow-indigo-100"
                          : "border-slate-200 bg-white hover:border-indigo-300 hover:bg-slate-50"
                      }`}
                    >
                      <span
                        className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-xl text-sm font-bold transition ${
                          selected
                            ? "bg-indigo-600 text-white"
                            : "bg-slate-100 text-slate-600 group-hover:bg-indigo-100 group-hover:text-indigo-700"
                        }`}
                      >
                        {key}
                      </span>

                      <span className="flex-1 text-sm font-medium leading-6 text-slate-700">
                        {value}
                      </span>

                      {selected && (
                        <CheckCircle2
                          size={20}
                          className="shrink-0 text-indigo-600"
                        />
                      )}
                    </button>
                  );
                })}
              </div>

              <div className="mt-8 flex flex-col justify-between gap-4 border-t border-slate-100 pt-6 sm:flex-row sm:items-center">
                <p className="text-sm text-slate-500">
                  {answeredCount} of {quiz.total_questions} answered
                </p>

                <div className="flex gap-3">
                  <button
                    onClick={() =>
                      setCurrentQuestion((previous) => previous - 1)
                    }
                    disabled={currentQuestion === 0}
                    className="inline-flex items-center gap-2 rounded-xl border border-slate-200 px-4 py-3 text-sm font-semibold text-slate-600 transition hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-40"
                  >
                    <ArrowLeft size={16} />
                    Previous
                  </button>

                  {currentQuestion < quiz.total_questions - 1 ? (
                    <button
                      onClick={() =>
                        setCurrentQuestion((previous) => previous + 1)
                      }
                      className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-5 py-3 text-sm font-bold text-white transition hover:bg-indigo-700"
                    >
                      Next
                      <ArrowRight size={16} />
                    </button>
                  ) : (
                    <button
                      onClick={handleSubmit}
                      disabled={submitting || answeredCount !== quiz.total_questions}
                      className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-indigo-600 to-blue-600 px-5 py-3 text-sm font-bold text-white shadow-lg shadow-indigo-200 transition hover:-translate-y-0.5 disabled:cursor-not-allowed disabled:opacity-50"
                    >
                      {submitting ? (
                        <LoaderCircle size={17} className="animate-spin" />
                      ) : (
                        <CheckCircle2 size={17} />
                      )}
                      {submitting ? "Submitting..." : "Submit Quiz"}
                    </button>
                  )}
                </div>
              </div>
            </div>
          </section>
        )}

        {/* RESULTS */}
        {result && (
          <section className="space-y-6 animate-[fadeInUp_0.5s_ease-out]">
            <div className="overflow-hidden rounded-3xl bg-gradient-to-br from-slate-950 via-indigo-950 to-blue-900 p-8 text-center text-white shadow-xl md:p-10">
              <div className="mx-auto mb-4 flex h-16 w-16 items-center justify-center rounded-2xl bg-white/10">
                <Trophy size={34} className="text-amber-300" />
              </div>

              <p className="text-sm font-semibold uppercase tracking-widest text-indigo-200">
                Quiz completed
              </p>

              <h3 className="mt-3 text-4xl font-bold md:text-5xl">
                {result.percentage}%
              </h3>

              <p className="mt-3 text-slate-300">
                You answered {result.score} out of {result.total_questions}{" "}
                questions correctly.
              </p>

              <div className="mx-auto mt-7 grid max-w-md grid-cols-2 gap-3">
                <div className="rounded-2xl border border-white/10 bg-white/10 p-4">
                  <Target className="mx-auto mb-2 text-emerald-300" size={22} />
                  <p className="text-2xl font-bold">{result.score}</p>
                  <p className="mt-1 text-xs text-slate-300">Correct answers</p>
                </div>
                <div className="rounded-2xl border border-white/10 bg-white/10 p-4">
                  <Clock3 className="mx-auto mb-2 text-rose-300" size={22} />
                  <p className="text-2xl font-bold">
                    {result.total_questions - result.score}
                  </p>
                  <p className="mt-1 text-xs text-slate-300">Incorrect answers</p>
                </div>
              </div>

              <button
                onClick={handleReset}
                className="mt-8 inline-flex items-center gap-2 rounded-xl bg-white px-6 py-3 font-bold text-indigo-700 transition hover:-translate-y-0.5 hover:bg-indigo-50"
              >
                <RotateCcw size={17} />
                Create another quiz
              </button>
            </div>

            <div>
              <h3 className="mb-4 text-xl font-bold text-slate-900">
                Answer review
              </h3>

              <div className="space-y-4">
                {result.results.map((item, index) => (
                  <div
                    key={item.id}
                    className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm md:p-6"
                  >
                    <div className="mb-4 flex items-start gap-3">
                      {item.is_correct ? (
                        <CheckCircle2
                          className="mt-0.5 shrink-0 text-emerald-600"
                          size={21}
                        />
                      ) : (
                        <XCircle
                          className="mt-0.5 shrink-0 text-red-500"
                          size={21}
                        />
                      )}

                      <div>
                        <p className="text-xs font-bold uppercase tracking-wide text-slate-400">
                          Question {index + 1}
                        </p>
                        <h4 className="mt-1 font-bold leading-6 text-slate-900">
                          {item.question}
                        </h4>
                      </div>
                    </div>

                    <div className="space-y-2">
                      {Object.entries(item.options).map(([key, value]) => {
                        const isCorrect = key === item.correct_answer;
                        const isSelected = key === item.selected_answer;

                        return (
                          <div
                            key={key}
                            className={`flex items-start gap-3 rounded-xl border p-3 text-sm ${
                              isCorrect
                                ? "border-emerald-200 bg-emerald-50 text-emerald-800"
                                : isSelected
                                  ? "border-red-200 bg-red-50 text-red-800"
                                  : "border-slate-100 bg-slate-50 text-slate-600"
                            }`}
                          >
                            <span className="font-bold">{key}.</span>
                            <span className="flex-1">{value}</span>
                            {isCorrect && (
                              <CheckCircle2 size={17} className="shrink-0" />
                            )}
                            {isSelected && !isCorrect && (
                              <XCircle size={17} className="shrink-0" />
                            )}
                          </div>
                        );
                      })}
                    </div>

                    <div className="mt-4 rounded-xl bg-blue-50 p-4">
                      <p className="mb-1 text-xs font-bold uppercase tracking-wide text-blue-700">
                        AI explanation
                      </p>
                      <p className="text-sm leading-6 text-blue-900">
                        {item.explanation}
                      </p>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </section>
        )}
      </div>
    </AppLayout>
  );
}

export default MCQPage;

