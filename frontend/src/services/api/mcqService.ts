import apiClient from "./client";

export interface MCQQuestion {
  id: number;
  question: string;
  options: Record<string, string>;
}

export interface MCQGenerationResponse {
  session_id: string;
  document_id: string;
  document_name: string;
  difficulty: string;
  total_questions: number;
  questions: MCQQuestion[];
}

export interface MCQQuizResponse {
  session_id: string;
  document_id: string;
  difficulty: string;
  total_questions: number;
  questions: MCQQuestion[];
}

export interface MCQResultQuestion extends MCQQuestion {
  selected_answer: string | null;
  correct_answer: string;
  is_correct: boolean;
  explanation: string;
}

export interface MCQResultResponse {
  session_id: string;
  score: number;
  total_questions: number;
  percentage: number;
  results: MCQResultQuestion[];
}

export async function generateMCQs(
  documentId: string,
  questionCount: number,
  difficulty: string
): Promise<MCQGenerationResponse> {
  const response = await apiClient.post<MCQGenerationResponse>(
    "/api/mcq/generate",
    {
      document_id: documentId,
      question_count: questionCount,
      difficulty,
    },
    {
      timeout: 360000,
    }
  );

  return response.data;
}

export async function getMCQQuiz(
  sessionId: string
): Promise<MCQQuizResponse> {
  const response = await apiClient.get<MCQQuizResponse>(
    `/api/mcq/${sessionId}`
  );

  return response.data;
}

export async function submitMCQQuiz(
  sessionId: string,
  answers: Record<number, string>
): Promise<MCQResultResponse> {
  const response = await apiClient.post<MCQResultResponse>(
    `/api/mcq/${sessionId}/submit`,
    {
      answers,
    }
  );

  return response.data;
}
