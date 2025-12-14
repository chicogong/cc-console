"""
pytest 配置和共享 fixtures
"""
import tempfile
from pathlib import Path
import pytest


@pytest.fixture
def temp_dir():
    """创建临时目录。"""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def mock_project_dir(temp_dir):
    """创建模拟项目目录结构。"""
    # 创建 .claude 目录
    claude_dir = temp_dir / ".claude"
    claude_dir.mkdir()

    # 创建子目录
    (claude_dir / "skills").mkdir()
    (claude_dir / "commands").mkdir()
    (claude_dir / "agents").mkdir()

    # 创建 .mcp.json
    mcp_config = temp_dir / ".mcp.json"
    mcp_config.write_text('{"servers": {}}')

    return temp_dir


@pytest.fixture
def sample_mcp_config():
    """示例 MCP 配置。"""
    return {
        "servers": {
            "test-server": {
                "transport": {
                    "type": "stdio",
                    "command": "npx",
                    "args": ["-y", "@test/server"]
                }
            },
            "http-server": {
                "transport": {
                    "type": "sse",
                    "url": "http://localhost:3000/sse"
                }
            }
        }
    }
