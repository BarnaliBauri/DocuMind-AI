
from pathlib import Path

from app.services.document_service import extract_pages


PDF_PATH = Path(
    "backend/storage/documents/33068eea-242a-4d10-8a85-caa7630614f1.pdf"
)


def test_pdf_page_extraction():

    pages = extract_pages(str(PDF_PATH))

    assert len(pages) > 0

    for page in pages:
        assert page["page_number"] is not None
        assert isinstance(page["text"], str)

    print("\nTotal PDF pages:", len(pages))

    print("\nFirst page metadata:")
    print("Page number:", pages[0]["page_number"])
    print("Text length:", len(pages[0]["text"]))

    print("\nFirst page preview:")
    print(pages[0]["text"][:500])


if __name__ == "__main__":
    test_pdf_page_extraction()


