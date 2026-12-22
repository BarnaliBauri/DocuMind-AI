
import uuid
import tempfile
from io import BytesIO
from html import escape
from pathlib import Path
from math import ceil

from fastapi import (
    APIRouter,
    UploadFile,
    File,
    HTTPException,
    Query,
    Depends,
)

from fastapi.responses import (
    Response,
    PlainTextResponse,
    HTMLResponse,
)

from pydantic import BaseModel, Field
from docx import Document as DocxDocument

from app.core.dependencies import get_current_user

from app.services.document_service import extract_pages
from app.services.chunking_service import create_document_chunks
from app.services.document_reprocessing_service import reprocess_document

from app.services.document_storage_service import (
    save_document_file,
    read_document_file,
    delete_document_file,
)

from app.services.document_embedding_service import (
    generate_and_save_document_embeddings,
)

from app.repositories.chunk_repository import (
    save_chunks,
    get_chunks_by_document,
    get_chunk_by_index,
    count_chunks,
)

from app.repositories.document_repository import (
    save_document,
    get_document_by_id,
    get_all_documents,
    count_documents,
    delete_document_and_chunks,
    rename_document,
    update_processing_status,
)


router = APIRouter(
    prefix="/api/documents",
    tags=["Documents"],
)

BACKEND_DIR = Path(__file__).resolve().parents[2]
STORAGE_DIR = BACKEND_DIR / "storage" / "documents"
STORAGE_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}
MAX_FILE_SIZE = 10 * 1024 * 1024


class RenameDocumentRequest(BaseModel):
    new_filename: str = Field(
        min_length=1,
        max_length=255,
    )


# ============================================================
# UPLOAD DOCUMENT
# ============================================================

@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user),
):
    user_id = current_user["id"]

    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="Filename is required.",
        )

    file_extension = Path(file.filename).suffix.lower()

    if file_extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Only PDF, DOCX and TXT files are supported.",
        )

    content = await file.read(MAX_FILE_SIZE + 1)

    if not content:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty.",
        )

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File size must not exceed 10 MB.",
        )

    document_id = str(uuid.uuid4())
    filename = f"{document_id}{file_extension}"

    temp_path = None
    stored_filename = None
    metadata_saved = False

    try:
        with tempfile.NamedTemporaryFile(
            suffix=file_extension,
            delete=False,
        ) as temp_file:
            temp_file.write(content)
            temp_path = Path(temp_file.name)

        pages = extract_pages(str(temp_path))

        extracted_text = "\n".join(
            page["text"] for page in pages
        )

        if not extracted_text.strip():
            raise HTTPException(
                status_code=422,
                detail="No readable text found in the document.",
            )

        chunks = create_document_chunks(
            pages=pages,
            document_id=document_id,
            chunk_size=1000,
            chunk_overlap=200,
        )

        if not chunks:
            raise HTTPException(
                status_code=422,
                detail="Unable to generate document chunks.",
            )

        stored_filename = save_document_file(
            user_id,
            filename,
            content,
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
            "processing_status": "processing",
        }

        save_document(document_metadata)
        metadata_saved = True

        embedding_result = generate_and_save_document_embeddings(
            document_id
        )

        updated = update_processing_status(
            document_id,
            user_id,
            "completed",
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
            "processing_status": "completed",
        }

    except HTTPException:
        if not metadata_saved and stored_filename:
            delete_document_file(stored_filename)
        raise

    except Exception as exc:
        if metadata_saved:
            update_processing_status(
                document_id,
                user_id,
                "failed",
            )

            raise HTTPException(
                status_code=500,
                detail=(
                    "Document was uploaded, but processing failed. "
                    f"Document ID: {document_id}"
                ),
            ) from exc

        if stored_filename:
            delete_document_file(stored_filename)

        raise HTTPException(
            status_code=500,
            detail="Document processing or storage failed.",
        ) from exc

    finally:
        if temp_path:
            temp_path.unlink(missing_ok=True)


# ============================================================
# LIST DOCUMENTS
# ============================================================

@router.get("/")
async def list_documents(
    search: str | None = Query(default=None, min_length=1),
    file_type: str | None = Query(default=None),
    sort_by: str = Query(
        default="uploaded_at",
        pattern="^(uploaded_at|original_filename|file_size)$",
    ),
    sort_order: str = Query(
        default="desc",
        pattern="^(asc|desc)$",
    ),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    current_user: dict = Depends(get_current_user),
):
    user_id = current_user["id"]

    total_documents = count_documents(
        user_id=user_id,
        search=search,
        file_type=file_type,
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
        offset=offset,
    )

    return {
        "total_documents": total_documents,
        "current_page": page,
        "page_size": page_size,
        "total_pages": total_pages,
        "documents": documents,
    }


# ============================================================
# REPROCESS DOCUMENT
# ============================================================

@router.post("/{document_id}/reprocess")
async def reprocess_existing_document(
    document_id: str,
    current_user: dict = Depends(get_current_user),
):
    user_id = current_user["id"]

    try:
        return reprocess_document(
            document_id=document_id,
            user_id=user_id,
        )

    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="The original document file was not found.",
        )

    except ValueError as error:
        message = str(error)

        if "not found or access denied" in message.lower():
            raise HTTPException(
                status_code=404,
                detail="Document not found.",
            )

        raise HTTPException(
            status_code=422,
            detail=message,
        )

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=(
                "Document reprocessing failed. "
                "Existing document data was preserved."
            ),
        ) from exc


# ============================================================
# RETRIEVE DOCUMENT
# ============================================================

@router.get("/{document_id}")
async def retrieve_document(
    document_id: str,
    current_user: dict = Depends(get_current_user),
):
    document = get_document_by_id(
        document_id,
        current_user["id"],
    )

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found.",
        )

    return document


# ============================================================
# RENAME DOCUMENT
# ============================================================

@router.patch("/{document_id}/rename")
async def update_document_name(
    document_id: str,
    request: RenameDocumentRequest,
    current_user: dict = Depends(get_current_user),
):
    user_id = current_user["id"]
    new_filename = request.new_filename.strip()

    if not new_filename:
        raise HTTPException(
            status_code=400,
            detail="New filename cannot be empty.",
        )

    document = get_document_by_id(
        document_id,
        user_id,
    )

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found.",
        )

    file_extension = document["file_type"].lower()

    if Path(new_filename).suffix.lower() != file_extension:
        raise HTTPException(
            status_code=400,
            detail=f"Filename must have the '{file_extension}' extension.",
        )

    if Path(new_filename).name != new_filename:
        raise HTTPException(
            status_code=400,
            detail="Filename must not contain directory paths.",
        )

    updated = rename_document(
        document_id=document_id,
        new_filename=new_filename,
        user_id=user_id,
    )

    if not updated:
        raise HTTPException(
            status_code=404,
            detail="Document not found.",
        )

    updated_document = get_document_by_id(
        document_id,
        user_id,
    )

    return {
        "message": "Document renamed successfully.",
        "document": updated_document,
    }


# ============================================================
# DOWNLOAD DOCUMENT
# ============================================================

@router.get("/{document_id}/download")
async def download_document(
    document_id: str,
    current_user: dict = Depends(get_current_user),
):
    document = get_document_by_id(
        document_id,
        current_user["id"],
    )

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found.",
        )

    try:
        content = read_document_file(
            document["stored_filename"]
        )

    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="The original document file was not found.",
        )

    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail="Unable to retrieve the document from storage.",
        ) from exc

    filename = Path(document["original_filename"]).name

    return Response(
        content=content,
        media_type="application/octet-stream",
        headers={
            "Content-Disposition": (
                f'attachment; filename="{filename}"'
            ),
        },
    )


# ============================================================
# PREVIEW DOCUMENT - PDF, TXT AND DOCX
# ============================================================

@router.get("/{document_id}/preview")
async def preview_document(
    document_id: str,
    current_user: dict = Depends(get_current_user),
):
    """
    Preview PDF, TXT and DOCX documents.

    PDF:
        Displayed directly in the browser.

    TXT:
        Displayed as readable plain text.

    DOCX:
        Extracts paragraphs, headings and tables
        and displays them as formatted HTML.

    Supports local and Supabase-backed document storage.
    Only the authenticated document owner can preview.
    """

    document = get_document_by_id(
        document_id,
        current_user["id"],
    )

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found.",
        )

    file_type = document["file_type"].lower()

    if file_type not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=415,
            detail="Preview is not supported for this file type.",
        )

    try:
        content = read_document_file(
            document["stored_filename"]
        )

    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="The original document file was not found.",
        )

    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail="Unable to retrieve the document from storage.",
        ) from exc

    filename = Path(
        document["original_filename"]
    ).name

    # --------------------------------------------------------
    # PDF PREVIEW
    # --------------------------------------------------------

    if file_type == ".pdf":
        return Response(
            content=content,
            media_type="application/pdf",
            headers={
                "Content-Disposition": (
                    f'inline; filename="{filename}"'
                ),
                "X-Content-Type-Options": "nosniff",
            },
        )

    # --------------------------------------------------------
    # TXT PREVIEW
    # --------------------------------------------------------

    if file_type == ".txt":
        text_content = content.decode(
            "utf-8",
            errors="replace",
        )

        return PlainTextResponse(
            content=text_content,
            media_type="text/plain",
            headers={
                "Content-Disposition": "inline",
                "X-Content-Type-Options": "nosniff",
            },
        )

    # --------------------------------------------------------
    # DOCX PREVIEW
    # --------------------------------------------------------

    try:
        word_document = DocxDocument(
            BytesIO(content)
        )

        body_parts = []

        # Extract paragraphs and headings.
        for paragraph in word_document.paragraphs:

            paragraph_text = paragraph.text

            if not paragraph_text.strip():
                continue

            safe_text = escape(paragraph_text)

            style = (
                paragraph.style.name
                if paragraph.style
                else ""
            )

            if style.startswith("Heading"):
                level = style.replace(
                    "Heading",
                    "",
                ).strip()

                if not (
                    level.isdigit()
                    and 1 <= int(level) <= 6
                ):
                    level = "2"

                body_parts.append(
                    f"<h{level}>{safe_text}</h{level}>"
                )

            else:
                body_parts.append(
                    f"<p>{safe_text}</p>"
                )

        # Extract tables.
        for table in word_document.tables:

            rows = []

            for row in table.rows:

                cells = []

                for cell in row.cells:
                    safe_cell_text = escape(cell.text)

                    cells.append(
                        f"<td>{safe_cell_text}</td>"
                    )

                rows.append(
                    "<tr>" + "".join(cells) + "</tr>"
                )

            body_parts.append(
                '<div class="table-wrap">'
                "<table>"
                "<tbody>"
                + "".join(rows)
                + "</tbody>"
                "</table>"
                "</div>"
            )

        document_html = (
            "".join(body_parts)
            or "<p>This document contains no readable text.</p>"
        )

    except Exception as exc:
        raise HTTPException(
            status_code=422,
            detail=(
                "Unable to read this Word document. "
                "The file may be damaged or invalid."
            ),
        ) from exc

    # --------------------------------------------------------
    # DOCX HTML PREVIEW PAGE
    # --------------------------------------------------------

    safe_filename = escape(filename)

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">

<title>{safe_filename} - DocuMind AI Preview</title>

<style>
* {{
    box-sizing: border-box;
}}

body {{
    margin: 0;
    padding: 36px 20px;
    background: #f1f5f9;
    color: #1e293b;
    font-family: Arial, Helvetica, sans-serif;
    line-height: 1.7;
}}

main {{
    max-width: 900px;
    margin: auto;
    padding: 48px 56px;
    background: #ffffff;
    border-radius: 12px;
    box-shadow: 0 4px 24px rgba(15, 23, 42, 0.08);
    overflow-wrap: anywhere;
}}

h1, h2, h3, h4, h5, h6 {{
    color: #1e40af;
    line-height: 1.4;
    margin-top: 24px;
}}

p {{
    margin: 0 0 14px;
    white-space: pre-wrap;
}}

.table-wrap {{
    overflow-x: auto;
    margin: 24px 0;
}}

table {{
    width: 100%;
    border-collapse: collapse;
}}

td {{
    border: 1px solid #cbd5e1;
    padding: 10px;
    vertical-align: top;
}}

tr:nth-child(even) {{
    background: #f8fafc;
}}

@media (max-width: 600px) {{
    body {{
        padding: 12px;
    }}

    main {{
        padding: 24px 18px;
    }}
}}
</style>
</head>

<body>
<main>
{document_html}
</main>
</body>
</html>
"""

    return HTMLResponse(
        content=html,
        headers={
            "X-Content-Type-Options": "nosniff",
        },
    )


# ============================================================
# RETRIEVE DOCUMENT CHUNKS
# ============================================================

@router.get("/{document_id}/chunks")
async def retrieve_document_chunks(
    document_id: str,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    current_user: dict = Depends(get_current_user),
):
    document = get_document_by_id(
        document_id,
        current_user["id"],
    )

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found.",
        )

    total_chunks = count_chunks(document_id)

    offset = (page - 1) * page_size

    total_pages = (
        ceil(total_chunks / page_size)
        if total_chunks
        else 0
    )

    chunks = get_chunks_by_document(
        document_id=document_id,
        limit=page_size,
        offset=offset,
    )

    return {
        "document_id": document_id,
        "current_page": page,
        "page_size": page_size,
        "total_chunks": total_chunks,
        "total_pages": total_pages,
        "chunks": chunks,
    }


# ============================================================
# RETRIEVE INDIVIDUAL DOCUMENT CHUNK
# ============================================================

@router.get("/{document_id}/chunks/{chunk_index}")
async def retrieve_document_chunk(
    document_id: str,
    chunk_index: int,
    current_user: dict = Depends(get_current_user),
):
    if chunk_index < 0:
        raise HTTPException(
            status_code=400,
            detail="Chunk index cannot be negative.",
        )

    document = get_document_by_id(
        document_id,
        current_user["id"],
    )

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found.",
        )

    chunk = get_chunk_by_index(
        document_id=document_id,
        chunk_index=chunk_index,
    )

    if chunk is None:
        raise HTTPException(
            status_code=404,
            detail="Document passage not found.",
        )

    return chunk


# ============================================================
# DELETE DOCUMENT
# ============================================================

@router.delete("/{document_id}")
async def delete_document(
    document_id: str,
    current_user: dict = Depends(get_current_user),
):
    user_id = current_user["id"]

    document = get_document_by_id(
        document_id,
        user_id,
    )

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found.",
        )

    deleted = delete_document_and_chunks(
        document_id,
        user_id,
    )

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail="Document not found.",
        )

    file_removed = delete_document_file(
        document["stored_filename"]
    )

    return {
        "message": "Document metadata and chunks deleted successfully.",
        "document_id": document_id,
        "file_removed": file_removed,
    }
