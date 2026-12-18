from pathlib import Path
from app.services.document_service import extract_text

# Path to the PDF uploaded earlier
PDF_PATH = Path(
    "backend/storage/documents/a2052a17-a881-4de7-acd8-1c19ea857ebb.pdf"
)


def test_pdf_text_extraction():
    text = extract_text(str(PDF_PATH))

    assert isinstance(text, str)
    assert len(text.strip()) > 0

    print("\nExtracted PDF text preview:")
    print(text[:1000])


if __name__ == "__main__":
    test_pdf_text_extraction()


