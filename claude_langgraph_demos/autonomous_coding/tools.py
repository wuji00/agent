import asyncio
import os
from pathlib import Path
from typing import Optional, Any

from langchain_core.tools import tool
from .security import bash_security_hook

# Global variable for project root
_PROJECT_ROOT: Optional[Path] = None


def set_project_root(path: Path) -> None:
    """Set the project root directory for security validation."""
    global _PROJECT_ROOT
    _PROJECT_ROOT = path.resolve()


def get_project_root() -> Path:
    """Get the project root directory."""
    if _PROJECT_ROOT is None:
        raise ValueError("Project root not set")
    return _PROJECT_ROOT


def validate_path(path: str | Path) -> Path:
    """Validate that the path is within the project root."""
    root = get_project_root()
    # Handle absolute paths that are already inside root
    if isinstance(path, Path) and path.is_absolute():
        try:
            path.relative_to(root)
            return path
        except ValueError:
            pass # Fall through to resolve logic

    # Resolve relative to root
    p = Path(path)
    if p.is_absolute():
        abs_path = p.resolve()
    else:
        abs_path = (root / path).resolve()

    try:
        abs_path.relative_to(root)
    except ValueError:
        raise ValueError(f"Path traversal attempted: {path} is outside project root {root}")
    return abs_path


@tool
async def bash(command: str) -> str:
    """Run a bash command.

    The command will be executed in the project root directory.
    Only allowed commands are permitted (see security policy).
    """
    # Security check
    input_data = {"tool_name": "Bash", "tool_input": {"command": command}}

    # Run async hook
    result = await bash_security_hook(input_data)

    if result.get("decision") == "block":
        return f"Command blocked by security hook: {result.get('reason')}"

    try:
        # Run command
        process = await asyncio.create_subprocess_shell(
            command,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd=get_project_root(),
        )
        # 2 minute timeout
        try:
            stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=120)
            output = stdout.decode()
            if stderr:
                output += f"\nStderr: {stderr.decode()}"
            return output
        except asyncio.TimeoutError:
             process.kill()
             return "Command timed out after 120 seconds"
    except Exception as e:
        return f"Error executing command: {str(e)}"


@tool
def read_file(path: str) -> str:
    """Read the content of a file."""
    try:
        safe_path = validate_path(path)
        if not safe_path.exists():
            return f"File not found: {path}"
        return safe_path.read_text()
    except Exception as e:
        return f"Error reading file: {str(e)}"


@tool
def write_file(path: str, content: str) -> str:
    """Write content to a file."""
    try:
        safe_path = validate_path(path)
        safe_path.parent.mkdir(parents=True, exist_ok=True)
        safe_path.write_text(content)
        return f"Successfully wrote to {path}"
    except Exception as e:
        return f"Error writing file: {str(e)}"


@tool
def list_files(path: str = ".") -> str:
    """List files in a directory."""
    try:
        safe_path = validate_path(path)
        if not safe_path.exists():
            return f"Directory not found: {path}"

        # List files in the directory (non-recursive to avoid huge output)
        items = []
        for p in safe_path.iterdir():
            if p.name.startswith("."):
                continue
            if p.is_dir():
                items.append(f"{p.name}/")
            else:
                items.append(p.name)
        return "\n".join(sorted(items))
    except Exception as e:
        return f"Error listing files: {str(e)}"

# --- Mock Browser Tools ---

@tool
def puppeteer_navigate(url: str) -> str:
    """Navigate a browser to a URL. (Mock)"""
    return f"Navigated to {url}"

@tool
def puppeteer_screenshot(path: str) -> str:
    """Take a screenshot of the current page. (Mock)"""
    return f"Screenshot saved to {path} (Mock)"

@tool
def puppeteer_click(selector: str) -> str:
    """Click an element on the page. (Mock)"""
    return f"Clicked element {selector}"

@tool
def puppeteer_fill(selector: str, value: str) -> str:
    """Fill an input field with value. (Mock)"""
    return f"Filled {selector} with {value}"

@tool
def puppeteer_evaluate(script: str) -> str:
    """Execute JavaScript in the browser. (Mock)"""
    return f"Executed script: {script}"
