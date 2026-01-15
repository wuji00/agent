import os
import shutil
from pathlib import Path
from typing import Annotated, TypedDict, Union, Optional
from uuid import uuid4

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage, BaseMessage
from langchain_core.tools import tool
from langgraph.graph import StateGraph, START, END, add_messages
from langgraph.prebuilt import ToolNode
from langgraph.checkpoint.memory import MemorySaver

# --- Configuration ---
PROJECT_ROOT: Path = Path("/tmp/autonomous_coding_workspace")

def set_project_root(path: Path):
    global PROJECT_ROOT
    PROJECT_ROOT = path

# --- Tools ---

def validate_path(path: str) -> Path:
    """Validate that the path is within the project root."""
    try:
        full_path = (PROJECT_ROOT / path).resolve()
        if not str(full_path).startswith(str(PROJECT_ROOT.resolve())):
             raise ValueError(f"Path traversal detected: {path}")
        return full_path
    except ValueError as e:
        raise e
    except Exception as e:
        raise ValueError(f"Invalid path: {path}")

@tool
def list_files(path: str = ".") -> str:
    """List files in a directory."""
    try:
        target_path = validate_path(path)
        if not target_path.exists():
            return f"Directory does not exist: {path}"

        files = [f.name + ("/" if f.is_dir() else "") for f in target_path.iterdir()]
        return "\n".join(sorted(files))
    except Exception as e:
        return f"Error listing files: {e}"

@tool
def read_file(path: str) -> str:
    """Read the content of a file."""
    try:
        target_path = validate_path(path)
        if not target_path.exists():
            return f"File does not exist: {path}"
        if target_path.is_dir():
            return f"Path is a directory: {path}"
        return target_path.read_text()
    except Exception as e:
        return f"Error reading file: {e}"

@tool
def write_file(path: str, content: str) -> str:
    """Write content to a file."""
    try:
        target_path = validate_path(path)
        target_path.parent.mkdir(parents=True, exist_ok=True)
        target_path.write_text(content)
        return f"Successfully wrote to {path}"
    except Exception as e:
        return f"Error writing file: {e}"

@tool
def run_bash_command(command: str) -> str:
    """Run a bash command. ONLY use for file operations, git, or testing."""
    # Security: In a real environment, this should be heavily restricted.
    # For this demo, we assume the environment is already sandboxed.
    # However, we should still enforce CWD is PROJECT_ROOT.
    import subprocess
    try:
        result = subprocess.run(
            command,
            shell=True,
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            timeout=30
        )
        return f"Stdout:\n{result.stdout}\nStderr:\n{result.stderr}"
    except Exception as e:
        return f"Error running command: {e}"

# --- Agent State ---

class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    iteration: int
    is_first_run: bool

# --- Workflow ---

def load_prompt(name: str) -> str:
    """Load a prompt template from the prompts directory."""
    prompt_path = Path(__file__).parent / "prompts" / f"{name}.md"
    return prompt_path.read_text()

def get_initializer_prompt() -> str:
    return load_prompt("initializer_prompt")

def get_coding_prompt() -> str:
    return load_prompt("coding_prompt")

def copy_spec_to_project(project_dir: Path):
    spec_source = Path(__file__).parent / "prompts" / "app_spec.txt"
    spec_dest = project_dir / "app_spec.txt"
    if not spec_dest.exists():
        shutil.copy(spec_source, spec_dest)
        print("Copied app_spec.txt to project directory")

def agent_node(state: AgentState):
    """The main agent node that calls the LLM."""
    messages = state["messages"]
    iteration = state.get("iteration", 0)
    is_first_run = state.get("is_first_run", True)

    # Load prompt based on state
    if is_first_run and iteration == 0:
        system_prompt = get_initializer_prompt()
    else:
        system_prompt = get_coding_prompt()

    # Model Setup
    model = ChatAnthropic(
        model="claude-3-5-sonnet-20241022",
        temperature=0,
        max_tokens_to_sample=4096, # increased for code generation
        model_kwargs={'extra_headers': {'anthropic-beta': 'max-tokens-3-5-sonnet-2024-07-15'}}
    ).bind_tools([list_files, read_file, write_file, run_bash_command])

    # If it's the very first message, prepend the system prompt as a SystemMessage
    # OR if we are switching modes (initializer -> coding), we might need to handle context.
    # The reference implementation clears context between runs ("stateless loop").
    # So we should probably treat each invocation as a fresh start with history if needed,
    # OR follow the memory instructions "autonomous_coding agent employs a 'stateless loop' architecture, where the context window is cleared between iterations while project state is persisted via the file system."

    # Since we are using LangGraph, we can manage state. But if the instruction says "stateless loop",
    # it means we shouldn't pass the entire conversation history of previous iterations to the next one,
    # except maybe what's needed.
    # The reference implementation `run_agent_session` seems to run ONE turn (or a few turns until "continue" or "error").
    # And `run_autonomous_agent` loop creates a NEW client each time.

    # So, effectively, each "step" in the loop is a new conversation with the LLM,
    # but the files on disk persist.

    # In LangGraph, we can simulate this by resetting the messages in the state
    # or by just invoking the model with the prompt + current file state (if the prompt includes it, which it likely does not, the prompt relies on tools to explore).

    # Actually, the reference prompts `initializer_prompt` and `coding_prompt` are System Prompts.
    # The user message is passed in `run_agent_session` as `message`.
    # Wait, in `run_autonomous_agent`:
    # if is_first_run: prompt = get_initializer_prompt()
    # else: prompt = get_coding_prompt()
    # status, response = await run_agent_session(client, prompt, project_dir)

    # And `run_agent_session` does `client.query(message)`.
    # `message` IS the prompt.

    # So the "Prompt" is actually the User Message (or System Message if the SDK handles it differently).
    # Looking at `claude_code_sdk` usage (not visible here but inferred), `query` sends a message.

    # Let's assume we send the prompt as a HumanMessage (or SystemMessage).
    # Usually prompts like "You are an autonomous coding agent..." are SystemMessages.

    # If we are strictly following "stateless loop", we should probably construct the messages list fresh here.

    final_messages = [SystemMessage(content=system_prompt)] + messages

    response = model.invoke(final_messages)

    return {"messages": [response], "iteration": iteration + 1, "is_first_run": False}

def should_continue(state: AgentState):
    """Decide whether to continue or stop."""
    messages = state["messages"]
    last_message = messages[-1]

    if last_message.tool_calls:
        return "tools"
    return END

# Define the graph
def create_agent():
    workflow = StateGraph(AgentState)

    workflow.add_node("agent", agent_node)
    workflow.add_node("tools", ToolNode([list_files, read_file, write_file, run_bash_command]))

    workflow.add_edge(START, "agent")
    workflow.add_conditional_edges("agent", should_continue, ["tools", END])
    workflow.add_edge("tools", "agent") # Loop back to agent to handle tool outputs

    return workflow.compile()

# --- Entry Point ---

def main():
    import argparse
    parser = argparse.ArgumentParser(description="Autonomous Coding Agent")
    parser.add_argument("--project-dir", type=str, default="workspace", help="Project directory")
    parser.add_argument("--max-iterations", type=int, default=10, help="Max iterations")
    args = parser.parse_args()

    project_path = Path(args.project_dir).resolve()
    set_project_root(project_path)

    print(f"Project directory: {project_path}")
    project_path.mkdir(parents=True, exist_ok=True)

    # Check if first run
    tests_file = project_path / "feature_list.json"
    is_first_run = not tests_file.exists()

    if is_first_run:
        copy_spec_to_project(project_path)
        print("Initialized project with app_spec.txt")

    app = create_agent()

    # We need to run the loop manually to simulate the "stateless loop" between iterations
    # because LangGraph's loop is typically for a SINGLE conversation (Turn-based).
    # But here, we want to clear context between "iterations" of the outer loop,
    # but keeping the file system state.

    # However, the `agent_node` uses `ToolNode`. If we return `END`, the graph stops.
    # That corresponds to ONE "session" in the reference code.
    # The reference code has an outer `while True` loop that calls `run_agent_session`.

    # So we should run the graph in a loop.

    iteration = 0
    while iteration < args.max_iterations:
        iteration += 1
        print(f"\n--- Iteration {iteration} ---\n")

        # State for this session
        initial_state = {
            "messages": [], # Start with empty messages (system prompt is added in agent_node)
            "iteration": iteration,
            "is_first_run": is_first_run
        }

        # Run the graph until it finishes (END)
        # The graph handles the multi-turn interaction of Tool Calls.
        # Once the model produces a final response (no tool calls), it hits END.
        result = app.invoke(initial_state)

        # Check if we should continue the OUTER loop
        # In reference: it checks `status` returned by session.
        # Here, the agent stops when it's done with its current thought process.
        # We can treat that as "session complete".

        # Update is_first_run logic
        # After the first successful run, it's no longer first run.
        if is_first_run and (project_path / "feature_list.json").exists():
            is_first_run = False

        # Optional: Add a delay or user check?
        # The reference has AUTO_CONTINUE_DELAY_SECONDS = 3

        # If the model says "Task Completed" or similar, we might want to stop.
        # But the reference runs until max_iterations or user interruption.

        final_msg = result["messages"][-1]
        print(f"Agent Response: {final_msg.content}")

if __name__ == "__main__":
    main()
