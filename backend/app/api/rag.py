
import httpx

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field

from app.core.dependencies import get_current_user

from app.services.rag_service import generate_rag_answer

from app.repositories.collection_repository import (
    get_collection_by_id,
    get_collection_document_ids
)

from app.repositories.document_repository import get_all_documents

from app.repositories.conversation_repository import (
    get_user_conversations
)

from app.services.conversation_service import (
    start_conversation,
    get_conversation_details,
    add_message,
    get_conversation_history
)

from app.repositories.conversation_repository import (
    # Keep all your existing imports here
    delete_conversation,
)

router = APIRouter(
    prefix="/api/rag",
    tags=["RAG Chat"]
)


# --------------------------------------------------
# REQUEST MODELS
# --------------------------------------------------

class RAGRequest(BaseModel):

    question: str = Field(
        min_length=1,
        max_length=2000
    )

    conversation_id: str | None = None

    top_k: int = Field(
        default=5,
        ge=1,
        le=20
    )

    min_similarity: float = Field(
        default=0.30,
        ge=0.0,
        le=1.0
    )

    document_ids: list[str] | None = None
    collection_id: str | None = None


# --------------------------------------------------
# RESPONSE MODELS
# --------------------------------------------------

class RAGSource(BaseModel):

    document_id: str
    document_name: str
    page_number: int | None
    chunk_index: int
    similarity_score: float
    text: str


class RAGResponse(BaseModel):

    conversation_id: str
    question: str
    answer: str
    sources: list[RAGSource]
    total_sources: int


class ConversationResponse(BaseModel):

    conversation_id: str
    created_at: str
    updated_at: str


class ConversationListItem(BaseModel):

    conversation_id: str
    created_at: str
    updated_at: str
    title: str
    preview: str
    message_count: int


class ConversationListResponse(BaseModel):

    conversations: list[ConversationListItem]
    total: int


class ConversationMessage(BaseModel):

    id: int
    conversation_id: str
    role: str
    content: str
    created_at: str


class ConversationHistoryResponse(BaseModel):

    conversation_id: str
    messages: list[ConversationMessage]


# --------------------------------------------------
# LIST USER CONVERSATIONS
# --------------------------------------------------

@router.get(
    "/conversations",
    response_model=ConversationListResponse
)
async def list_user_conversations(
    current_user: dict = Depends(get_current_user)
):

    try:

        conversations = get_user_conversations(
            user_id=current_user["id"]
        )

        return ConversationListResponse(
            conversations=conversations,
            total=len(conversations)
        )

    except Exception:

        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve your conversations."
        )



# --------------------------------------------------
# DELETE USER CONVERSATION
# --------------------------------------------------

@router.delete("/conversations/{conversation_id}")
async def remove_user_conversation(
    conversation_id: str,
    current_user: dict = Depends(get_current_user)
):
    deleted = delete_conversation(
        conversation_id=conversation_id,
        user_id=current_user["id"]
    )

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found."
        )

    return {
        "message": "Conversation deleted successfully.",
        "conversation_id": conversation_id
    }

    


# --------------------------------------------------
# CREATE A NEW CONVERSATION
# --------------------------------------------------

@router.post(
    "/conversations",
    response_model=ConversationResponse
)
async def create_new_conversation(
    current_user: dict = Depends(get_current_user)
):

    try:

        conversation = start_conversation(
            user_id=current_user["id"]
        )

        return ConversationResponse(
            conversation_id=conversation["id"],
            created_at=conversation["created_at"],
            updated_at=conversation["updated_at"]
        )

    except Exception:

        raise HTTPException(
            status_code=500,
            detail="Unable to create a new conversation."
        )


# --------------------------------------------------
# GET CONVERSATION HISTORY
# --------------------------------------------------

@router.get(
    "/conversations/{conversation_id}",
    response_model=ConversationHistoryResponse
)
async def get_conversation_messages(
    conversation_id: str,
    current_user: dict = Depends(get_current_user)
):

    try:

        conversation = get_conversation_details(
            conversation_id=conversation_id,
            user_id=current_user["id"]
        )

        if conversation is None:

            raise HTTPException(
                status_code=404,
                detail="Conversation does not exist."
            )

        messages = get_conversation_history(
            conversation_id=conversation_id,
            user_id=current_user["id"]
        )

        return ConversationHistoryResponse(
            conversation_id=conversation_id,
            messages=messages
        )

    except HTTPException:
        raise

    except ValueError:

        raise HTTPException(
            status_code=404,
            detail="Conversation does not exist."
        )

    except Exception:

        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve conversation history."
        )


# --------------------------------------------------
# ASK DOCUMENTS USING RAG
# --------------------------------------------------

@router.post(
    "/ask",
    response_model=RAGResponse
)
async def ask_documents(
    request: RAGRequest,
    current_user: dict = Depends(get_current_user)
):

    user_id = current_user["id"]

    try:

        selected_document_ids = request.document_ids

        if request.collection_id is not None:

            if request.document_ids is not None:
                raise HTTPException(
                    status_code=400,
                    detail="Provide either collection_id or document_ids, not both."
                )

            collection = get_collection_by_id(
                collection_id=request.collection_id,
                user_id=user_id
            )

            if collection is None:
                raise HTTPException(
                    status_code=404,
                    detail="Collection does not exist."
                )

            collection_document_ids = get_collection_document_ids(
                collection_id=request.collection_id,
                user_id=user_id
            )

            if not collection_document_ids:
                raise HTTPException(
                    status_code=400,
                    detail="This collection does not contain any documents."
                )

            user_documents = get_all_documents(user_id=user_id)

            completed_document_ids = {
                document["id"]
                for document in user_documents
                if document["processing_status"] == "completed"
            }

            selected_document_ids = [
                document_id
                for document_id in collection_document_ids
                if document_id in completed_document_ids
            ]

            if not selected_document_ids:
                raise HTTPException(
                    status_code=400,
                    detail=(
                        "This collection has no fully processed documents. "
                        "Wait until at least one document finishes processing."
                    )
                )

        if request.conversation_id is None:

            conversation = start_conversation(
                user_id=user_id
            )

            conversation_id = conversation["id"]

        else:

            conversation_id = request.conversation_id

            conversation = get_conversation_details(
                conversation_id=conversation_id,
                user_id=user_id
            )

            if conversation is None:

                raise HTTPException(
                    status_code=404,
                    detail="Conversation does not exist."
                )

        conversation_history = get_conversation_history(
            conversation_id=conversation_id,
            user_id=user_id
        )

        add_message(
            conversation_id=conversation_id,
            user_id=user_id,
            role="user",
            content=request.question
        )

        result = await generate_rag_answer(
            question=request.question,
            user_id=user_id,
            top_k=request.top_k,
            min_similarity=request.min_similarity,
            conversation_history=conversation_history,
            document_ids=selected_document_ids
        )

        add_message(
            conversation_id=conversation_id,
            user_id=user_id,
            role="assistant",
            content=result["answer"]
        )

        return RAGResponse(
            conversation_id=conversation_id,
            question=result["question"],
            answer=result["answer"],
            sources=result["sources"],
            total_sources=result["total_sources"]
        )

    except HTTPException:
        raise

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except httpx.HTTPError:

        raise HTTPException(
            status_code=503,
            detail=(
                "Unable to connect to Ollama. "
                "Make sure Ollama is running."
            )
        )

    except Exception:

        raise HTTPException(
            status_code=500,
            detail=(
                "An unexpected error occurred "
                "while generating the RAG answer."
            )
        )