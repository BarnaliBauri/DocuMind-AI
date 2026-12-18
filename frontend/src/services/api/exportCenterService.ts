import apiClient from "./client";

export interface SummaryHistoryItem {
  id: string;
  user_id: string;
  document_id: string;
  document_name: string;
  status: "pending" | "processing" | "completed" | "failed";
  progress: number;
  summary: string | null;
  error: string | null;
  created_at: string;
  updated_at: string;
}

export interface MCQHistoryItem {
  id: string;
  document_id: string;
  document_name: string;
  difficulty: string;
  total_questions: number;
  status: "active" | "submitted";
  score: number | null;
  created_at: string;
  submitted_at: string | null;
}

export interface MCQExportData {
  session: MCQHistoryItem;
  questions: {
    id: number;
    question: string;
    options: Record<string, string>;
    correct_answer: string;
    explanation: string;
    selected_answer: string | null;
    is_correct: boolean | null;
  }[];
}

export async function getSummaryHistory(): Promise<SummaryHistoryItem[]> {
  const response = await apiClient.get<{ jobs: SummaryHistoryItem[] }>(
    "/api/summarization/jobs"
  );

  return response.data.jobs;
}

export async function getMCQHistory(): Promise<MCQHistoryItem[]> {
  const response = await apiClient.get<{ sessions: MCQHistoryItem[] }>(
    "/api/mcq/sessions"
  );

  return response.data.sessions;
}

export async function getMCQExportData(
  sessionId: string
): Promise<MCQExportData> {
  const response = await apiClient.get<MCQExportData>(
    `/api/mcq/${encodeURIComponent(sessionId)}/export`
  );

  return response.data;
}
