"""
配置常量模块

定义 cc-console 的所有配置常量，避免硬编码。
"""

from pathlib import Path


# =============================================================================
# 应用配置
# =============================================================================

# 应用名称
APP_NAME = "cc-console"

# 应用版本
APP_VERSION = "0.2.0"

# 服务器配置
SERVER_HOST = "127.0.0.1"  # 只绑定本地，安全考虑
SERVER_PORT = 8080

# =============================================================================
# 路径配置
# =============================================================================

# 用户主目录
HOME_DIR = Path.home()

# Claude 配置目录
CLAUDE_HOME = HOME_DIR / ".claude"

# Claude 主配置文件
CLAUDE_JSON = HOME_DIR / ".claude.json"

# Claude 子目录
CLAUDE_SKILLS_DIR = CLAUDE_HOME / "skills"
CLAUDE_COMMANDS_DIR = CLAUDE_HOME / "commands"
CLAUDE_AGENTS_DIR = CLAUDE_HOME / "agents"

# 项目级配置文件名
PROJECT_MCP_FILE = ".mcp.json"
PROJECT_CLAUDE_DIR = ".claude"

# =============================================================================
# 健康检查配置
# =============================================================================

# HTTP 请求超时时间（秒）
HEALTH_CHECK_TIMEOUT = 5.0

# 常见的运行时命令（用于检查是否存在）
RUNTIME_COMMANDS = ["node", "npx", "python", "python3", "uvx", "uv", "deno", "bun"]

# =============================================================================
# UI 配置
# =============================================================================

# 每页显示的项目数
ITEMS_PER_PAGE = 24

# 卡片宽度（Tailwind CSS 类）
CARD_WIDTH = "w-80"
CARD_WIDTH_WIDE = "w-96"

# 颜色主题
COLORS = {
    "primary": "#58a6ff",      # 蓝色 - 主要
    "success": "#3fb950",      # 绿色 - 成功
    "warning": "#d29922",      # 橙色 - 警告
    "error": "#f85149",        # 红色 - 错误
    "purple": "#a371f7",       # 紫色 - 技能
    "gray": "#8b949e",         # 灰色 - 次要
}

# 作用域颜色映射
SCOPE_COLORS = {
    "user": "blue",
    "project": "green",
}

# 传输类型颜色映射
TRANSPORT_COLORS = {
    "stdio": "purple",
    "sse": "orange",
}

# =============================================================================
# Catalog 配置
# =============================================================================

# 默认显示的标签
DEFAULT_CATALOG_TAGS = ["all", "official", "database", "web", "community"]

# 搜索最大结果数
MAX_SEARCH_RESULTS = 50

# =============================================================================
# 文件监控配置
# =============================================================================

# 监控的文件扩展名
WATCH_EXTENSIONS = [".json", ".md"]

# 监控的子目录
WATCH_SUBDIRS = ["skills", "commands", "agents"]
