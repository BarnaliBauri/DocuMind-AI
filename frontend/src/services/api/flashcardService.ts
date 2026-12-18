import apiClient from "./client";

export interface Flashcard {
  id?: number;
  question: string;
  answer: string;
  card_order?: number;
}

export interface FlashcardSet {
  id: string;
  document_id: string;
  document_name: string;
  difficulty: string;
  total_cards: number;
  created_at: string;
}

export interface FlashcardGenerationResponse {
  set_id: string;
  document_id: string;
  document_name: string;
  difficulty: string;
  total_cards: number;
  cards: Flashcard[];
}

export interface FlashcardSetResponse {
  set_id: string;
  document_id: string;
  document_name: string;
  difficulty: string;
  total_cards: number;
  created_at: string;
  cards: Flashcard[];
}

export async function generateFlashcards(
  documentId: string,
  cardCount: number,
  difficulty: string
): Promise<FlashcardGenerationResponse> {
  const response = await apiClient.post<FlashcardGenerationResponse>(
    "/api/flashcards/generate",
    {
      document_id: documentId,
      card_count: cardCount,
      difficulty,
    },
    {
      timeout: 360000,
    }
  );

  return response.data;
}

export async function getFlashcardSets(): Promise<FlashcardSet[]> {
  const response = await apiClient.get<{ sets: FlashcardSet[] }>(
    "/api/flashcards/sets"
  );

  return response.data.sets;
}

export async function getFlashcardSet(
  setId: string
): Promise<FlashcardSetResponse> {
  const response = await apiClient.get<FlashcardSetResponse>(
    `/api/flashcards/${setId}`
  );

  return response.data;
}
