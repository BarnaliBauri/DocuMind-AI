import sqlite3

try:
    import psycopg
    INTEGRITY_ERRORS = (sqlite3.IntegrityError, psycopg.IntegrityError)
except ImportError:
    INTEGRITY_ERRORS = (sqlite3.IntegrityError,)
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from app.core.dependencies import get_current_user
from app.repositories.collection_repository import (
    create_collection,
    get_collection_by_id,
    get_user_collections,
    rename_collection,
    delete_collection,
    add_document_to_collection,
    remove_document_from_collection,
    get_collection_documents,
)

router = APIRouter(
    prefix="/api/collections",
    tags=["Collections"]
)


class CollectionCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str = Field(default="", max_length=500)


class CollectionUpdateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str = Field(default="", max_length=500)


class CollectionDocumentRequest(BaseModel):
    document_id: str = Field(min_length=1, max_length=100)


def normalize_name(name: str) -> str:
    return name.strip()


@router.post("/", status_code=201)
async def create_new_collection(
    request: CollectionCreateRequest,
    current_user: dict = Depends(get_current_user)
):
    name = normalize_name(request.name)

    if not name:
        raise HTTPException(400, "Collection name cannot be empty.")

    try:
        collection = create_collection(
            collection_id=str(uuid.uuid4()),
            user_id=current_user["id"],
            name=name,
            description=request.description.strip()
        )
    except INTEGRITY_ERRORS:
        raise HTTPException(
            409,
            "A collection with this name already exists."
        )

    return collection


@router.get("/")
async def list_collections(
    current_user: dict = Depends(get_current_user)
):
    return get_user_collections(current_user["id"])


@router.get("/{collection_id}")
async def retrieve_collection(
    collection_id: str,
    current_user: dict = Depends(get_current_user)
):
    collection = get_collection_by_id(
        collection_id,
        current_user["id"]
    )

    if collection is None:
        raise HTTPException(404, "Collection not found.")

    return collection


@router.patch("/{collection_id}")
async def update_collection(
    collection_id: str,
    request: CollectionUpdateRequest,
    current_user: dict = Depends(get_current_user)
):
    name = normalize_name(request.name)

    if not name:
        raise HTTPException(400, "Collection name cannot be empty.")

    collection = get_collection_by_id(
        collection_id,
        current_user["id"]
    )

    if collection is None:
        raise HTTPException(404, "Collection not found.")

    try:
        rename_collection(
            collection_id=collection_id,
            user_id=current_user["id"],
            name=name,
            description=request.description.strip()
        )
    except INTEGRITY_ERRORS:
        raise HTTPException(
            409,
            "A collection with this name already exists."
        )

    return get_collection_by_id(collection_id, current_user["id"])


@router.delete("/{collection_id}")
async def remove_collection(
    collection_id: str,
    current_user: dict = Depends(get_current_user)
):
    deleted = delete_collection(
        collection_id,
        current_user["id"]
    )

    if not deleted:
        raise HTTPException(404, "Collection not found.")

    return {"message": "Collection deleted successfully."}


@router.get("/{collection_id}/documents")
async def list_collection_documents(
    collection_id: str,
    search: str | None = Query(default=None, max_length=200),
    current_user: dict = Depends(get_current_user)
):
    collection = get_collection_by_id(
        collection_id,
        current_user["id"]
    )

    if collection is None:
        raise HTTPException(404, "Collection not found.")

    return get_collection_documents(
        collection_id=collection_id,
        user_id=current_user["id"],
        search=search
    )


@router.post("/{collection_id}/documents", status_code=201)
async def add_collection_document(
    collection_id: str,
    request: CollectionDocumentRequest,
    current_user: dict = Depends(get_current_user)
):
    collection = get_collection_by_id(
        collection_id,
        current_user["id"]
    )

    if collection is None:
        raise HTTPException(404, "Collection not found.")

    added = add_document_to_collection(
        collection_id=collection_id,
        document_id=request.document_id,
        user_id=current_user["id"]
    )

    if not added:
        raise HTTPException(
            404,
            "Document not found or you do not have access to it."
        )

    return {"message": "Document added to collection."}


@router.delete("/{collection_id}/documents/{document_id}")
async def remove_collection_document(
    collection_id: str,
    document_id: str,
    current_user: dict = Depends(get_current_user)
):
    collection = get_collection_by_id(
        collection_id,
        current_user["id"]
    )

    if collection is None:
        raise HTTPException(404, "Collection not found.")

    removed = remove_document_from_collection(
        collection_id=collection_id,
        document_id=document_id,
        user_id=current_user["id"]
    )

    if not removed:
        raise HTTPException(
            404,
            "Document is not part of this collection."
        )

    return {"message": "Document removed from collection."}