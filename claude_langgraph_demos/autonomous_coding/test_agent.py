import pytest
from unittest.mock import MagicMock, patch
from pathlib import Path
from claude_langgraph_demos.autonomous_coding.main import create_agent, list_files, read_file, write_file, validate_path, set_project_root

@pytest.fixture
def mock_project_root(tmp_path):
    set_project_root(tmp_path)
    return tmp_path

def test_tools(mock_project_root):
    # Test write_file
    result = write_file.invoke({"path": "test.txt", "content": "hello world"})
    assert "Successfully wrote" in result
    assert (mock_project_root / "test.txt").read_text() == "hello world"

    # Test read_file
    result = read_file.invoke({"path": "test.txt"})
    assert result == "hello world"

    # Test list_files
    result = list_files.invoke({"path": "."})
    assert "test.txt" in result

def test_validate_path_security(mock_project_root):
    # Test path traversal
    with pytest.raises(ValueError, match="Path traversal detected"):
        validate_path("../outside.txt")

    # Test valid path
    path = validate_path("inside.txt")
    assert path == mock_project_root / "inside.txt"

def test_agent_creation():
    agent = create_agent()
    assert agent is not None
