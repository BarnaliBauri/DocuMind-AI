
import apiClient from "./client";

export interface DocumentComparisonRequest {
  document_ids: string[];
}

export interface ComparedDocument {
  document_id: string;
  document_name: string;
  pages: number;
}

export interface DocumentComparisonResponse {
  documents: ComparedDocument[];
  comparison: string;
  analyzed_chunks: number;
}

export async function compareDocuments(
  documentIds: string[]
): Promise<DocumentComparisonResponse> {
  const response = await apiClient.post<DocumentComparisonResponse>(
    "/api/comparison/compare",
    {
      document_ids: documentIds,
    },
    {
      timeout: 360000,
    }
  );

  return response.data;
}