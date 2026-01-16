import os
import glob
import subprocess
from pathlib import Path
from typing import List, Optional, Literal, Dict, Any
from langchain_core.tools import tool

# Import security hook. We will adapt it to synchronous execution or run it here.
# Since the security hook in the reference was async and designed for a different SDK,
# we will implement the validation logic directly inside the Bash tool or a helper.
from .security import extract_commands, split_command_segments, ALLOWED_COMMANDS, COMMANDS_NEEDING_EXTRA_VALIDATION, validate_pkill_command, validate_chmod_command, validate_init_script, get_command_for_validation

# Global variable to store project root. In a more complex setup, this would be passed via context.
# But for tools defined with @tool, passing context is trickier without binding.
# We will use a setup function to set this.
PROJECT_ROOT: Optional[Path] = None

def set_project_root(path: Path):
    global PROJECT_ROOT
    PROJECT_ROOT = path.resolve()

def validate_path(path: str) -> Path:
    """Ensure path is within PROJECT_ROOT."""
    if PROJECT_ROOT is None:
        raise ValueError("Project root not set.")

    # Handle absolute paths that are actually within the root
    full_path = (PROJECT_ROOT / path).resolve()

    try:
        full_path.relative_to(PROJECT_ROOT)
    except ValueError:
        raise ValueError(f"Access denied: {path} is outside project root {PROJECT_ROOT}")

    return full_path

@tool
def read_file(path: str):
    """
    Read the content of a file.
    """
    try:
        full_path = validate_path(path)
        if not full_path.exists():
            return f"Error: File {path} does not exist."
        if not full_path.is_file():
            return f"Error: {path} is not a file."
        return full_path.read_text(encoding="utf-8")
    except Exception as e:
        return f"Error reading file: {e}"

@tool
def write_file(path: str, content: str):
    """
    Write content to a file. Overwrites if exists. Creates directories if needed.
    """
    try:
        full_path = validate_path(path)
        full_path.parent.mkdir(parents=True, exist_ok=True)
        full_path.write_text(content, encoding="utf-8")
        return f"Successfully wrote to {path}"
    except Exception as e:
        return f"Error writing file: {e}"

@tool
def list_files(path: str = "."):
    """
    List files in a directory.
    """
    try:
        full_path = validate_path(path)
        if not full_path.exists():
            return f"Error: Path {path} does not exist."

        # Use simple ls-like output
        items = []
        for item in full_path.iterdir():
            if item.is_dir():
                items.append(f"{item.name}/")
            else:
                items.append(item.name)
        return "\n".join(sorted(items))
    except Exception as e:
        return f"Error listing files: {e}"

@tool
def bash(command: str):
    """
    Run a bash command.
    """
    if PROJECT_ROOT is None:
        return "Error: Project root not set."

    # --- Security Validation ---
    # Adapted from security.py async hook to synchronous validation

    commands = extract_commands(command)
    if not commands:
        return f"Error: Could not parse command: {command}"

    segments = split_command_segments(command)

    for cmd in commands:
        if cmd not in ALLOWED_COMMANDS:
            return f"Error: Command '{cmd}' is not allowed."

        if cmd in COMMANDS_NEEDING_EXTRA_VALIDATION:
             # Find the specific segment containing this command
            cmd_segment = get_command_for_validation(cmd, segments)
            if not cmd_segment:
                cmd_segment = command  # Fallback to full command

            allowed = True
            reason = ""

            if cmd == "pkill":
                allowed, reason = validate_pkill_command(cmd_segment)
            elif cmd == "chmod":
                allowed, reason = validate_chmod_command(cmd_segment)
            elif cmd == "init.sh":
                allowed, reason = validate_init_script(cmd_segment)

            if not allowed:
                return f"Error: Command blocked. {reason}"

    # --- Execution ---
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
            output += f"\nSTDERR:\n{result.stderr}"
        return output
    except subprocess.TimeoutExpired:
        return "Error: Command timed out."
    except Exception as e:
        return f"Error executing command: {e}"

def get_tools():
    return [read_file, write_file, list_files, bash]
