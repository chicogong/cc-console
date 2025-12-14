"""
命令执行器模块

执行 MCP 相关的命令操作：
- 安装 MCP 服务器
- 删除 MCP 服务器
- 执行 Claude CLI 命令
"""

import asyncio
import shlex
import shutil
import subprocess
from dataclasses import dataclass
from enum import Enum
from typing import Optional

from .logger import get_executor_logger

# 获取日志记录器
logger = get_executor_logger()


# =============================================================================
# 数据模型
# =============================================================================

class ExecutionStatus(Enum):
    """
    执行状态枚举。
    """
    SUCCESS = "success"
    FAILED = "failed"
    TIMEOUT = "timeout"
    CANCELLED = "cancelled"


@dataclass
class ExecutionResult:
    """
    命令执行结果。
    
    属性:
        status: 执行状态
        command: 执行的命令
        stdout: 标准输出
        stderr: 标准错误输出
        return_code: 返回码
        message: 结果描述
    """
    status: ExecutionStatus
    command: str
    stdout: str = ""
    stderr: str = ""
    return_code: int = -1
    message: str = ""
    
    def is_success(self) -> bool:
        """是否成功。"""
        return self.status == ExecutionStatus.SUCCESS
    
    def get_output(self) -> str:
        """获取完整输出。"""
        output = []
        if self.stdout:
            output.append(self.stdout)
        if self.stderr:
            output.append(f"错误: {self.stderr}")
        return "\n".join(output)


# =============================================================================
# 命令执行器
# =============================================================================

class CommandExecutor:
    """
    命令执行器。
    
    用于执行系统命令，特别是 Claude CLI 相关命令。
    
    使用示例:
        executor = CommandExecutor()
        result = await executor.run("claude mcp add filesystem -- npx ...")
    """
    
    def __init__(self, timeout: float = 60.0):
        """
        初始化命令执行器。
        
        参数:
            timeout: 命令执行超时时间（秒）
        """
        self.timeout = timeout
        logger.debug(f"初始化命令执行器，超时时间: {timeout}秒")
    
    async def run(self, command: str) -> ExecutionResult:
        """
        异步执行命令。

        参数:
            command: 要执行的命令

        返回:
            ExecutionResult 执行结果
        """
        logger.info(f"执行命令: {command}")

        try:
            # 使用 shlex.split 安全地分割命令
            cmd_list = shlex.split(command)

            # 执行命令（不使用 shell=True，避免注入风险）
            process = await asyncio.create_subprocess_exec(
                *cmd_list,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            stdout, stderr = await asyncio.wait_for(
                process.communicate(),
                timeout=self.timeout
            )

            stdout_str = stdout.decode('utf-8', errors='replace').strip()
            stderr_str = stderr.decode('utf-8', errors='replace').strip()
            return_code = process.returncode or 0

            if return_code == 0:
                logger.info(f"命令执行成功: {command}")
                return ExecutionResult(
                    status=ExecutionStatus.SUCCESS,
                    command=command,
                    stdout=stdout_str,
                    stderr=stderr_str,
                    return_code=return_code,
                    message="命令执行成功"
                )
            else:
                logger.warning(f"命令执行失败 (返回码 {return_code}): {command}")
                return ExecutionResult(
                    status=ExecutionStatus.FAILED,
                    command=command,
                    stdout=stdout_str,
                    stderr=stderr_str,
                    return_code=return_code,
                    message=f"命令执行失败，返回码: {return_code}"
                )

        except asyncio.TimeoutError:
            logger.error(f"命令执行超时: {command}")
            return ExecutionResult(
                status=ExecutionStatus.TIMEOUT,
                command=command,
                message=f"命令执行超时（{self.timeout}秒）"
            )
        except Exception as e:
            logger.error(f"命令执行异常: {e}")
            return ExecutionResult(
                status=ExecutionStatus.FAILED,
                command=command,
                message=f"执行异常: {str(e)}"
            )
    
    def run_sync(self, command: str) -> ExecutionResult:
        """
        同步执行命令。

        参数:
            command: 要执行的命令

        返回:
            ExecutionResult 执行结果
        """
        logger.info(f"同步执行命令: {command}")

        try:
            # 使用 shlex.split 安全地分割命令
            cmd_list = shlex.split(command)

            # 执行命令（不使用 shell=True，避免注入风险）
            result = subprocess.run(
                cmd_list,
                capture_output=True,
                timeout=self.timeout,
                text=True
            )

            if result.returncode == 0:
                return ExecutionResult(
                    status=ExecutionStatus.SUCCESS,
                    command=command,
                    stdout=result.stdout.strip(),
                    stderr=result.stderr.strip(),
                    return_code=result.returncode,
                    message="命令执行成功"
                )
            else:
                return ExecutionResult(
                    status=ExecutionStatus.FAILED,
                    command=command,
                    stdout=result.stdout.strip(),
                    stderr=result.stderr.strip(),
                    return_code=result.returncode,
                    message=f"命令执行失败，返回码: {result.returncode}"
                )

        except subprocess.TimeoutExpired:
            return ExecutionResult(
                status=ExecutionStatus.TIMEOUT,
                command=command,
                message=f"命令执行超时（{self.timeout}秒）"
            )
        except Exception as e:
            return ExecutionResult(
                status=ExecutionStatus.FAILED,
                command=command,
                message=f"执行异常: {str(e)}"
            )


# =============================================================================
# MCP 命令生成器
# =============================================================================

class MCPCommandGenerator:
    """
    MCP 命令生成器。
    
    生成 Claude CLI 格式的 MCP 管理命令。
    """
    
    @staticmethod
    def add_server(name: str, command: str, args: list[str] = None) -> str:
        """
        生成添加 MCP 服务器的命令。
        
        参数:
            name: 服务器名称
            command: 启动命令
            args: 命令参数
        
        返回:
            完整的 claude mcp add 命令
        """
        cmd_parts = ["claude", "mcp", "add", name, "--"]
        cmd_parts.append(command)
        if args:
            cmd_parts.extend(args)
        return " ".join(cmd_parts)
    
    @staticmethod
    def remove_server(name: str) -> str:
        """
        生成删除 MCP 服务器的命令。
        
        参数:
            name: 服务器名称
        
        返回:
            完整的 claude mcp remove 命令
        """
        return f"claude mcp remove {name}"
    
    @staticmethod
    def reset_project_choices() -> str:
        """
        生成重置项目选择的命令。
        
        返回:
            claude mcp reset-project-choices 命令
        """
        return "claude mcp reset-project-choices"
    
    @staticmethod
    def list_servers() -> str:
        """
        生成列出 MCP 服务器的命令。
        
        返回:
            claude mcp list 命令
        """
        return "claude mcp list"


# =============================================================================
# CLI 检查函数
# =============================================================================

def is_claude_cli_available() -> bool:
    """
    检查 claude CLI 是否可用。

    返回:
        True 如果 claude CLI 可用，否则 False
    """
    result = shutil.which("claude")
    available = result is not None
    if available:
        logger.debug(f"claude CLI 已安装: {result}")
    else:
        logger.warning("claude CLI 未安装")
    return available


# =============================================================================
# 便捷函数
# =============================================================================

def get_executor(timeout: float = 60.0) -> CommandExecutor:
    """
    获取命令执行器实例。
    
    参数:
        timeout: 超时时间
    
    返回:
        CommandExecutor 实例
    """
    return CommandExecutor(timeout)


def get_mcp_commands() -> MCPCommandGenerator:
    """
    获取 MCP 命令生成器实例。
    
    返回:
        MCPCommandGenerator 实例
    """
    return MCPCommandGenerator()
