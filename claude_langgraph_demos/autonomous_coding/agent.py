import asyncio
import os
from pathlib import Path
from typing import Literal, TypedDict, List
import argparse

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt import ToolNode
from langgraph.checkpoint.memory import MemorySaver

from .tools import ALL_TOOLS, set_project_root
from .prompts.prompts import get_initializer_prompt, get_coding_prompt, copy_spec_to_project

# --- State ---

class AgentState(TypedDict):
    messages: List[BaseMessage]
    iteration: int
    is_first_run: bool

# --- Nodes ---

def call_model(state: AgentState):
    messages = state["messages"]

    # We set the system prompt at the beginning of the flow, so we rely on messages history
    # However, for the very first call in a loop, we might want to ensure the prompt is fresh if needed

    llm = ChatAnthropic(
        model="claude-3-5-sonnet-20241022",
        temperature=0,
        max_tokens=8192,
        max_retries=3
    )
    llm_with_tools = llm.bind_tools(ALL_TOOLS)

    # In this simple implementation, we just pass all messages
    # The system prompt is already in the messages list as the first message
    response = llm_with_tools.invoke(messages)

    return {"messages": [response]}

def should_continue(state: AgentState):
    messages = state["messages"]
    last_message = messages[-1]
    if last_message.tool_calls:
        return "tools"
    return END

# --- Graph ---

def create_agent_graph():
    workflow = StateGraph(AgentState)

    workflow.add_node("agent", call_model)
    tool_node = ToolNode(ALL_TOOLS)
    workflow.add_node("tools", tool_node)

    workflow.add_edge(START, "agent")

    workflow.add_conditional_edges(
        "agent",
        should_continue,
        ["tools", END]
    )

    workflow.add_edge("tools", "agent")

    # We use a memory saver to persist state within a session if we wanted to
    # but here we mainly loop in the main function.
    # However, standard langgraph needs a checkpointer for "thread" persistence if we used it.
    return workflow.compile()

# --- Helpers ---

def get_system_message(is_first_run: bool) -> str:
    if is_first_run:
        return get_initializer_prompt()
    else:
        return get_coding_prompt()

async def run_autonomous_agent(
    project_dir: Path,
    model: str = "claude-3-5-sonnet-20241022",
    max_iterations: int | None = None,
):
    print(f"Starting Autonomous Coding Agent in {project_dir}")
    print(f"Model: {model}")

    project_dir.mkdir(parents=True, exist_ok=True)
    set_project_root(project_dir)

    # Check status
    tests_file = project_dir / "feature_list.json"
    is_first_run = not tests_file.exists()

    if is_first_run:
        print("Fresh start - using initializer prompt.")
        copy_spec_to_project(project_dir)
    else:
        print("Continuing existing project.")

    app = create_agent_graph()

    iteration = 0
    while True:
        iteration += 1
        if max_iterations and iteration > max_iterations:
            print(f"Reached max iterations ({max_iterations}). Stopping.")
            break

        print(f"\n--- Session {iteration} ---")

        system_prompt = get_system_message(is_first_run)

        # We start a "new conversation" each session, but providing the context
        # The agent relies on reading the files (feature_list.json etc) to know where it is.
        # This mirrors the reference implementation which creates a new `client` each loop.

        initial_state = {
            "messages": [SystemMessage(content=system_prompt), HumanMessage(content="Please proceed with the next step.")],
            "iteration": iteration,
            "is_first_run": is_first_run
        }

        # We need to handle the output streaming
        # The reference implementation handles "status" (continue/error).
        # Here we just run the graph until it stops (END).
        # Since we use ChatAnthropic with tools, it will loop Tool<->Agent until the Agent stops calling tools.
        # However, the prompts (especially coding prompt) are designed to do ONE task or a set of tasks and then stop?
        # Actually the prompts usually encourage a loop. But in LangGraph, we define the loop.
        # If the model decides to stop (no tool calls), we break the inner loop and start a new session (outer loop).

        try:
            # We run the graph for this session
            async for event in app.astream(initial_state, config={"recursion_limit": 100}):
                for key, value in event.items():
                    if key == "agent":
                        msg = value["messages"][0]
                        if msg.tool_calls:
                            for tc in msg.tool_calls:
                                print(f"[Tool Call] {tc['name']}")
                        else:
                            print(f"[Assistant] {msg.content[:200]}..." if msg.content else "[Assistant] (No content)")
                    elif key == "tools":
                        # Tool outputs are in the messages
                        # accessing the last message content
                         # print(f"[Tool Output] ...")
                         pass

        except Exception as e:
            print(f"Error in session: {e}")
            # If error, maybe wait and retry?
            await asyncio.sleep(5)
            continue

        # After a session completes (agent stops calling tools), we prepare for the next.
        if is_first_run:
            is_first_run = False # Switch to coding mode for next iterations

        print("Session complete. Waiting before next session...")
        await asyncio.sleep(3)

if __name__ == "__main__":
    # This block is just for testing this file directly
    pass
