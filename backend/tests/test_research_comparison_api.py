
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.core.dependencies import get_current_user


TEST_USER = {
    "id": "research-comparison-api-user",
    "full_name": "Research Comparison Test User",
    "email": "research-comparison@example.com",
}


@pytest.fixture
def authenticated_client():
    app.dependency_overrides[get_current_user] = lambda: TEST_USER

    with TestClient(app) as client:
        yield client

    app.dependency_overrides.pop(get_current_user, None)


def test_research_comparison_requires_authentication():
    with TestClient(app) as client:
        response = client.post(
            "/api/reports/compare",
            json={
                "document_ids": ["doc-1", "doc-2"],
            },
        )

    assert response.status_code == 401


@pytest.mark.parametrize(
    "document_ids",
    [
        [],
        ["doc-1"],
        ["doc-1", "doc-2", "doc-3", "doc-4", "doc-5", "doc-6"],
    ],
)
def test_research_comparison_validates_document_count(
    authenticated_client,
    document_ids,
):
    response = authenticated_client.post(
        "/api/reports/compare",
        json={"document_ids": document_ids},
    )

    assert response.status_code == 422


def test_research_comparison_rejects_question_over_500_characters(
    authenticated_client,
):
    response = authenticated_client.post(
        "/api/reports/compare",
        json={
            "document_ids": ["doc-1", "doc-2"],
            "research_question": "A" * 501,
        },
    )

    assert response.status_code == 422


def test_research_comparison_uses_authenticated_user(
    authenticated_client,
):
    expected_result = {
        "documents": [
            {
                "document_id": "doc-1",
                "document_name": "paper-one.pdf",
                "pages": 10,
            },
            {
                "document_id": "doc-2",
                "document_name": "paper-two.pdf",
                "pages": 15,
            },
        ],
        "comparison": "Generated comparison.",
        "sources": [],
        "analyzed_chunks": 0,
    }

    with patch(
        "app.api.research_reports.compare_research_documents",
        return_value=expected_result,
    ) as mock_compare:

        response = authenticated_client.post(
            "/api/reports/compare",
            json={
                "document_ids": ["doc-1", "doc-2"],
                "research_question": "Compare their methodologies.",
            },
        )

    assert response.status_code == 200
    assert response.json() == expected_result

    mock_compare.assert_called_once_with(
        document_ids=["doc-1", "doc-2"],
        user_id=TEST_USER["id"],
        research_question="Compare their methodologies.",
    )


def test_research_comparison_supports_five_documents(
    authenticated_client,
):
    expected_result = {
        "documents": [],
        "comparison": "Five-document comparison.",
        "sources": [],
        "analyzed_chunks": 0,
    }

    document_ids = [
        "doc-1",
        "doc-2",
        "doc-3",
        "doc-4",
        "doc-5",
    ]

    with patch(
        "app.api.research_reports.compare_research_documents",
        return_value=expected_result,
    ) as mock_compare:

        response = authenticated_client.post(
            "/api/reports/compare",
            json={"document_ids": document_ids},
        )

    assert response.status_code == 200
    assert response.json() == expected_result

    mock_compare.assert_called_once_with(
        document_ids=document_ids,
        user_id=TEST_USER["id"],
        research_question=None,
    )


def test_research_comparison_returns_400_for_invalid_documents(
    authenticated_client,
):
    with patch(
        "app.api.research_reports.compare_research_documents",
        side_effect=ValueError(
            "One or more documents are unavailable."
        ),
    ):

        response = authenticated_client.post(
            "/api/reports/compare",
            json={"document_ids": ["doc-1", "doc-2"]},
        )

    assert response.status_code == 400
    assert response.json()["detail"] == (
        "One or more documents are unavailable."
    )


def test_research_comparison_returns_503_for_llm_failure(
    authenticated_client,
):
    with patch(
        "app.api.research_reports.compare_research_documents",
        side_effect=RuntimeError("Ollama unavailable"),
    ):

        response = authenticated_client.post(
            "/api/reports/compare",
            json={"document_ids": ["doc-1", "doc-2"]},
        )

    assert response.status_code == 503
    assert response.json()["detail"] == (
        "Research comparison generation failed."
    )


def test_research_comparison_hides_unexpected_errors(
    authenticated_client,
):
    with patch(
        "app.api.research_reports.compare_research_documents",
        side_effect=Exception("Internal database details"),
    ):

        response = authenticated_client.post(
            "/api/reports/compare",
            json={"document_ids": ["doc-1", "doc-2"]},
        )

    assert response.status_code == 500
    assert response.json()["detail"] == (
        "An unexpected error occurred while generating the research comparison."
    )


def test_existing_research_report_endpoints_remain_available(
    authenticated_client,
):
    with patch(
        "app.api.research_reports.get_all_research_reports",
        return_value=[],
    ) as mock_get_all:

        response = authenticated_client.get("/api/reports/")

    assert response.status_code == 200
    assert response.json() == {"reports": []}

    mock_get_all.assert_called_once_with(
        user_id=TEST_USER["id"]
    )