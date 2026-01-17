import pytest
from unittest.mock import MagicMock, patch
from claude_langgraph_demos.computer_use_demo.agent import computer, call_model
from langchain_core.messages import HumanMessage, AIMessage

def test_computer_tool():
    # Test screenshot
    result = computer.invoke({"action": "screenshot"})
    assert result["type"] == "image"

    # Test cursor
    result = computer.invoke({"action": "cursor_position"})
    assert result["x"] == 100

    # Test click
    result = computer.invoke({"action": "left_click"})
    assert "successfully" in result

def test_call_model():
    with patch("claude_langgraph_demos.computer_use_demo.agent.ChatAnthropic") as mock_llm_cls:
        mock_llm = MagicMock()
        mock_bound_llm = MagicMock()

        mock_response = AIMessage(content="Moving mouse", tool_calls=[])
        mock_bound_llm.invoke.return_value = mock_response
        mock_llm.bind_tools.return_value = mock_bound_llm
        mock_llm_cls.return_value = mock_llm

        state = {"messages": [HumanMessage(content="click there")]}
        result = call_model(state)

        assert result["messages"][0] == mock_response

        # Verify model kwargs
        mock_llm_cls.assert_called_with(
            model="claude-3-5-sonnet-20241022",
            temperature=0.0,
            model_kwargs={
                "extra_headers": {
                    "anthropic-beta": "computer-use-2024-10-22"
                }
            }
        )
