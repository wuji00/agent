#!/usr/bin/env python3
"""
Autonomous Coding Agent Demo (LangGraph)
========================================

A minimal harness demonstrating long-running autonomous coding with Claude using LangGraph.
"""

import argparse
import asyncio
import os
import sys
from pathlib import Path

# Add the parent directory to sys.path to allow imports from claude_langgraph_demos
sys.path.append(str(Path(__file__).parents[2]))

from claude_langgraph_demos.autonomous_coding.agent import run_autonomous_agent

# Configuration
DEFAULT_MODEL = "claude-3-5-sonnet-20241022"

def parse_args() -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Autonomous Coding Agent Demo (LangGraph)",
    )

    parser.add_argument(
        "--project-dir",
        type=Path,
        default=Path("./autonomous_demo_project"),
        help="Directory for the project.",
    )

    parser.add_argument(
        "--max-iterations",
        type=int,
        default=None,
        help="Maximum number of agent iterations (default: unlimited)",
    )

    parser.add_argument(
        "--model",
        type=str,
        default=DEFAULT_MODEL,
        help=f"Claude model to use (default: {DEFAULT_MODEL})",
    )

    return parser.parse_args()

def main() -> None:
    """Main entry point."""
    args = parse_args()

    # Check for API key
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("Error: ANTHROPIC_API_KEY environment variable not set")
        return

    # Run the agent
    try:
        asyncio.run(
            run_autonomous_agent(
                project_dir=args.project_dir,
                model=args.model,
                max_iterations=args.max_iterations,
            )
        )
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
    except Exception as e:
        print(f"\nFatal error: {e}")
        raise

if __name__ == "__main__":
    main()
