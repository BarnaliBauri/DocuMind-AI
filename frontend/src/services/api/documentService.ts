
import apiClient from "./client";

export interface DocumentItem {
  id: string;
  original_filename: string;
  file_type: string;
  file_size: number;
  total_pages: number;
  total_chunks: number;
  processing_status: string;
  uploaded_at: string;
}

export interface DocumentsResponse {
  total_documents: number;
  current_page: number;
  page_size: number;
  total_pages: number;
  documents: DocumentItem[];
}

export async function getAllDocuments(): Promise<DocumentItem[]> {
  const pageSize = 10;
  let currentPage = 1;
  let totalPages = 1;

  const allDocuments: DocumentItem[] = [];

  do {
    const response = await apiClient.get<DocumentsResponse>(
      "/api/documents/",
      {
        params: {
          page: currentPage,
          page_size: pageSize,
          sort_by: "uploaded_at",
          sort_order: "desc",
        },
      }
    );

    allDocuments.push(...response.data.documents);

    totalPages = Math.max(response.data.total_pages, 1);
    currentPage += 1;

  } while (currentPage <= totalPages);

  return allDocuments;
}