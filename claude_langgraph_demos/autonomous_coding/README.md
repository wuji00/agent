# Autonomous Coding Agent (LangGraph)

This is a LangGraph implementation of the Autonomous Coding Agent demo. It uses a "Two-Agent Pattern" (implemented as a single graph with different system prompts) to build an application iteratively.

## Features

*   **Initializer Mode**: Sets up the project structure, creates a feature list, and initializes git.
*   **Coding Mode**: Iteratively implements features from `feature_list.json`, running tests and updating progress.
*   **Security**: Restricted file access (only within project dir) and restricted bash commands.

## Usage

1.  Make sure you are in the root of the repo.
2.  Set your API key: `export ANTHROPIC_API_KEY=sk-...`
3.  Run the agent:

```bash
python -m claude_langgraph_demos.autonomous_coding.main --project-dir ./generations/my_project
```

## Structure

*   `main.py`: Entry point.
*   `agent.py`: Defines the LangGraph workflow and session logic.
*   `tools.py`: File system and bash tools with security checks.
*   `security.py`: Bash command validation logic.
*   `prompts/`: Contains the prompts and app spec.
