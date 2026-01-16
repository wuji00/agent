import argparse
import time
import shutil
from pathlib import Path
from typing import Annotated, TypedDict, List, Literal, Optional
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage
from langgraph.graph import StateGraph, START, END, add_messages
from langgraph.prebuilt import ToolNode
from .tools import get_tools, set_project_root, validate_path

# --- Configuration ---
AUTO_CONTINUE_DELAY_SECONDS = 3

# --- Prompts ---
def get_prompt_content(filename: str) -> str:
    # Assuming prompts are in ./prompts relative to this file
    current_dir = Path(__file__).parent
    prompt_path = current_dir / "prompts" / filename
    return prompt_path.read_text(encoding="utf-8")

def get_initializer_prompt() -> str:
    return get_prompt_content("initializer_prompt.md")

def get_coding_prompt() -> str:
    return get_prompt_content("coding_prompt.md")

def copy_spec_to_project(project_dir: Path):
    spec_content = get_prompt_content("app_spec.txt")
    target_path = project_dir / "app_spec.txt"
    target_path.write_text(spec_content, encoding="utf-8")

# --- State ---

class AgentState(TypedDict):
    messages: Annotated[List[BaseMessage], add_messages]

# --- Nodes ---

def create_agent_graph(model_name: str, tools: list, system_prompt: str):

    def call_model(state: AgentState):
        messages = state["messages"]
        # Ensure system prompt is present.
        # In this loop design, we pass the "Prompt" (Initializer/Coding) as the USER message.
        # But we also need a system prompt for the agent's persona.
        # The Claude SDK Client in reference has: system_prompt="You are an expert full-stack developer..."

        base_system_prompt = "You are an expert full-stack developer building a production-quality web application."

        # We prepend the system prompt.
        # Note: ChatAnthropic handles SystemMessage specially.

        # Check if SystemMessage is already in messages (it shouldn't be if we construct it fresh)
        # But we can just prepend it here for the invoke call.

        prompt_messages = [SystemMessage(content=base_system_prompt)] + messages

        llm = ChatAnthropic(model=model_name, temperature=0.5, max_tokens=4096)
        llm_with_tools = llm.bind_tools(tools)

        response = llm_with_tools.invoke(prompt_messages)
        return {"messages": [response]}

    def should_continue(state: AgentState):
        messages = state["messages"]
        last_message = messages[-1]
        if last_message.tool_calls:
            return "tools"
        return END

    workflow = StateGraph(AgentState)
    workflow.add_node("agent", call_model)
    tool_node = ToolNode(tools)
    workflow.add_node("tools", tool_node)

    workflow.add_edge(START, "agent")
    workflow.add_conditional_edges("agent", should_continue, ["tools", END])
    workflow.add_edge("tools", "agent")

    return workflow.compile()

# --- Main Loop ---

def run_session(project_dir: Path, model: str, prompt_text: str, iteration: int):
    print(f"\n--- Starting Session {iteration} ---")

    tools = get_tools()
    app = create_agent_graph(model, tools, "")

    # Initial state with the main prompt as a HumanMessage
    initial_message = HumanMessage(content=prompt_text)
    state = {"messages": [initial_message]}

    print("Sending prompt to agent...")

    # We want to stream the output to show progress
    final_state = None
    try:
        for event in app.stream(state, stream_mode="values"):
            # event["messages"] contains the full history at that point
            if "messages" in event:
                last_msg = event["messages"][-1]
                if isinstance(last_msg, AIMessage):
                    if last_msg.tool_calls:
                        for tc in last_msg.tool_calls:
                            print(f"[Tool Call] {tc['name']}")
                    elif last_msg.content:
                        # Print only if it's new content?
                        # stream_mode="values" returns full state.
                        # It's better to just print the last message content if it's text.
                         print(f"[Assistant] {last_msg.content[:200]}..." if len(last_msg.content) > 200 else f"[Assistant] {last_msg.content}")
                elif isinstance(last_msg, HumanMessage):
                    pass # Don't print the huge prompt again

            final_state = event

    except Exception as e:
        print(f"Error in session: {e}")
        return "error"

    return "continue"

def main():
    parser = argparse.ArgumentParser(description="Autonomous Coding Agent Demo")
    parser.add_argument("--project-dir", type=str, default="autonomous_demo_project", help="Directory for the project")
    parser.add_argument("--max-iterations", type=int, default=None, help="Max agent iterations")
    parser.add_argument("--model", type=str, default="claude-3-5-sonnet-20241022", help="Claude model to use")

    args = parser.parse_args()

    project_dir = Path(args.project_dir).resolve()
    print(f"Project Directory: {project_dir}")

    # Set global project root for tools
    set_project_root(project_dir)

    # Create project directory
    project_dir.mkdir(parents=True, exist_ok=True)

    # Check if fresh start
    tests_file = project_dir / "feature_list.json"
    is_first_run = not tests_file.exists()

    if is_first_run:
        print("Fresh start - will use initializer agent")
        copy_spec_to_project(project_dir)
    else:
        print("Continuing existing project")

    iteration = 0
    while True:
        iteration += 1
        if args.max_iterations and iteration > args.max_iterations:
            print("Reached max iterations.")
            break

        if is_first_run:
            prompt = get_initializer_prompt()
            # is_first_run remains True for the prompt selection, but we flip it after the session?
            # Actually, logic:
            # If is_first_run is True at start of loop -> Use Initializer.
            # Next loop -> is_first_run should be False.
            pass
        else:
            prompt = get_coding_prompt()

        status = run_session(project_dir, args.model, prompt, iteration)

        if is_first_run:
            is_first_run = False

        if status == "error":
            print("Session failed. Retrying in 3s...")
            time.sleep(AUTO_CONTINUE_DELAY_SECONDS)
        else:
            print(f"Session complete. Continuing in {AUTO_CONTINUE_DELAY_SECONDS}s...")
            time.sleep(AUTO_CONTINUE_DELAY_SECONDS)

if __name__ == "__main__":
    main()
