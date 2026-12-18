
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, patch

from app.main import app
from app.core.dependencies import get_current_user
from app.repositories.user_repository import get_user_by_email


# Retrieve the existing test account from the database.
user = get_user_by_email("documind.test@example.com")

assert user is not None, "Register the test account first."

TEST_USER_ID = user["id"]

client = TestClient(app)


def mock_authenticated_user():
    return user


class TestRAGAPI:

    @classmethod
    def setup_class(cls):
        app.dependency_overrides[get_current_user] = mock_authenticated_user

    @classmethod
    def teardown_class(cls):
        app.dependency_overrides.pop(get_current_user, None)

    @patch(
        "app.api.rag.generate_rag_answer",
        new_callable=AsyncMock
    )
    def test_ask_question(self, mock_rag):

        mock_rag.return_value = {
            "question": "What languages are required?",
            "answer": "Python and SQL.",
            "sources": [
                {
                    "document_id": "doc-1",
                    "document_name": "PwC_Job_Description.pdf",
                    "page_number": 1,
                    "chunk_index": 0,
                    "similarity_score": 0.85,
                    "text": "The job description requires Python and SQL."
                }
            ],
            "total_sources": 1
        }

        response = client.post(
            "/api/rag/ask",
            json={"question": "What languages are required?"}
        )


        assert response.status_code == 200

        data = response.json()

        assert data["answer"] == "Python and SQL."
        assert data["total_sources"] == 1
        assert data["conversation_id"]
        assert mock_rag.call_args.kwargs["user_id"] == TEST_USER_ID

        print("Authenticated RAG ask endpoint test passed!")

    def test_empty_question(self):

        response = client.post(
            "/api/rag/ask",
            json={"question": ""}
        )

        assert response.status_code == 422

    def test_question_too_long(self):

        response = client.post(
            "/api/rag/ask",
            json={"question": "A" * 2001}
        )

        assert response.status_code == 422

    def test_create_conversation(self):

        response = client.post("/api/rag/conversations")


        assert response.status_code == 200
        assert response.json()["conversation_id"]

    def test_get_conversation_history(self):

        create_response = client.post("/api/rag/conversations")

        assert create_response.status_code == 200

        conversation_id = create_response.json()["conversation_id"]

        response = client.get(
            f"/api/rag/conversations/{conversation_id}"
        )


        assert response.status_code == 200

        data = response.json()

        assert data["conversation_id"] == conversation_id
        assert isinstance(data["messages"], list)

    def test_unauthenticated_request(self):

        app.dependency_overrides.pop(get_current_user, None)

        try:
            response = client.post("/api/rag/conversations")
            assert response.status_code in (401, 403)
        finally:
            app.dependency_overrides[get_current_user] = (
                mock_authenticated_user
            )


if __name__ == "__main__":
    import pytest
    raise SystemExit(pytest.main([__file__, "-v"]))



