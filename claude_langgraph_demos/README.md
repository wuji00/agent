# Claude LangGraph Demos

This repository contains LangGraph implementations of the demos found in `anthropics/claude-quickstarts`.

## Demos

1.  **Customer Support Agent**:
    *   Location: `customer_support_agent/`
    *   Description: A RAG-based support agent using FAISS and Claude.
    *   Run: `python agent.py` (ensure `setup_kb.py` has been run first).

2.  **Financial Data Analyst**:
    *   Location: `financial_data_analyst/`
    *   Description: An agent that uses a tool to generate financial charts.
    *   Run: `python agent.py`.

3.  **Computer Use Demo**:
    *   Location: `computer_use_demo/`
    *   Description: A demonstration of the Computer Use beta (mocked execution).
    *   Run: `python agent.py`.

4.  **Autonomous Coding Agent**:
    *   Location: `autonomous_coding/`
    *   Description: A long-running agent that builds applications using tools and persistence.
    *   Run: `python -m claude_langgraph_demos.autonomous_coding.main --project-dir my_project`.

5.  **Autonomous Coding Agent**:
    *   Location: `autonomous_coding/`
    *   Description: A long-running autonomous coding agent that builds an app based on a spec.
    *   Run: `python -m claude_langgraph_demos.autonomous_coding.main`.

## Requirements

*   Python 3.12+
*   `uv` for dependency management (optional, or use pip).
*   Anthropic API Key set in `.env` or environment variable `ANTHROPIC_API_KEY`.

## Setup

1.  Install dependencies:
    ```bash
    uv sync
    # OR
    pip install -r requirements.txt
    ```

2.  Set API Key:
    ```bash
    export ANTHROPIC_API_KEY=sk-ant-...
    ```
