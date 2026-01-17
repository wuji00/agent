# Autonomous Coding Agent (LangGraph)

This directory contains a LangGraph implementation of the Autonomous Coding Agent demo.
It replicates the functionality of the original `autonomous-coding` demo but uses LangGraph for the agent workflow.

## Overview

The agent operates in a loop:
1.  **Initializer Phase**: Reads `app_spec.txt` and generates `feature_list.json` with test cases.
2.  **Coding Phase**: Iteratively picks a feature, implements it, and "verifies" it.
3.  **Persistence**: State is persisted in `feature_list.json` and git commits.
4.  **Stateless Sessions**: Each session is a fresh context, mimicking the stateless nature of the original demo.

## Security

Security is enforced via `security.py` (reused from the original demo) and `tools.py`.
-   **Bash Restricted**: Only allowed commands are permitted.
-   **Path Restricted**: File operations are confined to the project root.

## Browser Automation (Mock)

The original demo expects the agent to verify changes using browser automation tools (Puppeteer).
In this implementation, **browser tools are MOCKED**.
-   `puppeteer_navigate`
-   `puppeteer_screenshot`
-   `puppeteer_click`
-   `puppeteer_fill`
-   `puppeteer_evaluate`

These tools log actions but do not perform real browser interactions. This allows the agent to proceed with its workflow ("verifying" features) without requiring a complex headless browser setup in this environment.

**Note**: Since verification is mocked, the agent effectively assumes its changes work if the "tests" pass (which are also often manual or based on these tools). In a real deployment, you would replace these mocks with `playwright` or `puppeteer` tools.

## Usage

```bash
# Run from the root of the repo
python -m claude_langgraph_demos.autonomous_coding.main --project-dir ./generations/my_project
```

Ensure `ANTHROPIC_API_KEY` is set in your environment or `.env` file.
