import apiClient from "./client";

export interface Collection {
  id: string;
  user_id: string;
  name: string;
  description: string;
  created_at: string;
  updated_at: string;
  document_count: number;
}

export interface CollectionDocument {
  id: string;
  original_filename: string;
  file_type: string;
  file_size: number;
  total_pages: number;
  total_chunks: number;
  processing_status: string;
  uploaded_at: string;
  collection_added_at: string;
}

export interface CollectionPayload {
  name: string;
  description: string;
}

export async function getCollections(): Promise<Collection[]> {
  const response = await apiClient.get<Collection[]>("/api/collections/");
  return response.data;
}

export async function createCollection(
  payload: CollectionPayload
): Promise<Collection> {
  const response = await apiClient.post<Collection>(
    "/api/collections/",
    payload
  );
  return response.data;
}

export async function updateCollection(
  collectionId: string,
  payload: CollectionPayload
): Promise<Collection> {
  const response = await apiClient.patch<Collection>(
    `/api/collections/${collectionId}`,
    payload
  );
  return response.data;
}

export async function deleteCollection(
  collectionId: string
): Promise<void> {
  await apiClient.delete(`/api/collections/${collectionId}`);
}

export async function getCollectionDocuments(
  collectionId: string,
  search?: string
): Promise<CollectionDocument[]> {
  const response = await apiClient.get<CollectionDocument[]>(
    `/api/collections/${collectionId}/documents`,
    { params: { search: search || undefined } }
  );
  return response.data;
}

export async function addDocumentToCollection(
  collectionId: string,
  documentId: string
): Promise<void> {
  await apiClient.post(
    `/api/collections/${collectionId}/documents`,
    { document_id: documentId }
  );
}

export async function removeDocumentFromCollection(
  collectionId: string,
  documentId: string
): Promise<void> {
  await apiClient.delete(
    `/api/collections/${collectionId}/documents/${documentId}`
  );
}
