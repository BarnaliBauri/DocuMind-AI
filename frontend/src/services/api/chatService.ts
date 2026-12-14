
import apiClient from "./client";

export interface ChatSource {
  document_id: string;
  document_name: string;
  page_number: number | null;
  chunk_index: number;
  similarity_score: number;
}

export interface ChatMessage {
  id: number;
  conversation_id: string;
  role: "user" | "assistant";
  content: string;
  created_at: string;
}

export interface ConversationResponse {
  conversation_id: string;
  created_at: string;
  updated_at: string;
}

export interface ConversationHistoryResponse {
  conversation_id: string;
  messages: ChatMessage[];
}

export interface RAGResponse {
  conversation_id: string;
  question: string;
  answer: string;
  sources: ChatSource[];
  total_sources: number;
}

export interface AskQuestionRequest {
  question: string;
  conversation_id?: string | null;
  top_k?: number;
  min_similarity?: number;

  // Undefined means all accessible documents.
  // An array restricts retrieval to those documents.
  document_ids?: string[];
}

export async function createConversation(): Promise<ConversationResponse> {
  const response = await apiClient.post<ConversationResponse>(
    "/api/rag/conversations"
  );

  return response.data;
}

export async function getConversationHistory(
  conversationId: string
): Promise<ConversationHistoryResponse> {
  const response = await apiClient.get<ConversationHistoryResponse>(
    `/api/rag/conversations/${conversationId}`
  );

  return response.data;
}

export async function askQuestion(
  request: AskQuestionRequest
): Promise<RAGResponse> {
  const response = await apiClient.post<RAGResponse>(
    "/api/rag/ask",
    {
      question: request.question,
      conversation_id: request.conversation_id ?? null,
      top_k: request.top_k ?? 5,
      min_similarity: request.min_similarity ?? 0.30,
      document_ids: request.document_ids ?? null,
    }
  );

  return response.data;
}