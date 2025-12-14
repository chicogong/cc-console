"""
测试健康检查模块
"""
import pytest
from cc_console.health import HealthChecker, HealthStatus
from cc_console.scanner import MCPServer


class TestHealthChecker:
    """测试 HealthChecker 类。"""

    @pytest.mark.asyncio
    async def test_check_stdio_command_exists(self):
        """测试检查 stdio 类型服务器（命令存在）。"""
        # 使用系统命令 echo（通常都存在）
        server = MCPServer(
            name="test-server",
            scope="project",
            transport_type="stdio",
            command="echo",
            args=["hello"],
            raw_config={}
        )

        checker = HealthChecker()
        result = await checker.check_server(server)

        assert result.server == server
        # echo 命令通常存在，应该是健康或警告状态
        assert result.status in [HealthStatus.HEALTHY, HealthStatus.WARNING]

    @pytest.mark.asyncio
    async def test_check_stdio_command_not_exists(self):
        """测试检查 stdio 类型服务器（命令不存在）。"""
        server = MCPServer(
            name="test-server",
            scope="project",
            transport_type="stdio",
            command="nonexistent_command_xyz_12345",
            args=[],
            raw_config={}
        )

        checker = HealthChecker()
        result = await checker.check_server(server)

        assert result.server == server
        assert result.status == HealthStatus.ERROR
        assert "未找到" in result.message or "not found" in result.message.lower()

    @pytest.mark.asyncio
    async def test_check_http_unreachable(self):
        """测试检查 HTTP 类型服务器（不可达）。"""
        server = MCPServer(
            name="http-server",
            scope="project",
            transport_type="sse",
            url="http://localhost:99999/sse",  # 不太可能使用的端口
            raw_config={}
        )

        checker = HealthChecker()
        result = await checker.check_server(server)

        assert result.server == server
        # 应该是错误或警告状态
        assert result.status in [HealthStatus.ERROR, HealthStatus.WARNING]

    @pytest.mark.asyncio
    async def test_check_all(self):
        """测试批量检查多个服务器。"""
        servers = [
            MCPServer(
                name="echo-server",
                scope="project",
                transport_type="stdio",
                command="echo",
                args=[],
                raw_config={}
            ),
            MCPServer(
                name="bad-server",
                scope="project",
                transport_type="stdio",
                command="nonexistent_xyz",
                args=[],
                raw_config={}
            )
        ]

        checker = HealthChecker()
        results = await checker.check_all(servers)

        assert len(results) == 2
        # 第一个应该健康或警告
        assert results[0].status in [HealthStatus.HEALTHY, HealthStatus.WARNING]
        # 第二个应该是错误
        assert results[1].status == HealthStatus.ERROR

    @pytest.mark.asyncio
    async def test_check_runtime_command(self):
        """测试检查运行时命令（node, python 等）。"""
        # 使用 python（通常在测试环境中存在）
        server = MCPServer(
            name="python-server",
            scope="project",
            transport_type="stdio",
            command="python",
            args=["--version"],
            raw_config={}
        )

        checker = HealthChecker()
        result = await checker.check_server(server)

        # python 在测试环境中应该存在
        assert result.status in [HealthStatus.HEALTHY, HealthStatus.WARNING]

    def test_health_result_is_healthy(self):
        """测试健康结果判断。"""
        server = MCPServer(
            name="test",
            scope="project",
            transport_type="stdio",
            command="echo",
            args=[],
            raw_config={}
        )

        checker = HealthChecker()

        # 测试健康状态
        from cc_console.health import HealthResult
        result = HealthResult(
            server=server,
            status=HealthStatus.HEALTHY,
            message="OK"
        )
        assert result.is_healthy()

        # 测试错误状态
        result = HealthResult(
            server=server,
            status=HealthStatus.ERROR,
            message="Error"
        )
        assert not result.is_healthy()

    def test_status_icon_mapping(self):
        """测试状态图标映射。"""
        from cc_console.health import STATUS_ICONS

        assert STATUS_ICONS[HealthStatus.HEALTHY] == "check_circle"
        assert STATUS_ICONS[HealthStatus.WARNING] == "warning"
        assert STATUS_ICONS[HealthStatus.ERROR] == "error"

    def test_status_color_mapping(self):
        """测试状态颜色映射。"""
        from cc_console.health import STATUS_COLORS

        assert STATUS_COLORS[HealthStatus.HEALTHY] == "green"
        assert STATUS_COLORS[HealthStatus.WARNING] == "orange"
        assert STATUS_COLORS[HealthStatus.ERROR] == "red"
