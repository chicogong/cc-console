"""
cc-console: Claude Code 扩展管理控制台

一个运行在本地的 Web 管理界面，用于管理 Claude Code 的各类扩展：
- MCP 服务器
- 技能 (Skills)
- 斜杠命令 (Commands)
- 代理 (Agents)

功能特点：
- 查看所有已安装的扩展
- 检查 MCP 服务器健康状态
- 浏览和安装热门 MCP 服务器
- 实时监控配置文件变化

使用方法：
    python -m cc_console.app

或者：
    cc-console
"""

__version__ = "0.2.0"
__author__ = "cc-console"

from .config import APP_NAME, APP_VERSION
from .scanner import Scanner, ScanResult, MCPServer, Skill, Command, Agent
from .health import HealthChecker, HealthResult, HealthStatus
from .catalog import CatalogManager, CatalogItem, Catalog
from .watcher import ConfigWatcher
from .executor import CommandExecutor, MCPCommandGenerator

__all__ = [
    # 版本信息
    "__version__",
    "APP_NAME",
    "APP_VERSION",
    
    # 扫描器
    "Scanner",
    "ScanResult",
    "MCPServer",
    "Skill",
    "Command",
    "Agent",
    
    # 健康检查
    "HealthChecker",
    "HealthResult",
    "HealthStatus",
    
    # 目录
    "CatalogManager",
    "CatalogItem",
    "Catalog",
    
    # 监控
    "ConfigWatcher",
    
    # 执行器
    "CommandExecutor",
    "MCPCommandGenerator",
]
