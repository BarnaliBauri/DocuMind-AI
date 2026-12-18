
from app.services.context_service import build_context


def test_context_construction():

    sample_results = [
        {
            "document_id": "doc-001",
            "document_name": "PwC_Job_Description.pdf",
            "chunk_index": 3,
            "page_number": 1,
            "text": "Required skills include AI, Machine Learning, Python and SQL.",
            "similarity_score": 0.70
        },
        {
            "document_id": "doc-002",
            "document_name": "BHEL_Annual_Report.pdf",
            "chunk_index": 6,
            "page_number": 2,
            "text": "Candidates require a recognized engineering degree.",
            "similarity_score": 0.65
        }
    ]

    context = build_context(sample_results)

    print("\nGENERATED CONTEXT\n")
    print(context)

    assert "SOURCE 1" in context
    assert "SOURCE 2" in context

    assert "PwC_Job_Description.pdf" in context
    assert "BHEL_Annual_Report.pdf" in context

    assert "Python and SQL" in context
    assert "engineering degree" in context

    assert "---" in context

    print("\nContext construction test passed!")


def test_empty_context():

    context = build_context([])

    assert context == ""

    print("Empty context test passed!")


if __name__ == "__main__":
    test_context_construction()
    test_empty_context()