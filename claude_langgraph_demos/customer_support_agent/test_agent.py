import pytest
from unittest.mock import MagicMock, patch
from claude_langgraph_demos.customer_support_agent.agent import retrieve, generate_response, AgentResponse, RedirectToAgent
from langchain_core.messages import HumanMessage, SystemMessage

def test_retrieve():
    # Mock FAISS
    with patch("claude_langgraph_demos.customer_support_agent.agent.FAISS") as mock_faiss, \
         patch("claude_langgraph_demos.customer_support_agent.agent.HuggingFaceEmbeddings") as mock_embeddings:

        mock_db = MagicMock()
        mock_doc = MagicMock()
        mock_doc.page_content = "Relevant context"
        mock_db.similarity_search.return_value = [mock_doc]
        mock_faiss.load_local.return_value = mock_db

        state = {"messages": [HumanMessage(content="help me")], "context": "", "final_response": None}
        result = retrieve(state)

        assert result["context"] == "Relevant context"

def test_generate_response():
    # Mock ChatAnthropic
    with patch("claude_langgraph_demos.customer_support_agent.agent.ChatAnthropic") as mock_llm_cls:
        mock_llm = MagicMock()
        mock_structured_llm = MagicMock()

        expected_response = AgentResponse(
            thinking="I should help",
            response="Here is help",
            user_mood="neutral",
            suggested_questions=["Why?"],
            debug={},
            matched_categories=["technical"],
            redirect_to_agent=None
        )

        mock_structured_llm.invoke.return_value = expected_response
        mock_llm.with_structured_output.return_value = mock_structured_llm
        mock_llm_cls.return_value = mock_llm

        state = {
            "messages": [HumanMessage(content="help me")],
            "context": "Relevant context",
            "final_response": None
        }

        result = generate_response(state)

        assert result["final_response"] == expected_response
        assert result["final_response"].debug["context_used"] is True

def test_generate_response_no_context():
    # Mock ChatAnthropic
    with patch("claude_langgraph_demos.customer_support_agent.agent.ChatAnthropic") as mock_llm_cls:
        mock_llm = MagicMock()
        mock_structured_llm = MagicMock()

        expected_response = AgentResponse(
            thinking="I should help",
            response="Here is help",
            user_mood="neutral",
            suggested_questions=["Why?"],
            debug={},
            matched_categories=["technical"],
            redirect_to_agent=None
        )

        mock_structured_llm.invoke.return_value = expected_response
        mock_llm.with_structured_output.return_value = mock_structured_llm
        mock_llm_cls.return_value = mock_llm

        state = {
            "messages": [HumanMessage(content="help me")],
            "context": "",
            "final_response": None
        }

        result = generate_response(state)

        assert result["final_response"] == expected_response
        assert result["final_response"].debug["context_used"] is False
