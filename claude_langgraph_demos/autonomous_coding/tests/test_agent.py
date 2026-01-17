import pytest
from unittest.mock import MagicMock
from langchain_core.messages import AIMessage
from langchain_core.runnables import Runnable
from claude_langgraph_demos.autonomous_coding.agent import create_agent

class FakeLLM(Runnable):
    def bind_tools(self, tools):
        return self

    def invoke(self, input, config=None, **kwargs):
        return AIMessage(content="Mock response", tool_calls=[])

def test_create_agent_structure(monkeypatch):
    # Mock ChatAnthropic
    monkeypatch.setattr("claude_langgraph_demos.autonomous_coding.agent.ChatAnthropic", lambda **kwargs: FakeLLM())

    graph = create_agent("mock-model")
    assert graph is not None

    # Verify graph has expected nodes
    assert "agent" in graph.nodes
    assert "tools" in graph.nodes
