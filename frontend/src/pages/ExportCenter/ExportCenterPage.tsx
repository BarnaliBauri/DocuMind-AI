import { useCallback, useEffect, useState } from "react";
import type { ReactNode } from "react";
import {
  Download,
  FileText,
  FileJson,
  FileSpreadsheet,
  RefreshCw,
  LoaderCircle,
  AlertCircle,
  BookOpen,
  ClipboardCheck,
  Sparkles,
} from "lucide-react";

import AppLayout from "../../components/layout/AppLayout";
import {
  getSummaryHistory,
  getMCQHistory,
  getMCQExportData,
  type SummaryHistoryItem,
  type MCQHistoryItem,
} from "../../services/api/exportCenterService";
import {
  getFlashcardSets,
  getFlashcardSet,
  type FlashcardSet,
} from "../../services/api/flashcardService";
import {
  exportJSON,
  exportCSV,
  exportMarkdown,
  exportPDF,
} from "../../services/export/exportService";

function ExportCenterPage() {
  const [summaries, setSummaries] = useState<SummaryHistoryItem[]>([]);
  const [quizzes, setQuizzes] = useState<MCQHistoryItem[]>([]);
  const [flashcardSets, setFlashcardSets] = useState<FlashcardSet[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [exporting, setExporting] = useState<Set<string>>(new Set());

  const loadHistory = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const results = await Promise.allSettled([
        getSummaryHistory(),
        getMCQHistory(),
        getFlashcardSets(),
      ]);

      const failures: string[] = [];

      if (results[0].status === "fulfilled") {
        setSummaries(results[0].value);
      } else {
        console.error("Failed to load summary history:", results[0].reason);
        failures.push("Summaries could not be loaded.");
      }

      if (results[1].status === "fulfilled") {
        setQuizzes(results[1].value);
      } else {
        console.error("Failed to load MCQ history:", results[1].reason);
        failures.push("MCQ history could not be loaded.");
      }

      if (results[2].status === "fulfilled") {
        setFlashcardSets(results[2].value);
      } else {
        console.error("Failed to load flashcard sets:", results[2].reason);
        failures.push("Flashcard sets could not be loaded.");
      }

      setError(failures.join(" "));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadHistory();
  }, [loadHistory]);

  const runExport = async (
    key: string,
    action: () => Promise<void> | void
  ) => {
    setExporting(current => new Set(current).add(key));
    setError("");

    try {
      await action();
    } catch (err) {
      console.error("Export failed:", err);
      setError(
        err instanceof Error
          ? err.message
          : "Export failed. Please try again."
      );
    } finally {
      setExporting(current => {
        const next = new Set(current);
        next.delete(key);
        return next;
      });
    }
  };

  const exportSummary = (
    summary: SummaryHistoryItem,
    format: "markdown" | "pdf"
  ) => {
    if (summary.status !== "completed" || !summary.summary) {
      setError("Only completed summaries can be exported.");
      return;
    }

    const filename = `${summary.document_name}_summary`;
    const title = `Summary - ${summary.document_name}`;

    if (format === "markdown") {
      exportMarkdown(summary.summary, filename);
    } else {
      exportPDF(title, summary.summary);
    }
  };

  const exportQuiz = async (
    quiz: MCQHistoryItem,
    format: "json" | "csv" | "markdown"
  ) => {
    const data = await getMCQExportData(quiz.id);
    const filename = `${quiz.document_name}_mcq`;

    if (format === "json") {
      exportJSON(data, filename);
      return;
    }

    if (format === "csv") {
      exportCSV(
        [
          "Question",
          "Options",
          "Correct Answer",
          "Explanation",
          "Selected Answer",
          "Correct",
        ],
        data.questions.map(question => [
          question.question,
          Object.entries(question.options)
            .map(([key, value]) => `${key}: ${value}`)
            .join(" | "),
          question.correct_answer,
          question.explanation,
          question.selected_answer,
          question.is_correct == null
            ? ""
            : question.is_correct ? "Yes" : "No",
        ]),
        filename
      );
      return;
    }

    const markdown = [
      `# MCQ Quiz - ${data.session.document_name}`,
      "",
      `Difficulty: ${data.session.difficulty}`,
      `Questions: ${data.questions.length}`,
      "",
      ...data.questions.flatMap((question, index) => [
        `## ${index + 1}. ${question.question}`,
        "",
        ...Object.entries(question.options).map(
          ([key, value]) => `- **${key}:** ${value}`
        ),
        "",
        `**Correct answer:** ${question.correct_answer}`,
        "",
        `**Explanation:** ${question.explanation}`,
        "",
        `**Selected answer:** ${question.selected_answer ?? "Not answered"}`,
        "",
      ]),
    ].join("\n");

    exportMarkdown(markdown, filename);
  };

  const exportFlashcards = async (
    set: FlashcardSet,
    format: "json" | "csv" | "markdown"
  ) => {
    const data = await getFlashcardSet(set.id);
    const filename = `${data.document_name}_flashcards`;

    if (format === "json") {
      exportJSON(data, filename);
      return;
    }

    if (format === "csv") {
      exportCSV(
        ["Question", "Answer"],
        data.cards.map(card => [card.question, card.answer]),
        filename
      );
      return;
    }

    const markdown = [
      `# Flashcards - ${data.document_name}`,
      "",
      `Difficulty: ${data.difficulty}`,
      `Total cards: ${data.total_cards}`,
      "",
      ...data.cards.flatMap((card, index) => [
        `## Card ${index + 1}`,
        "",
        `**Question:** ${card.question}`,
        "",
        `**Answer:** ${card.answer}`,
        "",
      ]),
    ].join("\n");

    exportMarkdown(markdown, filename);
  };

  const formatDate = (value: string) => {
    const date = new Date(value);
    return Number.isNaN(date.getTime())
      ? "Date unavailable"
      : date.toLocaleString();
  };

  const statusStyle = (status: string) => {
    if (status === "completed" || status === "submitted") {
      return "bg-emerald-50 text-emerald-700";
    }
    if (status === "failed") {
      return "bg-red-50 text-red-700";
    }
    return "bg-amber-50 text-amber-700";
  };

  const ExportButton = ({
    label,
    icon,
    onClick,
    disabled = false,
    loading = false,
  }: {
    label: string;
    icon: ReactNode;
    onClick: () => void;
    disabled?: boolean;
    loading?: boolean;
  }) => (
    <button
      type="button"
      onClick={onClick}
      disabled={disabled || loading || (exporting.size > 0 && !loading)}
      className="inline-flex items-center gap-2 rounded-lg border border-slate-200 px-3 py-2 text-sm font-medium text-slate-700 transition hover:border-blue-300 hover:bg-blue-50 hover:text-blue-700 disabled:cursor-not-allowed disabled:opacity-50"
    >
      {loading ? (
        <LoaderCircle size={15} className="animate-spin" />
      ) : (
        icon
      )}
      {label}
    </button>
  );

  return (
    <AppLayout
      title="Export Center"
      description="Download and manage your generated learning and research outputs."
    >
      <div className="premium-workspace mx-auto w-full max-w-6xl space-y-7 sm:space-y-8">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-xl font-semibold text-slate-900">
              Your generated outputs
            </h2>
            <p className="mt-1 text-sm text-slate-500">
              Export summaries, quizzes and flashcards in convenient formats.
            </p>
          </div>

          <button
            type="button"
            onClick={() => void loadHistory()}
            disabled={loading}
            className="inline-flex items-center gap-2 rounded-lg border border-slate-200 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
          >
            <RefreshCw size={16} className={loading ? "animate-spin" : ""} />
            Refresh
          </button>
        </div>

        {error && (
          <div className="flex items-start gap-3 rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
            <AlertCircle size={18} className="mt-0.5 shrink-0" />
            {error}
          </div>
        )}

        {loading ? (
          <div className="flex items-center justify-center gap-3 rounded-xl border border-slate-200 bg-white p-12 text-slate-500">
            <LoaderCircle size={22} className="animate-spin" />
            Loading your export history...
          </div>
        ) : (
          <>
            <section className="space-y-4">
              <div className="flex items-center gap-3">
                <div className="rounded-lg bg-violet-100 p-2 text-violet-700">
                  <Sparkles size={20} />
                </div>
                <div>
                  <h3 className="font-semibold text-slate-900">Summaries</h3>
                  <p className="text-sm text-slate-500">
                    Export completed document summaries.
                  </p>
                </div>
              </div>

              {summaries.length === 0 ? (
                <EmptyState message="No summary history yet." />
              ) : (
                <div className="space-y-3">
                  {summaries.map(summary => (
                    <div
                      key={summary.id}
                      className="flex flex-wrap items-center justify-between gap-4 premium-panel rounded-xl border border-slate-200/80 bg-white p-4 shadow-sm transition-shadow duration-300 hover:shadow-md"
                    >
                      <div className="min-w-0">
                        <p className="truncate font-medium text-slate-900">
                          {summary.document_name}
                        </p>
                        <p className="mt-1 text-xs text-slate-500">
                          {formatDate(summary.created_at)} · {summary.progress}% complete
                        </p>
                        <span className={`mt-2 inline-flex rounded-full px-2.5 py-1 text-xs font-medium ${statusStyle(summary.status)}`}>
                          {summary.status}
                        </span>
                      </div>

                      <div className="flex flex-wrap gap-2">
                        <ExportButton
                          label="Markdown"
                          icon={<FileText size={15} />}
                          disabled={summary.status !== "completed" || !summary.summary}
                          loading={exporting.has(`${summary.id}-markdown`)}
                          onClick={() => void runExport(`${summary.id}-markdown`, () => exportSummary(summary, "markdown"))}
                        />
                        <ExportButton
                          label="PDF"
                          icon={<Download size={15} />}
                          disabled={summary.status !== "completed" || !summary.summary}
                          loading={exporting.has(`${summary.id}-pdf`)}
                          onClick={() => void runExport(`${summary.id}-pdf`, () => exportSummary(summary, "pdf"))}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </section>

            <section className="space-y-4">
              <div className="flex items-center gap-3">
                <div className="rounded-lg bg-blue-100 p-2 text-blue-700">
                  <ClipboardCheck size={20} />
                </div>
                <div>
                  <h3 className="font-semibold text-slate-900">MCQ quizzes</h3>
                  <p className="text-sm text-slate-500">
                    Export questions, answer keys and explanations.
                  </p>
                </div>
              </div>

              {quizzes.length === 0 ? (
                <EmptyState message="No MCQ history yet." />
              ) : (
                <div className="space-y-3">
                  {quizzes.map(quiz => (
                    <div
                      key={quiz.id}
                      className="flex flex-wrap items-center justify-between gap-4 premium-panel rounded-xl border border-slate-200/80 bg-white p-4 shadow-sm transition-shadow duration-300 hover:shadow-md"
                    >
                      <div className="min-w-0">
                        <p className="truncate font-medium text-slate-900">
                          {quiz.document_name}
                        </p>
                        <p className="mt-1 text-xs text-slate-500">
                          {quiz.difficulty} · {quiz.total_questions} questions · {formatDate(quiz.created_at)}
                        </p>
                        <span className={`mt-2 inline-flex rounded-full px-2.5 py-1 text-xs font-medium ${statusStyle(quiz.status)}`}>
                          {quiz.status}
                        </span>
                      </div>

                      <div className="flex flex-wrap gap-2">
                        <ExportButton
                          label="JSON"
                          icon={<FileJson size={15} />}
                          loading={exporting.has(`${quiz.id}-json`)}
                          onClick={() => void runExport(`${quiz.id}-json`, () => exportQuiz(quiz, "json"))}
                        />
                        <ExportButton
                          label="CSV"
                          icon={<FileSpreadsheet size={15} />}
                          loading={exporting.has(`${quiz.id}-csv`)}
                          onClick={() => void runExport(`${quiz.id}-csv`, () => exportQuiz(quiz, "csv"))}
                        />
                        <ExportButton
                          label="Markdown"
                          icon={<FileText size={15} />}
                          loading={exporting.has(`${quiz.id}-markdown`)}
                          onClick={() => void runExport(`${quiz.id}-markdown`, () => exportQuiz(quiz, "markdown"))}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </section>

            <section className="space-y-4">
              <div className="flex items-center gap-3">
                <div className="rounded-lg bg-emerald-100 p-2 text-emerald-700">
                  <BookOpen size={20} />
                </div>
                <div>
                  <h3 className="font-semibold text-slate-900">Flashcard sets</h3>
                  <p className="text-sm text-slate-500">
                    Export saved flashcards for offline study.
                  </p>
                </div>
              </div>

              {flashcardSets.length === 0 ? (
                <EmptyState message="No saved flashcard sets yet." />
              ) : (
                <div className="space-y-3">
                  {flashcardSets.map(set => (
                    <div
                      key={set.id}
                      className="flex flex-wrap items-center justify-between gap-4 premium-panel rounded-xl border border-slate-200/80 bg-white p-4 shadow-sm transition-shadow duration-300 hover:shadow-md"
                    >
                      <div className="min-w-0">
                        <p className="truncate font-medium text-slate-900">
                          {set.document_name}
                        </p>
                        <p className="mt-1 text-xs text-slate-500">
                          {set.difficulty} · {set.total_cards} cards · {formatDate(set.created_at)}
                        </p>
                      </div>

                      <div className="flex flex-wrap gap-2">
                        <ExportButton
                          label="JSON"
                          icon={<FileJson size={15} />}
                          loading={exporting.has(`${set.id}-json`)}
                          onClick={() => void runExport(`${set.id}-json`, () => exportFlashcards(set, "json"))}
                        />
                        <ExportButton
                          label="CSV"
                          icon={<FileSpreadsheet size={15} />}
                          loading={exporting.has(`${set.id}-csv`)}
                          onClick={() => void runExport(`${set.id}-csv`, () => exportFlashcards(set, "csv"))}
                        />
                        <ExportButton
                          label="Markdown"
                          icon={<FileText size={15} />}
                          loading={exporting.has(`${set.id}-markdown`)}
                          onClick={() => void runExport(`${set.id}-markdown`, () => exportFlashcards(set, "markdown"))}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </section>

            <div className="rounded-2xl border border-slate-200/80 bg-slate-50/80 p-5 text-sm leading-6 text-slate-600">
              <strong className="text-slate-800">About other analysis exports:</strong>
              {" "}Comparison and Information Extraction results are generated on their respective pages. Their export actions will remain available there; only saved history is listed in this center.
            </div>
          </>
        )}
      </div>
    </AppLayout>
  );
}

function EmptyState({ message }: { message: string }) {
  return (
    <div className="rounded-2xl border border-dashed border-slate-300 bg-slate-50/70 p-8 text-center text-sm text-slate-500">
      {message}
    </div>
  );
}

export default ExportCenterPage;


