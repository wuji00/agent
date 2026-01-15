# Notes

## Progress

- [x] Explored `anthropics/claude-quickstarts`.
- [x] Implemented `autonomous_coding` using LangGraph.
    - Ported prompts.
    - Implemented tools with path validation security.
    - Implemented `stateless loop` logic.
    - Fixed `AgentState` to use `add_messages` for proper history management.
- [x] Verified/Implemented `customer_support_agent`.
    - Uses FAISS for RAG.
    - Uses Structured Output for categorization.
- [x] Verified/Implemented `financial_data_analyst`.
    - Fixed a bug where `config` argument in tool conflicted with LangChain's `RunnableConfig`. Renamed to `general_config`.
- [x] Verified/Implemented `computer_use_demo`.
    - Uses Mock tools for headless environment.
    - Configures `anthropic-beta: computer-use-2024-10-22`.

## Learnings

- **LangGraph State**: Always use `Annotated[list[BaseMessage], add_messages]` for message history in `StateGraph`. Without `add_messages`, the state is overwritten, breaking conversation history and tool usage.
- **LangChain Tools**: Avoid using `config` as an argument name in `@tool` functions, as it is reserved for `RunnableConfig`.
- **Computer Use**: The beta header `computer-use-2024-10-22` is required in `model_kwargs` for `ChatAnthropic`.
- **Autonomous Coding**: The "stateless loop" concept (clearing context but persisting files) can be simulated in LangGraph by instantiating a new graph run or resetting state, but care must be taken with how the `SystemMessage` is injected.

## Verification

All 4 demos have corresponding tests in `test_agent.py` files and pass with `pytest`.
