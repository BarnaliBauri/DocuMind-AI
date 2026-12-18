
import apiClient from "./client";

export type ExtractionCategory =
  | "people"
  | "organizations"
  | "locations"
  | "dates_and_events"
  | "technical_concepts"
  | "key_facts"
  | "numerical_values";

export interface ExtractedInformationItem {
  value: string;
  category: string;
  description: string;
  source_page: number | null;
  source_chunk: number | null;
  confidence: number;
}

export type ExtractedInformation = Record<
  string,
  ExtractedInformationItem[]
>;

export interface InformationExtractionResponse {
  document_id: string;
  document_name: string;
  total_items: number;
  extracted_information: ExtractedInformation;
}

export async function extractDocumentInformation(
  documentId: string,
  categories: ExtractionCategory[]
): Promise<InformationExtractionResponse> {
  const response =
    await apiClient.post<InformationExtractionResponse>(
      "/api/extraction/extract",
      {
        document_id: documentId,
        categories,
      },
      {
        timeout: 360000,
      }
    );

  return response.data;
}