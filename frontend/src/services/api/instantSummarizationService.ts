
import apiClient from "./client";

export interface InstantSummaryResponse {
  document_id: string;
  summary: string;
  summary_type: "instant_extractive";
  total_chunks: number;
  message: string;
}

export async function generateInstantSummary(
  documentId: string,
  maxSentences: number = 8
): Promise<InstantSummaryResponse> {
  const response = await apiClient.post<InstantSummaryResponse>(
    "/api/instant-summarization/generate",
    {
      document_id: documentId,
      max_sentences: maxSentences,
    }
  );

  return response.data;
}