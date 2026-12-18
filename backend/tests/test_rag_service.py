
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, patch

from app.services.rag_service import generate_rag_answer


TEST_USER_ID = "test-rag-user"


def create_search_result(
    document_id="doc-1",
    document_name="PwC_Job_Description.pdf",
    page_number=1,
    chunk_index=0,
    text="Required skills include Python and SQL.",
    similarity_score=0.85
):
    return {
        "document_id": document_id,
        "document_name": document_name,
        "page_number": page_number,
        "chunk_index": chunk_index,
        "text": text,
        "similarity_score": similarity_score
    }


class TestRAGService(IsolatedAsyncioTestCase):

    async def test_normal_question(self):
        """Test a normal question with relevant document evidence."""

        question = "What programming languages are required?"

        results = [create_search_result()]

        with patch(
            "app.services.rag_service.rewrite_follow_up_question",
            new_callable=AsyncMock,
            return_value=question
        ), patch(
            "app.services.rag_service.multi_document_search",
            return_value=results
        ) as mock_search, patch(
            "app.services.rag_service.build_context",
            return_value="Required skills include Python and SQL."
        ), patch(
            "app.services.rag_service.build_rag_prompt",
            return_value="Test RAG prompt"
        ), patch(
            "app.services.rag_service.generate_response",
            new_callable=AsyncMock,
            return_value="Python and SQL are listed as required skills."
        ) as mock_llm:

            result = await generate_rag_answer(
                question=question,
                user_id=TEST_USER_ID
            )

            self.assertEqual(
                result["answer"],
                "Python and SQL are listed as required skills."
            )

            self.assertEqual(result["total_sources"], 1)

            self.assertEqual(
                result["sources"][0]["document_name"],
                "PwC_Job_Description.pdf"
            )

            self.assertEqual(
                mock_search.call_args.kwargs["user_id"],
                TEST_USER_ID
            )

            mock_llm.assert_awaited_once()

        print("Normal RAG question test passed!")

    async def test_question_without_supporting_documents(self):
        """Test a question when retrieval finds no relevant passages."""

        question = "What is quantum computing?"

        with patch(
            "app.services.rag_service.rewrite_follow_up_question",
            new_callable=AsyncMock,
            return_value=question
        ), patch(
            "app.services.rag_service.multi_document_search",
            return_value=[]
        ), patch(
            "app.services.rag_service.generate_response",
            new_callable=AsyncMock
        ) as mock_llm:

            result = await generate_rag_answer(
                question=question,
                user_id=TEST_USER_ID
            )

            self.assertEqual(result["sources"], [])
            self.assertEqual(result["total_sources"], 0)

            self.assertIn(
                "do not contain enough information",
                result["answer"]
            )

            mock_llm.assert_not_awaited()

        print("Unsupported question test passed!")

    async def test_multiple_document_sources(self):
        """Test retrieval across two different documents."""

        question = "Compare the available information."

        results = [
            create_search_result(
                document_id="doc-1",
                document_name="PwC_Job_Description.pdf",
                text="Required skills include Python and SQL."
            ),
            create_search_result(
                document_id="doc-2",
                document_name="BHEL_Annual_Report.pdf",
                page_number=3,
                chunk_index=12,
                text="The report contains engineering qualification information.",
                similarity_score=0.78
            )
        ]

        with patch(
            "app.services.rag_service.rewrite_follow_up_question",
            new_callable=AsyncMock,
            return_value=question
        ), patch(
            "app.services.rag_service.multi_document_search",
            return_value=results
        ), patch(
            "app.services.rag_service.build_context",
            return_value="Context from both documents."
        ), patch(
            "app.services.rag_service.build_rag_prompt",
            return_value="Test prompt"
        ), patch(
            "app.services.rag_service.generate_response",
            new_callable=AsyncMock,
            return_value="Comparison based on both documents."
        ):

            result = await generate_rag_answer(
                question=question,
                user_id=TEST_USER_ID
            )

            self.assertEqual(result["total_sources"], 2)

            document_names = [
                source["document_name"]
                for source in result["sources"]
            ]

            self.assertIn("PwC_Job_Description.pdf", document_names)
            self.assertIn("BHEL_Annual_Report.pdf", document_names)

        print("Multiple document retrieval test passed!")

    async def test_follow_up_question_rewriting(self):
        """Test that rewritten questions are used for retrieval."""

        question = "Explain the first one in detail."
        rewritten_query = "Explain Python in detail."

        with patch(
            "app.services.rag_service.rewrite_follow_up_question",
            new_callable=AsyncMock,
            return_value=rewritten_query
        ) as mock_rewrite, patch(
            "app.services.rag_service.multi_document_search",
            return_value=[]
        ) as mock_search:

            result = await generate_rag_answer(
                question=question,
                user_id=TEST_USER_ID,
                conversation_history=[
                    {
                        "role": "assistant",
                        "content": "The required languages are Python and SQL."
                    }
                ]
            )

            mock_rewrite.assert_awaited_once()
            mock_search.assert_called_once()

            self.assertEqual(
                mock_search.call_args.kwargs["query"],
                rewritten_query
            )

            self.assertEqual(
                mock_search.call_args.kwargs["user_id"],
                TEST_USER_ID
            )

            self.assertEqual(result["question"], question)

        print("Follow-up rewriting integration test passed!")

    async def test_unsupported_detailed_explanation(self):
        """Test that unsupported details are blocked before Ollama."""

        question = "Explain Python in detail."

        context = (
            "Foundational knowledge of AI and GenAI, "
            "with hands-on proficiency in Python and SQL."
        )

        results = [
            create_search_result(text=context)
        ]

        with patch(
            "app.services.rag_service.rewrite_follow_up_question",
            new_callable=AsyncMock,
            return_value=question
        ), patch(
            "app.services.rag_service.multi_document_search",
            return_value=results
        ), patch(
            "app.services.rag_service.build_context",
            return_value=context
        ), patch(
            "app.services.rag_service.generate_response",
            new_callable=AsyncMock
        ) as mock_llm:

            result = await generate_rag_answer(
                question=question,
                user_id=TEST_USER_ID
            )

            self.assertIn(
                "do not provide enough information to explain",
                result["answer"]
            )

            self.assertEqual(result["total_sources"], 1)

            mock_llm.assert_not_awaited()

        print("Unsupported detailed explanation test passed!")


if __name__ == "__main__":
    import unittest

    unittest.main(verbosity=2)