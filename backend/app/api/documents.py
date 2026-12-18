
import uuid
from pathlib import Path
from math import ceil

from fastapi import (
    APIRouter,
    UploadFile,
    File,
    HTTPException,
    Query,
    Depends
)

from fastapi.responses import (
    FileResponse,
    PlainTextResponse
)

from pydantic import BaseModel, Field

from app.core.dependencies import get_current_user

from app.services.document_service import extract_pages
from app.services.chunking_service import create_document_chunks
from app.services.document_reprocessing_service import reprocess_document

from app.services.document_embedding_service import (
    generate_and_save_document_embeddings
)

from app.repositories.chunk_repository import (
    save_chunks,
    get_chunks_by_document,
    get_chunk_by_index,
    count_chunks
)

from app.repositories.document_repository import (
    save_document,
    get_document_by_id,
    get_all_documents,
    count_documents,
    delete_document_and_chunks,
    rename_document,
    update_processing_status
)


router = APIRouter(prefix="/api/documents", tags=["Documents"])

BACKEND_DIR = Path(__file__).resolve().parents[2]
STORAGE_DIR = BACKEND_DIR / "storage" / "documents"
STORAGE_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}
MAX_FILE_SIZE = 10 * 1024 * 1024


class RenameDocumentRequest(BaseModel):
    new_filename: str = Field(
        min_length=1,
        max_length=255
    )


@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):
    user_id = current_user["id"]

    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="Filename is required."
        )

    file_extension = Path(file.filename).suffix.lower()

    if file_extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Only PDF, DOCX and TXT files are supported."
        )

    content = await file.read(MAX_FILE_SIZE + 1)

    if not content:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty."
        )

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File size must not exceed 10 MB."
        )

    document_id = str(uuid.uuid4())

    stored_filename = f"{document_id}{file_extension}"
    file_path = STORAGE_DIR / stored_filename

    metadata_saved = False

    try:
        file_path.write_bytes(content)

        pages = extract_pages(str(file_path))

        extracted_text = "\n".join(
            page["text"] for page in pages
        )

        if not extracted_text.strip():
            raise HTTPException(
                status_code=422,
                detail="No readable text found in the document."
            )

        chunks = create_document_chunks(
            pages=pages,
            document_id=document_id,
            chunk_size=1000,
            chunk_overlap=200
        )

        if not chunks:
            raise HTTPException(
                status_code=422,
                detail="Unable to generate document chunks."
            )

        saved_chunks = save_chunks(chunks)

        if saved_chunks != len(chunks):
            raise RuntimeError(
                "Not all document chunks were saved."
            )

        document_metadata = {
            "id": document_id,
            "user_id": user_id,
            "original_filename": file.filename,
            "stored_filename": stored_filename,
            "file_type": file_extension,
            "file_size": len(content),
            "total_pages": len(pages),
            "total_chunks": len(chunks),
            "processing_status": "processing"
        }

        save_document(document_metadata)
        metadata_saved = True

        embedding_result = generate_and_save_document_embeddings(
            document_id
        )

        updated = update_processing_status(
            document_id,
            user_id,
            "completed"
        )

        if not updated:
            raise RuntimeError(
                "Unable to update document processing status."
            )

        return {
            "message": "Document uploaded and processed successfully!",
            "document_id": document_id,
            "original_filename": file.filename,
            "stored_filename": stored_filename,
            "file_type": file_extension,
            "file_size": len(content),
            "total_pages": len(pages),
            "text_length": len(extracted_text),
            "total_chunks": len(chunks),
            "stored_chunks": saved_chunks,
            "embeddings_saved": embedding_result["embeddings_saved"],
            "embedding_dimensions": embedding_result["dimensions"],
            "embedding_model": embedding_result["model_name"],
            "processing_status": "completed"
        }

    except HTTPException:
        if not metadata_saved:
            file_path.unlink(missing_ok=True)
        raise

    except Exception:

        if metadata_saved:
            update_processing_status(
                document_id,
                user_id,
                "failed"
            )

            raise HTTPException(
                status_code=500,
                detail=(
                    "Document was uploaded, but embedding "
                    "generation or processing failed. "
                    f"Document ID: {document_id}"
                )
            )

        file_path.unlink(missing_ok=True)

        raise HTTPException(
            status_code=500,
            detail="Document processing or storage failed."
        )


@router.get("/")
async def list_documents(
    search: str | None = Query(default=None, min_length=1),
    file_type: str | None = Query(default=None),
    sort_by: str = Query(
        default="uploaded_at",
        pattern="^(uploaded_at|original_filename|file_size)$"
    ),
    sort_order: str = Query(
        default="desc",
        pattern="^(asc|desc)$"
    ),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    current_user: dict = Depends(get_current_user)
):
    """
    Retrieve only the authenticated user's documents.
    Supports search, filtering, sorting and pagination.
    """

    user_id = current_user["id"]

    total_documents = count_documents(
        user_id=user_id,
        search=search,
        file_type=file_type
    )

    offset = (page - 1) * page_size
    total_pages = ceil(total_documents / page_size)

    documents = get_all_documents(
        user_id=user_id,
        search=search,
        file_type=file_type,
        sort_by=sort_by,
        sort_order=sort_order,
        limit=page_size,
        offset=offset
    )

    return {
        "total_documents": total_documents,
        "current_page": page,
        "page_size": page_size,
        "total_pages": total_pages,
        "documents": documents
    }


@router.post("/{document_id}/reprocess")
async def reprocess_existing_document(
    document_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Reprocess an existing document without uploading it again.

    Only the document owner can request reprocessing.
    Existing chunks and embeddings are replaced atomically.
    """

    user_id = current_user["id"]

    try:
        result = reprocess_document(
            document_id=document_id,
            user_id=user_id
        )

        return result

    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="The original document file was not found."
        )

    except ValueError as error:
        message = str(error)

        if "not found or access denied" in message.lower():
            raise HTTPException(
                status_code=404,
                detail="Document not found."
            )

        raise HTTPException(
            status_code=422,
            detail=message
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail=(
                "Document reprocessing failed. "
                "Existing document data was preserved."
            )
        )


@router.get("/{document_id}")
async def retrieve_document(
    document_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Retrieve a document only if it belongs to the authenticated user.
    """

    document = get_document_by_id(
        document_id,
        current_user["id"]
    )

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    return document


@router.patch("/{document_id}/rename")
async def update_document_name(
    document_id: str,
    request: RenameDocumentRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Rename only the authenticated user's document.
    """

    user_id = current_user["id"]

    new_filename = request.new_filename.strip()

    if not new_filename:
        raise HTTPException(
            status_code=400,
            detail="New filename cannot be empty."
        )

    document = get_document_by_id(document_id, user_id)

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    file_extension = document["file_type"].lower()

    if Path(new_filename).suffix.lower() != file_extension:
        raise HTTPException(
            status_code=400,
            detail=f"Filename must have the '{file_extension}' extension."
        )

    if Path(new_filename).name != new_filename:
        raise HTTPException(
            status_code=400,
            detail="Filename must not contain directory paths."
        )

    updated = rename_document(
        document_id=document_id,
        new_filename=new_filename,
        user_id=user_id
    )

    if not updated:
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    updated_document = get_document_by_id(
        document_id,
        user_id
    )

    return {
        "message": "Document renamed successfully.",
        "document": updated_document
    }


@router.get("/{document_id}/download")
async def download_document(
    document_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Download only the authenticated user's original document.
    """

    document = get_document_by_id(
        document_id,
        current_user["id"]
    )

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    file_path = STORAGE_DIR / document["stored_filename"]

    if not file_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="The original document file was not found."
        )

    return FileResponse(
        path=file_path,
        filename=document["original_filename"],
        media_type="application/octet-stream"
    )


@router.get("/{document_id}/preview")
async def preview_document(
    document_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Preview only the authenticated user's PDF or TXT document.
    """

    document = get_document_by_id(
        document_id,
        current_user["id"]
    )

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    file_path = STORAGE_DIR / document["stored_filename"]

    if not file_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="The original document file was not found."
        )

    file_type = document["file_type"].lower()

    if file_type == ".pdf":

        return FileResponse(
            path=file_path,
            filename=document["original_filename"],
            media_type="application/pdf",
            content_disposition_type="inline"
        )

    elif file_type == ".txt":

        try:
            text = file_path.read_text(
                encoding="utf-8",
                errors="replace"
            )

            return PlainTextResponse(content=text)

        except OSError:
            raise HTTPException(
                status_code=500,
                detail="Unable to read the document."
            )

    else:
        raise HTTPException(
            status_code=415,
            detail=(
                "Preview is currently supported only "
                "for PDF and TXT files."
            )
        )


@router.get("/{document_id}/chunks")
async def retrieve_document_chunks(
    document_id: str,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    current_user: dict = Depends(get_current_user)
):
    """
    Retrieve chunks only after verifying document ownership.
    """

    document = get_document_by_id(
        document_id,
        current_user["id"]
    )

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    total_chunks = count_chunks(document_id)

    offset = (page - 1) * page_size
    total_pages = ceil(total_chunks / page_size) if total_chunks else 0

    chunks = get_chunks_by_document(
        document_id=document_id,
        limit=page_size,
        offset=offset
    )

    return {
        "document_id": document_id,
        "current_page": page,
        "page_size": page_size,
        "total_chunks": total_chunks,
        "total_pages": total_pages,
        "chunks": chunks
    }



@router.get("/{document_id}/chunks/{chunk_index}")
async def retrieve_document_chunk(
    document_id: str,
    chunk_index: int,
    current_user: dict = Depends(get_current_user)
):
    """
    Retrieve one exact document passage.
    Only the authenticated document owner can access it.
    """

    if chunk_index < 0:
        raise HTTPException(
            status_code=400,
            detail="Chunk index cannot be negative."
        )

    document = get_document_by_id(
        document_id,
        current_user["id"]
    )

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    chunk = get_chunk_by_index(
        document_id=document_id,
        chunk_index=chunk_index
    )

    if chunk is None:
        raise HTTPException(
            status_code=404,
            detail="Document passage not found."
        )

    return chunk

@router.delete("/{document_id}")
async def delete_document(
    document_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Delete only the authenticated user's document,
    its chunks, embeddings and stored file.
    """

    user_id = current_user["id"]

    document = get_document_by_id(
        document_id,
        user_id
    )

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    deleted = delete_document_and_chunks(
        document_id,
        user_id
    )

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    file_path = STORAGE_DIR / document["stored_filename"]

    try:
        file_path.unlink(missing_ok=True)
        file_removed = True

    except OSError:
        file_removed = False

    return {
        "message": "Document metadata and chunks deleted successfully.",
        "document_id": document_id,
        "file_removed": file_removed
    }