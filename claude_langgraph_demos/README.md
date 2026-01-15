# Claude LangGraph Demos

This repository contains LangGraph implementations of Anthropic's Claude Quickstarts.

## Demos Implemented

### 1. Autonomous Coding Agent
A coding agent capable of listing files, reading/writing code, and running bash commands within a safe workspace. It demonstrates a persistent "stateless loop" architecture where the agent iterates on a task while the file system maintains state.

**Usage:**
```bash
python -m claude_langgraph_demos.autonomous_coding.main --project-dir workspace
```

### 2. Customer Support Agent
A customer support agent using RAG (Retrieval Augmented Generation) with FAISS to answer user queries based on a knowledge base (`dummy_kb.txt`). It features structured output for categorization and mood analysis.

**Usage:**
```bash
# First, setup the KB
python claude_langgraph_demos/customer_support_agent/setup_kb.py

# Run the agent
python -m claude_langgraph_demos.customer_support_agent.agent
```

### 3. Financial Data Analyst
An agent that generates structured JSON data for financial charts (Bar, Line, Pie, etc.) using a tool. This demonstrates how to use agents for data visualization tasks.

**Usage:**
```bash
python -m claude_langgraph_demos.financial_data_analyst.agent
```

### 4. Computer Use Demo (Mock)
A demonstration of Anthropic's "Computer Use" capability using mock tools. Since this runs in a headless environment, it logs actions (mouse clicks, typing, screenshots) instead of executing them on a real GUI.

**Usage:**
```bash
python -m claude_langgraph_demos.computer_use_demo.agent
```

## Setup

Dependencies are managed with `uv`.

```bash
uv sync
```

## Testing

Run the tests using `pytest`:

```bash
uv run python -m pytest
```
