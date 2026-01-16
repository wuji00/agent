# Progress Notes

## Autonomous Coding Agent Implementation

Implemented the `autonomous_coding` demo using LangChain and LangGraph.

### Key Components:
- **Directory Structure**: Created `claude_langgraph_demos/autonomous_coding/`.
- **Tools**: Implemented `BashTool` (with security validation ported from reference), `read_file`, `write_file`, `list_files` in `tools.py`.
- **Security**: Ported `security.py` logic (allowlist, specific command validation) and integrated it into `BashTool`.
- **Agent Logic**: Implemented `main.py` which:
    - Checks for project existence (`feature_list.json`).
    - Selects the appropriate prompt (`Initializer` vs `Coding`).
    - Constructs a `StateGraph` with `ChatAnthropic` and tools.
    - Runs the agent loop, simulating the session-based architecture of the reference demo.
- **Prompts**: Copied original prompts (`initializer_prompt.md`, `coding_prompt.md`, `app_spec.txt`) to `prompts/`.

### Usage:
Run the agent via module execution:
```bash
python -m claude_langgraph_demos.autonomous_coding.main --project-dir my_project
```

### Verification:
- Verified that the agent logic correctly identifies a fresh start and attempts to run the initialization phase (confirmed via prompt logs and authentication error which validates the graph execution).
- Verified imports and basic structure for other demos (`computer_use_demo`, `financial_data_analyst`, `customer_support_agent`).
