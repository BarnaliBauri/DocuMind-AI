
import apiClient from "./client";

export interface SearchResult {
  document_id: string;
  document_name: string;
  text: string;
  similarity_score: number;
  page_number: number | null;
  chunk_index: number;
}

export interface SemanticSearchResponse {
  query: string;
  total_results: number;
  top_k: number;
  min_similarity: number;
  results: SearchResult[];
}

export interface SemanticSearchRequest {
  query: string;
  top_k?: number;
  min_similarity?: number;
}

export async function searchDocuments(
  request: SemanticSearchRequest
): Promise<SemanticSearchResponse> {
  const response = await apiClient.post<SemanticSearchResponse>(
    "/api/search/",
    {
      query: request.query,
      top_k: request.top_k ?? 5,
      min_similarity: request.min_similarity ?? 0.30,
    }
  );

  return response.data;
}