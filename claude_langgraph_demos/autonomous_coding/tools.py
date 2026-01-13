import os
import glob
import shlex
import subprocess
from typing import Annotated, List, Optional
from pathlib import Path
from langchain_core.tools import tool
from .security import validate_bash_command

# Global variable to store the project root
PROJECT_ROOT: Optional[Path] = None

def set_project_root(path: Path):
    global PROJECT_ROOT
    PROJECT_ROOT = path.resolve()

def _ensure_in_project(path: str) -> Path:
    """Ensure the path is within the project root."""
    if PROJECT_ROOT is None:
        raise ValueError("Project root not set")

    # Resolve the path relative to PROJECT_ROOT
    full_path = (PROJECT_ROOT / path).resolve()

    # Check if the resolved path is within PROJECT_ROOT
    if not str(full_path).startswith(str(PROJECT_ROOT)):
        raise ValueError(f"Access denied: {path} is outside project root")

    return full_path

@tool
def read_file(filepath: Annotated[str, "The path of the file to read, relative to project root."]):
    """Reads the content of the specified file."""
    try:
        full_path = _ensure_in_project(filepath)
        if not full_path.exists():
            return f"Error: File {filepath} does not exist."
        return full_path.read_text()
    except Exception as e:
        return f"Error reading file {filepath}: {e}"

@tool
def write_file(
    filepath: Annotated[str, "The path of the file to create or overwrite, relative to project root."],
    content: Annotated[str, "The content to write to the file."]
):
    """Writes content to a file. Creates directories if needed."""
    try:
        full_path = _ensure_in_project(filepath)
        full_path.parent.mkdir(parents=True, exist_ok=True)
        full_path.write_text(content)
        return f"Successfully wrote to {filepath}"
    except Exception as e:
        return f"Error writing file {filepath}: {e}"

@tool
def list_files(
    path: Annotated[str, "The directory path to list files from, relative to project root. Defaults to root."] = "."
):
    """Lists files in a directory."""
    try:
        full_path = _ensure_in_project(path)
        if not full_path.exists():
            return f"Error: Directory {path} does not exist."

        # Simple listing
        items = os.listdir(full_path)
        # Sort directories first, then files
        items.sort(key=lambda x: (not (full_path / x).is_dir(), x))

        result = []
        for item in items:
            is_dir = (full_path / item).is_dir()
            result.append(f"{item}{'/' if is_dir else ''}")

        return "\n".join(result)
    except Exception as e:
        return f"Error listing files in {path}: {e}"

@tool
def bash(
    command: Annotated[str, "The bash command to run."]
):
    """
    Run a bash command.
    Only allowed commands are permitted (ls, cat, head, tail, wc, grep, cp, mkdir, chmod, pwd, npm, node, git, ps, lsof, sleep, pkill, init.sh).
    """
    if PROJECT_ROOT is None:
        return "Error: Project root not set."

    # Validate command
    validation = validate_bash_command(command)
    if validation:
        return f"Security Error: {validation.get('reason', 'Command blocked')}"

    try:
        # Run command in project root
        result = subprocess.run(
            command,
            shell=True,
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            timeout=120 # 2 minute timeout
        )

        output = result.stdout
        if result.stderr:
            output += f"\nStderr: {result.stderr}"

        return output
    except subprocess.TimeoutExpired:
        return "Error: Command timed out."
    except Exception as e:
        return f"Error running command: {e}"

# List of tools to be used by the agent
ALL_TOOLS = [read_file, write_file, list_files, bash]
