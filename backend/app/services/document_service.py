
from pathlib import Path

import pymupdf
from docx import Document


def extract_pages(file_path: str) -> list[dict]:
    """
    Extract text while preserving page information.

    PDF: Extracts normal text and structured tables.
    DOCX/TXT: Returns one entry with page_number=None.
    """

    path = Path(file_path)
    extension = path.suffix.lower()

    if extension == ".pdf":
        return extract_pdf_pages(path)

    elif extension == ".docx":
        return extract_docx_pages(path)

    elif extension == ".txt":
        return extract_txt_pages(path)

    else:
        raise ValueError("Unsupported document format.")




def extract_pdf_pages(path: Path) -> list[dict]:
    """
    Extract PDF text while preserving page information.

    Uses PyMuPDF's reading-order extraction.
    Table content is retained as part of the normal page text
    to avoid duplication and incorrect table detection.
    """

    pages = []

    with pymupdf.open(path) as pdf:
        for page_number, page in enumerate(pdf, start=1):

            text = page.get_text("text", sort=True)

            pages.append({
                "page_number": page_number,
                "text": text
            })

    return pages


def extract_docx_pages(path: Path) -> list[dict]:
    document = Document(path)

    text = "\n".join(
        paragraph.text
        for paragraph in document.paragraphs
    )

    return [{
        "page_number": None,
        "text": text
    }]


def extract_txt_pages(path: Path) -> list[dict]:
    text = path.read_text(
        encoding="utf-8",
        errors="replace"
    )

    return [{
        "page_number": None,
        "text": text
    }]


def extract_text(file_path: str) -> str:
    """
    Backward-compatible function that combines extracted pages.
    """

    pages = extract_pages(file_path)

    return "\n".join(
        page["text"]
        for page in pages
    )