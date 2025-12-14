"""
测试命令执行器模块
"""
import pytest
from cc_console.executor import (
    CommandExecutor,
    MCPCommandGenerator,
    is_claude_cli_available,
    ExecutionStatus
)


class TestCommandExecutor:
    """测试 CommandExecutor 类。"""

    @pytest.mark.asyncio
    async def test_run_success(self):
        """测试成功执行命令。"""
        executor = CommandExecutor(timeout=10.0)
        result = await executor.run("echo hello")

        assert result.is_success()
        assert result.status == ExecutionStatus.SUCCESS
        assert "hello" in result.stdout
        assert result.return_code == 0

    @pytest.mark.asyncio
    async def test_run_failure(self):
        """测试命令执行失败。"""
        executor = CommandExecutor(timeout=10.0)
        # 执行一个不存在的命令
        result = await executor.run("nonexistent_command_12345")

        assert not result.is_success()
        assert result.status == ExecutionStatus.FAILED

    @pytest.mark.asyncio
    async def test_run_timeout(self):
        """测试命令执行超时。"""
        executor = CommandExecutor(timeout=0.5)
        # 执行一个需要较长时间的命令
        result = await executor.run("sleep 5")

        assert result.status == ExecutionStatus.TIMEOUT
        assert "超时" in result.message

    def test_run_sync_success(self):
        """测试同步执行成功。"""
        executor = CommandExecutor(timeout=10.0)
        result = executor.run_sync("echo world")

        assert result.is_success()
        assert "world" in result.stdout

    def test_run_sync_failure(self):
        """测试同步执行失败。"""
        executor = CommandExecutor(timeout=10.0)
        result = executor.run_sync("nonexistent_command_12345")

        assert not result.is_success()


class TestMCPCommandGenerator:
    """测试 MCP 命令生成器。"""

    def test_add_server_basic(self):
        """测试生成基本的添加服务器命令。"""
        cmd = MCPCommandGenerator.add_server("test", "npx")
        assert cmd == "claude mcp add test -- npx"

    def test_add_server_with_args(self):
        """测试生成带参数的添加服务器命令。"""
        cmd = MCPCommandGenerator.add_server(
            "filesystem",
            "npx",
            ["-y", "@modelcontextprotocol/server-filesystem"]
        )
        assert "claude mcp add filesystem -- npx -y @modelcontextprotocol/server-filesystem" == cmd

    def test_remove_server(self):
        """测试生成删除服务器命令。"""
        cmd = MCPCommandGenerator.remove_server("test")
        assert cmd == "claude mcp remove test"

    def test_list_servers(self):
        """测试生成列出服务器命令。"""
        cmd = MCPCommandGenerator.list_servers()
        assert cmd == "claude mcp list"

    def test_reset_project_choices(self):
        """测试生成重置项目选择命令。"""
        cmd = MCPCommandGenerator.reset_project_choices()
        assert cmd == "claude mcp reset-project-choices"


class TestCLICheck:
    """测试 CLI 可用性检查。"""

    def test_is_claude_cli_available(self):
        """测试 claude CLI 可用性检查（结果取决于环境）。"""
        # 这个测试不会失败，只是检查函数能正常运行
        result = is_claude_cli_available()
        assert isinstance(result, bool)
