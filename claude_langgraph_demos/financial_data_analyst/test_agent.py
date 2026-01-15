import pytest
from unittest.mock import MagicMock, patch
from claude_langgraph_demos.financial_data_analyst.agent import generate_graph_data, call_model
from langchain_core.messages import HumanMessage, AIMessage

def test_generate_graph_data():
    result = generate_graph_data.invoke({
        "chartType": "bar",
        "general_config": {"title": "Test Chart"},
        "data": [{"x": 1, "y": 2}],
        "chartConfig": {}
    })

    assert result["status"] == "success"
    assert result["chart_data"]["chartType"] == "bar"
    assert result["chart_data"]["config"]["title"] == "Test Chart"

def test_call_model():
    with patch("claude_langgraph_demos.financial_data_analyst.agent.ChatAnthropic") as mock_llm_cls:
        mock_llm = MagicMock()
        mock_bound_llm = MagicMock()

        mock_response = AIMessage(content="Here is a chart", tool_calls=[])
        mock_bound_llm.invoke.return_value = mock_response
        mock_llm.bind_tools.return_value = mock_bound_llm
        mock_llm_cls.return_value = mock_llm

        state = {"messages": [HumanMessage(content="analyze revenue")]}
        result = call_model(state)

        assert result["messages"][0] == mock_response
