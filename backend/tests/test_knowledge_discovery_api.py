from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from app.main import app
from app.core.dependencies import get_current_user
from app.repositories.user_repository import get_user_by_email


user = get_user_by_email("documind.test@example.com")

assert user is not None, "Register the test account first."

client = TestClient(app)


def mock_authenticated_user():
    return user


class TestKnowledgeDiscoveryAPI:

    @classmethod
    def setup_class(cls):
        app.dependency_overrides[get_current_user] = (
            mock_authenticated_user
        )

    @classmethod
    def teardown_class(cls):
        app.dependency_overrides.pop(get_current_user, None)

    def test_knowledge_discovery_requires_authentication(self):
        app.dependency_overrides.pop(get_current_user, None)

        try:
            response = client.post(
                "/api/reports/knowledge-discovery",
                json={"document_ids": ["doc-1", "doc-2"]},
            )

            assert response.status_code == 401

        finally:
            app.dependency_overrides[get_current_user] = (
                mock_authenticated_user
            )

    def test_empty_document_ids_return_422(self):
        response = client.post(
            "/api/reports/knowledge-discovery",
            json={"document_ids": []},
        )

        assert response.status_code == 422

    def test_one_document_returns_422(self):
        response = client.post(
            "/api/reports/knowledge-discovery",
            json={"document_ids": ["doc-1"]},
        )

        assert response.status_code == 422

    def test_more_than_five_documents_return_422(self):
        response = client.post(
            "/api/reports/knowledge-discovery",
            json={
                "document_ids": [
                    "doc-1",
                    "doc-2",
                    "doc-3",
                    "doc-4",
                    "doc-5",
                    "doc-6",
                ]
            },
        )

        assert response.status_code == 422

    @patch(
        "app.api.research_reports.discover_knowledge",
        new_callable=AsyncMock,
    )
    def test_success_passes_authenticated_user(self, mock_discover):
        mock_discover.return_value = {
            "documents": [],
            "summary": {
                "document_count": 2,
                "total_extracted_items": 0,
                "entity_count": 0,
                "recurring_concept_count": 0,
                "shared_theme_count": 0,
                "connection_count": 0,
            },
            "entities": [],
            "recurring_concepts": [],
            "shared_themes": [],
            "connections": [],
        }

        response = client.post(
            "/api/reports/knowledge-discovery",
            json={"document_ids": ["doc-1", "doc-2"]},
        )

        assert response.status_code == 200

        mock_discover.assert_awaited_once_with(
            document_ids=["doc-1", "doc-2"],
            user_id=user["id"],
        )

        assert response.json()["summary"]["document_count"] == 2

    @patch(
        "app.api.research_reports.discover_knowledge",
        new_callable=AsyncMock,
    )
    def test_five_documents_are_supported(self, mock_discover):
        mock_discover.return_value = {
            "documents": [],
            "summary": {
                "document_count": 5,
                "total_extracted_items": 0,
                "entity_count": 0,
                "recurring_concept_count": 0,
                "shared_theme_count": 0,
                "connection_count": 0,
            },
            "entities": [],
            "recurring_concepts": [],
            "shared_themes": [],
            "connections": [],
        }

        response = client.post(
            "/api/reports/knowledge-discovery",
            json={
                "document_ids": [
                    "doc-1",
                    "doc-2",
                    "doc-3",
                    "doc-4",
                    "doc-5",
                ]
            },
        )

        assert response.status_code == 200
        assert response.json()["summary"]["document_count"] == 5

    @patch(
        "app.api.research_reports.discover_knowledge",
        new_callable=AsyncMock,
    )
    def test_value_error_returns_400(self, mock_discover):
        mock_discover.side_effect = ValueError(
            "A selected document is unavailable."
        )

        response = client.post(
            "/api/reports/knowledge-discovery",
            json={"document_ids": ["doc-1", "doc-2"]},
        )

        assert response.status_code == 400
        assert response.json()["detail"] == (
            "A selected document is unavailable."
        )

    @patch(
        "app.api.research_reports.discover_knowledge",
        new_callable=AsyncMock,
    )
    def test_runtime_error_returns_safe_503(self, mock_discover):
        mock_discover.side_effect = RuntimeError(
            "Internal model configuration details"
        )

        response = client.post(
            "/api/reports/knowledge-discovery",
            json={"document_ids": ["doc-1", "doc-2"]},
        )

        assert response.status_code == 503
        assert "Internal model configuration details" not in response.text

    @patch(
        "app.api.research_reports.discover_knowledge",
        new_callable=AsyncMock,
    )
    def test_unexpected_error_returns_safe_500(self, mock_discover):
        mock_discover.side_effect = Exception(
            "Sensitive internal error"
        )

        response = client.post(
            "/api/reports/knowledge-discovery",
            json={"document_ids": ["doc-1", "doc-2"]},
        )

        assert response.status_code == 500
        assert "Sensitive internal error" not in response.text

    def test_existing_research_report_listing_still_works(self):
        response = client.get("/api/reports/")

        assert response.status_code == 200
        assert "reports" in response.json()
