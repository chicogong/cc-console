"""
健康检查模块

检查 MCP 服务器的健康状态：
- stdio 类型：检查命令是否存在且可执行
- sse 类型：检查 URL 是否可达
"""

import asyncio
import os
import shutil
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

import httpx

from .config import HEALTH_CHECK_TIMEOUT, RUNTIME_COMMANDS
from .logger import get_health_logger
from .scanner import MCPServer

# 获取日志记录器
logger = get_health_logger()


# =============================================================================
# 数据模型
# =============================================================================

class HealthStatus(Enum):
    """
    健康状态枚举。
    
    - HEALTHY: 服务正常
    - UNHEALTHY: 服务异常
    - UNKNOWN: 无法确定状态
    """
    HEALTHY = "healthy"
    UNHEALTHY = "unhealthy"
    UNKNOWN = "unknown"


@dataclass
class HealthResult:
    """
    健康检查结果。
    
    属性:
        server: 被检查的 MCP 服务器
        status: 健康状态
        message: 状态描述信息
        details: 详细诊断信息
        suggestions: 修复建议列表
    """
    server: MCPServer
    status: HealthStatus
    message: str
    details: Optional[str] = None
    suggestions: list[str] = field(default_factory=list)
    
    def is_healthy(self) -> bool:
        """是否健康。"""
        return self.status == HealthStatus.HEALTHY
    
    def get_status_icon(self) -> str:
        """获取状态图标（用于 UI 显示）。"""
        if self.status == HealthStatus.HEALTHY:
            return "check_circle"
        elif self.status == HealthStatus.UNHEALTHY:
            return "error"
        return "help"
    
    def get_status_color(self) -> str:
        """获取状态颜色（用于 UI 显示）。"""
        if self.status == HealthStatus.HEALTHY:
            return "green"
        elif self.status == HealthStatus.UNHEALTHY:
            return "red"
        return "gray"


# =============================================================================
# 健康检查器
# =============================================================================

class HealthChecker:
    """
    MCP 服务器健康检查器。
    
    支持两种类型的检查：
    1. stdio：检查命令是否存在且可执行
    2. sse：检查 HTTP(S) URL 是否可达
    
    使用示例:
        checker = HealthChecker()
        results = await checker.check_all(servers)
        for result in results:
            print(f"{result.server.name}: {result.status.value}")
    """
    
    def __init__(self, timeout: float = HEALTH_CHECK_TIMEOUT):
        """
        初始化健康检查器。
        
        参数:
            timeout: HTTP 请求超时时间（秒）
        """
        self.timeout = timeout
        logger.debug(f"初始化健康检查器，超时时间: {timeout}秒")
    
    async def check_all(self, servers: list[MCPServer]) -> list[HealthResult]:
        """
        检查所有 MCP 服务器的健康状态。
        
        并发执行所有检查以提高效率。
        
        参数:
            servers: MCP 服务器列表
        
        返回:
            健康检查结果列表
        """
        if not servers:
            logger.debug("没有服务器需要检查")
            return []
        
        logger.info(f"开始检查 {len(servers)} 个 MCP 服务器...")
        
        tasks = [self.check_server(server) for server in servers]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 处理可能的异常
        final_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                logger.error(f"检查服务器时发生异常: {result}")
                final_results.append(HealthResult(
                    server=servers[i],
                    status=HealthStatus.UNKNOWN,
                    message=f"检查失败: {str(result)}"
                ))
            else:
                final_results.append(result)
        
        # 统计结果
        healthy = sum(1 for r in final_results if r.is_healthy())
        logger.info(f"健康检查完成: {healthy}/{len(final_results)} 个服务器正常")
        
        return final_results
    
    async def check_server(self, server: MCPServer) -> HealthResult:
        """
        检查单个 MCP 服务器的健康状态。
        
        参数:
            server: MCP 服务器配置
        
        返回:
            健康检查结果
        """
        logger.debug(f"检查服务器: {server.name} ({server.transport})")
        
        if server.transport == "stdio":
            return await self._check_stdio(server)
        elif server.transport == "sse":
            return await self._check_http(server)
        else:
            return HealthResult(
                server=server,
                status=HealthStatus.UNKNOWN,
                message=f"未知的传输类型: {server.transport}",
                suggestions=["检查配置文件中的 transport 字段"]
            )
    
    async def _check_stdio(self, server: MCPServer) -> HealthResult:
        """
        检查 stdio 类型的 MCP 服务器。
        
        检查内容：
        1. 命令是否指定
        2. 命令是否存在于 PATH 中
        3. 命令是否可执行
        """
        if not server.command:
            return HealthResult(
                server=server,
                status=HealthStatus.UNHEALTHY,
                message="未指定启动命令",
                suggestions=["在配置中添加 command 字段"]
            )
        
        command = server.command
        
        # 检查是否是运行时命令（node, python 等）
        if command in RUNTIME_COMMANDS:
            which_result = shutil.which(command)
            if which_result:
                return HealthResult(
                    server=server,
                    status=HealthStatus.HEALTHY,
                    message=f"命令 '{command}' 可用",
                    details=f"完整路径: {which_result}\n完整命令: {server.get_full_command()}"
                )
            else:
                return HealthResult(
                    server=server,
                    status=HealthStatus.UNHEALTHY,
                    message=f"命令 '{command}' 未找到",
                    suggestions=[
                        f"确保 {command} 已安装",
                        f"将 {command} 添加到 PATH 环境变量",
                        "检查拼写是否正确"
                    ]
                )
        
        # 检查是否是绝对路径
        if command.startswith("/"):
            if os.path.isfile(command):
                if os.access(command, os.X_OK):
                    return HealthResult(
                        server=server,
                        status=HealthStatus.HEALTHY,
                        message=f"可执行文件存在",
                        details=f"路径: {command}"
                    )
                else:
                    return HealthResult(
                        server=server,
                        status=HealthStatus.UNHEALTHY,
                        message=f"文件存在但不可执行",
                        details=f"路径: {command}",
                        suggestions=[
                            f"运行: chmod +x {command}",
                            "检查文件权限"
                        ]
                    )
            else:
                return HealthResult(
                    server=server,
                    status=HealthStatus.UNHEALTHY,
                    message=f"可执行文件不存在",
                    details=f"路径: {command}",
                    suggestions=[
                        "检查路径是否正确",
                        "确保文件已安装"
                    ]
                )
        
        # 尝试在 PATH 中查找
        which_result = shutil.which(command)
        if which_result:
            return HealthResult(
                server=server,
                status=HealthStatus.HEALTHY,
                message=f"命令 '{command}' 在 PATH 中找到",
                details=f"完整路径: {which_result}"
            )
        
        return HealthResult(
            server=server,
            status=HealthStatus.UNHEALTHY,
            message=f"命令 '{command}' 未找到",
            suggestions=[
                "检查命令拼写",
                "确保命令已安装",
                "将命令所在目录添加到 PATH"
            ]
        )
    
    async def _check_http(self, server: MCPServer) -> HealthResult:
        """
        检查 sse/http 类型的 MCP 服务器。
        
        发送 HEAD 请求检查 URL 是否可达。
        """
        if not server.url:
            return HealthResult(
                server=server,
                status=HealthStatus.UNHEALTHY,
                message="未指定服务器 URL",
                suggestions=["在配置中添加 url 字段"]
            )
        
        url = server.url
        
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.head(url, follow_redirects=True)
                
                if response.status_code < 400:
                    return HealthResult(
                        server=server,
                        status=HealthStatus.HEALTHY,
                        message=f"服务可达 (HTTP {response.status_code})",
                        details=f"URL: {url}"
                    )
                else:
                    return HealthResult(
                        server=server,
                        status=HealthStatus.UNHEALTHY,
                        message=f"服务返回错误 (HTTP {response.status_code})",
                        details=f"URL: {url}",
                        suggestions=[
                            "检查服务是否正在运行",
                            "检查 URL 是否正确",
                            "检查网络连接"
                        ]
                    )
                    
        except httpx.TimeoutException:
            return HealthResult(
                server=server,
                status=HealthStatus.UNHEALTHY,
                message=f"连接超时 ({self.timeout}秒)",
                details=f"URL: {url}",
                suggestions=[
                    "检查服务是否正在运行",
                    "检查网络连接",
                    "增加超时时间"
                ]
            )
        except httpx.ConnectError as e:
            return HealthResult(
                server=server,
                status=HealthStatus.UNHEALTHY,
                message="无法连接到服务",
                details=f"URL: {url}\n错误: {str(e)}",
                suggestions=[
                    "检查服务是否正在运行",
                    "检查 URL 和端口是否正确",
                    "检查防火墙设置"
                ]
            )
        except Exception as e:
            logger.error(f"检查 HTTP 服务时发生错误: {e}")
            return HealthResult(
                server=server,
                status=HealthStatus.UNHEALTHY,
                message=f"检查失败: {str(e)}",
                details=f"URL: {url}"
            )


# =============================================================================
# 便捷函数
# =============================================================================

def get_health_checker(timeout: float = HEALTH_CHECK_TIMEOUT) -> HealthChecker:
    """
    获取健康检查器实例。
    
    参数:
        timeout: HTTP 请求超时时间
    
    返回:
        HealthChecker 实例
    """
    return HealthChecker(timeout)
