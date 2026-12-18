
import pytest

from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app
from app.core.dependencies import get_current_user


TEST_USER = {
    "id": "research-insights-api-user",
    "full_name": "Research Insights Test User",
    "email": "research-insights@example.com",
}


@pytest.fixture
def authenticated_client():
    app.dependency_overrides[get_current_user] = lambda: TEST_USER

    with TestClient(app) as client:
        yield client

    app.dependency_overrides.pop(get_current_user, None)


def test_document_insights_requires_authentication():
    with TestClient(app) as client:
        response = client.post(
            "/api/reports/insights",
            json={"document_id": "doc-1"},
        )

    assert response.status_code == 401


def test_document_insights_rejects_empty_document_id(
    authenticated_client,
):
    response = authenticated_client.post(
        "/api/reports/insights",
        json={"document_id": ""},
    )

    assert response.status_code == 422


def test_document_insights_uses_authenticated_user(
    authenticated_client,
):
    expected_result = {
        "document_id": "doc-1",
        "filename": "paper.pdf",
        "insights": {
            "Executive Summary": "Document summary.",
        },
        "content": "Generated insights.",
        "sources": [],
    }

    with patch(
        "app.api.research_reports.generate_document_insights",
        return_value=expected_result,
    ) as mock_generate:

        response = authenticated_client.post(
            "/api/reports/insights",
            json={"document_id": "doc-1"},
        )

    assert response.status_code == 200
    assert response.json() == expected_result

    mock_generate.assert_called_once_with(
        document_id="doc-1",
        user_id=TEST_USER["id"],
    )


def test_document_insights_returns_404_for_inaccessible_document(
    authenticated_client,
):
    with patch(
        "app.api.research_reports.generate_document_insights",
        side_effect=ValueError("Document not found."),
    ) as mock_generate:

        response = authenticated_client.post(
            "/api/reports/insights",
            json={"document_id": "another-users-document"},
        )

    assert response.status_code == 404
    assert response.json()["detail"] == "Document not found."

    assert (
        mock_generate.call_args.kwargs["user_id"]
        == TEST_USER["id"]
    )


def test_document_insights_returns_400_for_unprocessed_document(
    authenticated_client,
):
    with patch(
        "app.api.research_reports.generate_document_insights",
        side_effect=ValueError(
            "Document has not finished processing."
        ),
    ):

        response = authenticated_client.post(
            "/api/reports/insights",
            json={"document_id": "doc-1"},
        )

    assert response.status_code == 400
    assert "finished processing" in response.json()["detail"]


def test_document_insights_returns_503_for_llm_failure(
    authenticated_client,
):
    with patch(
        "app.api.research_reports.generate_document_insights",
        side_effect=RuntimeError("Ollama unavailable"),
    ):

        response = authenticated_client.post(
            "/api/reports/insights",
            json={"document_id": "doc-1"},
        )

    assert response.status_code == 503
    assert response.json()["detail"] == (
        "Document insights generation failed."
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