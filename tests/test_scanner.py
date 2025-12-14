"""
测试扫描器模块
"""
import json
import pytest
from pathlib import Path
from cc_console.scanner import Scanner, MCPServer, Skill, Command, Agent


class TestScanner:
    """测试 Scanner 类。"""

    def test_scan_empty_project(self, mock_project_dir):
        """测试扫描空项目。"""
        scanner = Scanner(mock_project_dir)
        result = scanner.scan_all()

        assert result is not None
        assert len(result.mcp_servers) == 0
        assert len(result.skills) == 0
        assert len(result.commands) == 0
        assert len(result.agents) == 0

    def test_scan_mcp_servers_stdio(self, mock_project_dir):
        """测试扫描 stdio 类型的 MCP 服务器。"""
        # 创建 .mcp.json
        mcp_config = {
            "servers": {
                "test-server": {
                    "transport": {
                        "type": "stdio",
                        "command": "npx",
                        "args": ["-y", "@test/server"]
                    }
                }
            }
        }
        mcp_file = mock_project_dir / ".mcp.json"
        mcp_file.write_text(json.dumps(mcp_config))

        scanner = Scanner(mock_project_dir)
        result = scanner.scan_all()

        assert len(result.mcp_servers) == 1
        server = result.mcp_servers[0]
        assert server.name == "test-server"
        assert server.transport_type == "stdio"
        assert server.command == "npx"
        assert server.scope == "project"

    def test_scan_mcp_servers_sse(self, mock_project_dir):
        """测试扫描 SSE 类型的 MCP 服务器。"""
        # 创建 .mcp.json
        mcp_config = {
            "servers": {
                "http-server": {
                    "transport": {
                        "type": "sse",
                        "url": "http://localhost:3000/sse"
                    }
                }
            }
        }
        mcp_file = mock_project_dir / ".mcp.json"
        mcp_file.write_text(json.dumps(mcp_config))

        scanner = Scanner(mock_project_dir)
        result = scanner.scan_all()

        assert len(result.mcp_servers) == 1
        server = result.mcp_servers[0]
        assert server.name == "http-server"
        assert server.transport_type == "sse"
        assert server.url == "http://localhost:3000/sse"

    def test_scan_skills_directory_format(self, mock_project_dir):
        """测试扫描目录格式的技能。"""
        # 创建技能目录
        skill_dir = mock_project_dir / ".claude" / "skills" / "test-skill"
        skill_dir.mkdir(parents=True)

        # 创建 SKILL.md
        skill_file = skill_dir / "SKILL.md"
        skill_file.write_text("""---
name: test-skill
description: A test skill
---

# Test Skill

This is a test skill.
""")

        scanner = Scanner(mock_project_dir)
        result = scanner.scan_all()

        assert len(result.skills) == 1
        skill = result.skills[0]
        assert skill.name == "test-skill"
        assert "test skill" in skill.description.lower()
        assert skill.scope == "project"

    def test_scan_skills_single_file(self, mock_project_dir):
        """测试扫描单文件格式的技能。"""
        # 创建单文件技能
        skill_file = mock_project_dir / ".claude" / "skills" / "my-skill.md"
        skill_file.parent.mkdir(parents=True, exist_ok=True)
        skill_file.write_text("""---
name: my-skill
description: My skill description
---

# My Skill
""")

        scanner = Scanner(mock_project_dir)
        result = scanner.scan_all()

        assert len(result.skills) == 1
        skill = result.skills[0]
        assert skill.name == "my-skill"

    def test_scan_commands(self, mock_project_dir):
        """测试扫描命令。"""
        # 创建命令文件
        cmd_file = mock_project_dir / ".claude" / "commands" / "test.md"
        cmd_file.parent.mkdir(parents=True, exist_ok=True)
        cmd_file.write_text("""This is a test command that does something useful.""")

        scanner = Scanner(mock_project_dir)
        result = scanner.scan_all()

        assert len(result.commands) == 1
        command = result.commands[0]
        assert command.name == "test"
        assert "test command" in command.description.lower()
        assert command.scope == "project"

    def test_scan_agents(self, mock_project_dir):
        """测试扫描代理。"""
        # 创建代理文件
        agent_file = mock_project_dir / ".claude" / "agents" / "test-agent.md"
        agent_file.parent.mkdir(parents=True, exist_ok=True)
        agent_file.write_text("""---
name: test-agent
description: A test agent
---

# Test Agent

This agent does testing.
""")

        scanner = Scanner(mock_project_dir)
        result = scanner.scan_all()

        assert len(result.agents) == 1
        agent = result.agents[0]
        assert agent.name == "test-agent"
        assert "test agent" in agent.description.lower()
        assert agent.scope == "project"

    def test_scan_invalid_json(self, mock_project_dir):
        """测试处理无效的 JSON 配置。"""
        # 创建无效的 .mcp.json
        mcp_file = mock_project_dir / ".mcp.json"
        mcp_file.write_text("{ invalid json }")

        scanner = Scanner(mock_project_dir)
        result = scanner.scan_all()

        # 应该返回空结果而不是抛出异常
        assert result is not None
        assert len(result.mcp_servers) == 0
