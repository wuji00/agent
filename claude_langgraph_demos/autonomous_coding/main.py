import argparse
import asyncio
import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage
from .agent import create_agent
from .prompts_utils import get_initializer_prompt, get_coding_prompt, copy_spec_to_project
from .tools import set_project_root

DEFAULT_MODEL = "claude-3-5-sonnet-20241022"


async def run_autonomous_loop(project_dir: Path, model: str, max_iterations: int | None):
    print(f"Project directory: {project_dir}")
    project_dir.mkdir(parents=True, exist_ok=True)
    set_project_root(project_dir)

    # Initialize app spec
    copy_spec_to_project(project_dir)

    iteration = 0
    while True:
        iteration += 1
        if max_iterations and iteration > max_iterations:
            print("Max iterations reached.")
            break

        print(f"\n--- Session {iteration} ---")

        # Check if initialized
        feature_list = project_dir / "feature_list.json"
        is_first_run = not feature_list.exists()

        if is_first_run:
            print("Running Initializer Agent...")
            prompt = get_initializer_prompt()
        else:
            print("Running Coding Agent...")
            prompt = get_coding_prompt()

        # Create fresh agent (stateless)
        agent = create_agent(model)

        # Initial state
        state = {"messages": [HumanMessage(content=prompt)]}

        # Run agent
        try:
            async for event in agent.astream(state):
                for key, value in event.items():
                    if key == "agent":
                        msg = value["messages"][0]
                        if msg.tool_calls:
                            for tc in msg.tool_calls:
                                print(f"[Tool Call] {tc['name']}")
                        else:
                            content = msg.content
                            if isinstance(content, str):
                                print(f"[Assistant] {content}")
                            else:
                                for block in content:
                                    if isinstance(block, dict) and block.get("type") == "text":
                                        print(f"[Assistant] {block.get('text')}")
                                    elif hasattr(block, "text"):
                                         print(f"[Assistant] {block.text}")

                    elif key == "tools":
                        print("[Tool Result] Done")
        except Exception as e:
            print(f"Error in session: {e}")
            # If error is severe, maybe break? But loop should continue usually.

        print("\nSession complete. Pausing before next session...")
        await asyncio.sleep(3)


def main():
    load_dotenv()

    parser = argparse.ArgumentParser()
    parser.add_argument("--project-dir", type=Path, default=Path("./autonomous_demo_project"))
    parser.add_argument("--max-iterations", type=int, default=None)
    parser.add_argument("--model", type=str, default=DEFAULT_MODEL)
    args = parser.parse_args()

    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("ANTHROPIC_API_KEY not set")
        return

    # Handle relative paths to be under generations like original demo
    project_dir = args.project_dir
    if not project_dir.is_absolute() and not str(project_dir).startswith("generations"):
        project_dir = Path("generations") / project_dir

    asyncio.run(run_autonomous_loop(project_dir, args.model, args.max_iterations))


if __name__ == "__main__":
    main()
