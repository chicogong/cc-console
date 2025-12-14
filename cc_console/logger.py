"""
日志系统模块

提供统一的日志记录功能，支持控制台和文件输出。
"""

import logging
import sys
from pathlib import Path
from typing import Optional

from .config import APP_NAME, CLAUDE_HOME


# =============================================================================
# 日志配置
# =============================================================================

# 日志文件路径
LOG_FILE = CLAUDE_HOME / "cc-console.log"

# 日志格式
LOG_FORMAT = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
LOG_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

# 默认日志级别
DEFAULT_LOG_LEVEL = logging.INFO


def setup_logger(
    name: str = APP_NAME,
    level: int = DEFAULT_LOG_LEVEL,
    log_file: Optional[Path] = None,
    console: bool = True
) -> logging.Logger:
    """
    设置并返回一个日志记录器。
    
    参数:
        name: 日志记录器名称
        level: 日志级别（DEBUG, INFO, WARNING, ERROR, CRITICAL）
        log_file: 日志文件路径，为 None 则不写入文件
        console: 是否输出到控制台
    
    返回:
        配置好的 Logger 实例
    """
    logger = logging.getLogger(name)
    
    # 避免重复添加处理器
    if logger.handlers:
        return logger
    
    logger.setLevel(level)
    
    # 创建格式化器
    formatter = logging.Formatter(LOG_FORMAT, LOG_DATE_FORMAT)
    
    # 控制台处理器
    if console:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(level)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
    
    # 文件处理器
    if log_file:
        try:
            # 确保日志目录存在
            log_file.parent.mkdir(parents=True, exist_ok=True)
            
            file_handler = logging.FileHandler(log_file, encoding="utf-8")
            file_handler.setLevel(level)
            file_handler.setFormatter(formatter)
            logger.addHandler(file_handler)
        except Exception as e:
            logger.warning(f"无法创建日志文件 {log_file}: {e}")
    
    return logger


def get_logger(name: str = APP_NAME) -> logging.Logger:
    """
    获取日志记录器。
    
    如果记录器尚未设置，会使用默认配置进行初始化。
    
    参数:
        name: 日志记录器名称
    
    返回:
        Logger 实例
    """
    logger = logging.getLogger(name)
    
    # 如果没有处理器，进行初始化
    if not logger.handlers:
        return setup_logger(name)
    
    return logger


# =============================================================================
# 预定义的子日志记录器
# =============================================================================

def get_scanner_logger() -> logging.Logger:
    """获取扫描器模块的日志记录器。"""
    return get_logger(f"{APP_NAME}.scanner")


def get_health_logger() -> logging.Logger:
    """获取健康检查模块的日志记录器。"""
    return get_logger(f"{APP_NAME}.health")


def get_watcher_logger() -> logging.Logger:
    """获取文件监控模块的日志记录器。"""
    return get_logger(f"{APP_NAME}.watcher")


def get_catalog_logger() -> logging.Logger:
    """获取目录模块的日志记录器。"""
    return get_logger(f"{APP_NAME}.catalog")


def get_executor_logger() -> logging.Logger:
    """获取命令执行器模块的日志记录器。"""
    return get_logger(f"{APP_NAME}.executor")


def get_ui_logger() -> logging.Logger:
    """获取 UI 模块的日志记录器。"""
    return get_logger(f"{APP_NAME}.ui")
