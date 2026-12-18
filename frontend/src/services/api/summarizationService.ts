
import apiClient from "./client";


export interface SummaryJobResponse {
  id: string;
  user_id: string;
  document_id: string;
  status: "pending" | "processing" | "completed" | "failed";
  progress: number;
  summary: string | null;
  error: string | null;
  created_at: string;
  updated_at: string;
}


export interface StartSummaryResponse {
  job_id: string;
  document_id: string;
  status: "pending" | "processing" | "completed" | "failed";
  progress: number;
  message: string;
}


/**
 * Start a document summarization job.
 * The API returns immediately with a job ID.
 */
export async function startDocumentSummary(
  documentId: string
): Promise<StartSummaryResponse> {
  const response = await apiClient.post<StartSummaryResponse>(
    "/api/summarization/generate",
    {
      document_id: documentId,
    }
  );

  return response.data;
}


/**
 * Retrieve the current status and result of a summary job.
 */
export async function getSummaryJob(
  jobId: string
): Promise<SummaryJobResponse> {
  const response = await apiClient.get<SummaryJobResponse>(
    `/api/summarization/jobs/${jobId}`
  );

  return response.data;
}