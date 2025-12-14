"""
文件监控模块

监控 Claude Code 配置文件的变化：
- ~/.claude.json
- ~/.claude/skills、commands、agents
- .mcp.json
- .claude/skills、commands、agents

当配置文件变化时触发回调，实现自动刷新。
"""

from pathlib import Path
from typing import Callable, Optional

from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler, FileSystemEvent

from .config import (
    CLAUDE_HOME,
    CLAUDE_JSON,
    PROJECT_MCP_FILE,
    PROJECT_CLAUDE_DIR,
    WATCH_EXTENSIONS,
    WATCH_SUBDIRS,
)
from .logger import get_watcher_logger

# 获取日志记录器
logger = get_watcher_logger()


# =============================================================================
# 事件处理器
# =============================================================================

class ClaudeConfigHandler(FileSystemEventHandler):
    """
    Claude 配置文件变化处理器。
    
    继承 watchdog 的 FileSystemEventHandler，
    过滤并处理相关的文件变化事件。
    """
    
    def __init__(self, callback: Callable[[str, str], None]):
        """
        初始化处理器。
        
        参数:
            callback: 变化回调函数，接收 (事件类型, 文件路径)
        """
        super().__init__()
        self.callback = callback
    
    def on_any_event(self, event: FileSystemEvent):
        """
        处理任意文件系统事件。
        
        参数:
            event: 文件系统事件对象
        """
        # 忽略目录事件
        if event.is_directory:
            return
        
        path = event.src_path
        
        # 检查是否是相关文件
        if self._is_relevant_path(path):
            logger.debug(f"检测到文件变化: {event.event_type} - {path}")
            self.callback(event.event_type, path)
    
    def _is_relevant_path(self, path: str) -> bool:
        """
        检查路径是否是需要监控的文件。
        
        参数:
            path: 文件路径
        
        返回:
            是否需要处理此文件的变化
        """
        # 检查文件扩展名
        path_obj = Path(path)
        if path_obj.suffix not in WATCH_EXTENSIONS:
            return False
        
        # 检查特定文件
        file_name = path_obj.name
        
        # ~/.claude.json
        if file_name == ".claude.json":
            return True
        
        # .mcp.json
        if file_name == PROJECT_MCP_FILE.lstrip("."):
            return True
        
        # .claude 目录下的子目录
        path_str = str(path)
        for subdir in WATCH_SUBDIRS:
            if f"/{subdir}/" in path_str or f"\\{subdir}\\" in path_str:
                return True
            if path_str.endswith(f"/{subdir}") or path_str.endswith(f"\\{subdir}"):
                return True
        
        return False


# =============================================================================
# 配置监控器
# =============================================================================

class ConfigWatcher:
    """
    Claude Code 配置文件监控器。
    
    监控用户级和项目级的配置文件变化，
    当检测到变化时调用回调函数。
    
    使用示例:
        def on_change(event_type, path):
            print(f"文件变化: {event_type} - {path}")
        
        watcher = ConfigWatcher(Path.cwd(), on_change)
        watcher.start()
        
        # ... 应用运行 ...
        
        watcher.stop()
    """
    
    def __init__(
        self,
        project_root: Optional[Path] = None,
        on_change: Optional[Callable[[str, str], None]] = None
    ):
        """
        初始化监控器。
        
        参数:
            project_root: 项目根目录，默认为当前工作目录
            on_change: 变化回调函数
        """
        self.home = Path.home()
        self.claude_home = CLAUDE_HOME
        self.project_root = project_root or Path.cwd()
        self.project_claude = self.project_root / PROJECT_CLAUDE_DIR
        
        self._on_change = on_change or (lambda t, p: None)
        self._observer: Optional[Observer] = None
        self._handlers: list[ClaudeConfigHandler] = []
        
        logger.debug(f"初始化配置监控器，项目目录: {self.project_root}")
    
    def start(self):
        """
        启动文件监控。

        开始监控配置文件的变化。
        """
        if self._observer is not None:
            logger.warning("监控器已在运行")
            return

        self._observer = Observer()
        handler = ClaudeConfigHandler(self._on_change)
        self._handlers.append(handler)

        # 要监控的路径（路径, 是否递归）
        watch_paths = []

        # 用户主目录 - 只监控顶层，用于捕获 ~/.claude.json 变化
        if self.home.exists():
            watch_paths.append((self.home, False))

        # Claude 配置目录 - 递归监控 ~/.claude/skills、commands、agents
        if self.claude_home.exists():
            watch_paths.append((self.claude_home, True))

        # 项目根目录 - 只监控顶层，用于捕获 .mcp.json 变化
        if self.project_root.exists():
            watch_paths.append((self.project_root, False))

        # 项目 .claude 目录 - 递归监控 .claude/skills、commands、agents
        if self.project_claude.exists():
            watch_paths.append((self.project_claude, True))

        # 添加监控
        success_count = 0
        for path, recursive in watch_paths:
            try:
                self._observer.schedule(handler, str(path), recursive=recursive)
                logger.debug(f"添加监控路径: {path} (递归={recursive})")
                success_count += 1
            except Exception as e:
                logger.warning(f"无法监控路径 {path}: {e}")

        self._observer.start()
        logger.info(f"文件监控已启动，成功监控 {success_count}/{len(watch_paths)} 个路径")
    
    def stop(self):
        """
        停止文件监控。
        """
        if self._observer is not None:
            self._observer.stop()
            self._observer.join(timeout=5)
            self._observer = None
            self._handlers.clear()
            logger.info("文件监控已停止")
    
    def is_running(self) -> bool:
        """
        检查监控器是否在运行。
        
        返回:
            是否正在运行
        """
        return self._observer is not None and self._observer.is_alive()
    
    def __enter__(self):
        """上下文管理器入口。"""
        self.start()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器出口。"""
        self.stop()
        return False


# =============================================================================
# 便捷函数
# =============================================================================

def get_watcher(
    project_root: Optional[Path] = None,
    on_change: Optional[Callable[[str, str], None]] = None
) -> ConfigWatcher:
    """
    获取配置监控器实例。
    
    参数:
        project_root: 项目根目录
        on_change: 变化回调函数
    
    返回:
        ConfigWatcher 实例
    """
    return ConfigWatcher(project_root, on_change)
