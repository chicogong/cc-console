"""
cc-console: Claude Code 扩展管理控制台

一个运行在本地的 Web 管理界面，用于：
- 查看已安装的 MCP 服务器、技能、命令、代理
- 检查 MCP 服务器健康状态
- 浏览和安装热门 MCP 服务器
"""

from pathlib import Path
from typing import Optional

from nicegui import ui, app

from .config import (
    APP_NAME,
    APP_VERSION,
    SERVER_HOST,
    SERVER_PORT,
    ITEMS_PER_PAGE,
)
from .logger import setup_logger, get_logger
from .scanner import Scanner, ScanResult
from .health import HealthChecker, HealthResult, HealthStatus
from .catalog import CatalogManager
from .watcher import ConfigWatcher
from .executor import CommandExecutor, MCPCommandGenerator, is_claude_cli_available
from .ui.components import (
    create_header,
    create_stat_card,
    create_section_header,
    create_empty_state,
    create_mcp_card,
    create_skill_card,
    create_command_card,
    create_agent_card,
    create_catalog_card,
)
from .ui.modals import (
    show_mcp_detail,
    show_skill_detail,
    show_command_detail,
    show_agent_detail,
    show_confirm,
    show_install_dialog,
)

# 初始化日志
logger = setup_logger()


# =============================================================================
# 应用状态管理
# =============================================================================

class AppState:
    """
    应用状态管理类。

    管理全局状态，避免使用全局变量。
    """

    def __init__(self, project_root: Path):
        """初始化应用状态。"""
        self.project_root = project_root

        # 初始化各模块
        self.scanner = Scanner(project_root)
        self.health_checker = HealthChecker()
        self.catalog_manager = CatalogManager()
        self.executor = CommandExecutor()
        self.watcher: Optional[ConfigWatcher] = None

        # 缓存的扫描结果
        self.scan_result: Optional[ScanResult] = None
        self.health_results: dict[str, HealthResult] = {}

        # 文件变化标志（用于自动刷新）
        self.needs_refresh = False

        logger.info(f"应用状态初始化完成，项目目录: {project_root}")
    
    async def refresh(self):
        """刷新扫描结果和健康状态。"""
        logger.info("刷新扫描结果...")

        # 扫描配置
        self.scan_result = self.scanner.scan_all()

        # 健康检查
        if self.scan_result:
            results = await self.health_checker.check_all(self.scan_result.mcp_servers)
            self.health_results = {r.server.name: r for r in results}

        # 重置刷新标志
        self.needs_refresh = False

        logger.info("刷新完成")
    
    def get_health(self, server_name: str) -> Optional[HealthResult]:
        """获取服务器的健康状态。"""
        return self.health_results.get(server_name)
    
    def start_watcher(self):
        """启动文件监控。"""
        def handle_change(event_type: str, path: str):
            logger.info(f"检测到文件变更: {event_type} - {path}")
            # 设置刷新标志
            self.needs_refresh = True

        self.watcher = ConfigWatcher(self.project_root, handle_change)
        self.watcher.start()
        logger.info("文件监控已启动")
    
    def stop_watcher(self):
        """停止文件监控。"""
        if self.watcher:
            self.watcher.stop()
            logger.info("文件监控已停止")


# 全局应用状态（在 main 中初始化）
state: Optional[AppState] = None


# =============================================================================
# 主题管理
# =============================================================================

def get_theme() -> str:
    """获取当前主题。"""
    return app.storage.general.get("theme", "light")


def set_theme(theme: str):
    """设置主题。"""
    app.storage.general["theme"] = theme


def apply_theme():
    """应用当前主题。"""
    theme = get_theme()
    if theme == "dark":
        ui.dark_mode().enable()
    else:
        ui.dark_mode().disable()


def toggle_theme():
    """切换主题。"""
    current = get_theme()
    new_theme = "light" if current == "dark" else "dark"
    set_theme(new_theme)
    ui.navigate.reload()


# =============================================================================
# 页面：首页（Inventory）
# =============================================================================

@ui.page("/")
async def page_inventory():
    """
    首页：显示所有已安装的扩展。

    包括：MCP 服务器、技能、命令、代理
    """
    global state

    # 应用主题
    apply_theme()

    # 刷新数据
    if state:
        await state.refresh()

    # 自动刷新检查器（每2秒检查一次）
    async def check_auto_refresh():
        if state and state.needs_refresh:
            logger.info("检测到配置变化，自动刷新...")
            ui.notify("检测到配置变化，正在刷新...", type="info")
            await state.refresh()
            ui.navigate.reload()

    ui.timer(2.0, check_auto_refresh)

    # 创建头部导航
    create_header(active="首页", on_theme_toggle=toggle_theme)
    
    with ui.column().classes("w-full max-w-7xl mx-auto p-6 gap-6"):
        # =====================================================================
        # 统计卡片
        # =====================================================================
        with ui.row().classes("gap-4 w-full flex-wrap"):
            mcp_count = len(state.scan_result.mcp_servers) if state and state.scan_result else 0
            skill_count = len(state.scan_result.skills) if state and state.scan_result else 0
            cmd_count = len(state.scan_result.commands) if state and state.scan_result else 0
            agent_count = len(state.scan_result.agents) if state and state.scan_result else 0
            
            create_stat_card("MCP 服务器", mcp_count, "dns", "primary")
            create_stat_card("技能", skill_count, "psychology", "purple")
            create_stat_card("命令", cmd_count, "terminal", "green")
            create_stat_card("代理", agent_count, "smart_toy", "orange")
        
        # =====================================================================
        # 操作按钮
        # =====================================================================
        with ui.row().classes("gap-2"):
            async def do_refresh():
                if state:
                    await state.refresh()
                ui.notify("已刷新", type="positive")
                ui.navigate.reload()
            
            ui.button("刷新", icon="refresh", on_click=do_refresh).props("outline")
            ui.button("浏览目录", icon="add", on_click=lambda: ui.navigate.to("/catalog")).props("outline")
        
        # =====================================================================
        # MCP 服务器
        # =====================================================================
        if state and state.scan_result and state.scan_result.mcp_servers:
            create_section_header("MCP 服务器", len(state.scan_result.mcp_servers), "dns")
            with ui.row().classes("gap-4 flex-wrap"):
                for server in state.scan_result.mcp_servers:
                    with ui.element("div").classes("w-80"):
                        health = state.get_health(server.name)
                        create_mcp_card(
                            server,
                            health=health,
                            on_click=lambda s=server: show_mcp_detail(s, state.get_health(s.name)),
                        )
        
        # =====================================================================
        # 技能
        # =====================================================================
        if state and state.scan_result and state.scan_result.skills:
            create_section_header("技能", len(state.scan_result.skills), "psychology")
            with ui.row().classes("gap-4 flex-wrap"):
                for skill in state.scan_result.skills:
                    with ui.element("div").classes("w-80"):
                        create_skill_card(
                            skill,
                            on_click=lambda s=skill: show_skill_detail(s),
                        )
        
        # =====================================================================
        # 命令（分页显示）
        # =====================================================================
        if state and state.scan_result and state.scan_result.commands:
            create_section_header("命令", len(state.scan_result.commands), "terminal")
            
            commands = state.scan_result.commands
            show_all = False
            
            with ui.row().classes("gap-4 flex-wrap") as cmd_container:
                for command in commands[:ITEMS_PER_PAGE]:
                    with ui.element("div").classes("w-80"):
                        create_command_card(
                            command,
                            on_click=lambda c=command: show_command_detail(c),
                        )
            
            if len(commands) > ITEMS_PER_PAGE:
                def show_more():
                    cmd_container.clear()
                    with cmd_container:
                        for command in commands:
                            with ui.element("div").classes("w-80"):
                                create_command_card(
                                    command,
                                    on_click=lambda c=command: show_command_detail(c),
                                )
                
                ui.button(
                    f"显示全部 ({len(commands)} 个)",
                    icon="expand_more",
                    on_click=show_more
                ).props("flat")
        
        # =====================================================================
        # 代理
        # =====================================================================
        if state and state.scan_result and state.scan_result.agents:
            create_section_header("代理", len(state.scan_result.agents), "smart_toy")
            with ui.row().classes("gap-4 flex-wrap"):
                for agent in state.scan_result.agents:
                    with ui.element("div").classes("w-80"):
                        create_agent_card(
                            agent,
                            on_click=lambda a=agent: show_agent_detail(a),
                        )
        
        # =====================================================================
        # 空状态
        # =====================================================================
        if state and state.scan_result:
            total = (
                len(state.scan_result.mcp_servers) +
                len(state.scan_result.skills) +
                len(state.scan_result.commands) +
                len(state.scan_result.agents)
            )
            if total == 0:
                create_empty_state(
                    title="还没有安装任何扩展",
                    description="浏览目录来安装热门 MCP 服务器",
                    icon_name="extension",
                    action_text="浏览目录",
                    on_action=lambda: ui.navigate.to("/catalog")
                )


# =============================================================================
# 页面：健康检查
# =============================================================================

@ui.page("/health")
async def page_health():
    """
    健康检查页面：显示 MCP 服务器的健康状态。
    """
    global state

    # 应用主题
    apply_theme()

    if state:
        await state.refresh()

    # 自动刷新检查器（每2秒检查一次）
    async def check_auto_refresh():
        if state and state.needs_refresh:
            logger.info("检测到配置变化，自动刷新...")
            ui.notify("检测到配置变化，正在刷新...", type="info")
            await state.refresh()
            ui.navigate.reload()

    ui.timer(2.0, check_auto_refresh)

    create_header(active="健康", on_theme_toggle=toggle_theme)
    
    with ui.column().classes("w-full max-w-7xl mx-auto p-6 gap-6"):
        ui.label("MCP 健康检查").classes("text-2xl font-bold")
        ui.label("检查所有 MCP 服务器的运行状态").classes("text-gray-500")
        
        # 操作按钮
        async def do_check():
            if state:
                await state.refresh()
            ui.notify("健康检查完成", type="positive")
            ui.navigate.reload()
        
        ui.button("运行检查", icon="play_arrow", on_click=do_check).props("outline").classes("mt-4")
        
        if state and state.scan_result and state.scan_result.mcp_servers:
            # 统计
            healthy = sum(1 for r in state.health_results.values() if r.is_healthy())
            total = len(state.scan_result.mcp_servers)
            
            with ui.row().classes("gap-4 mt-6"):
                create_stat_card("健康", healthy, "check_circle", "green")
                create_stat_card("异常", total - healthy, "error", "red")
            
            # 服务器列表
            create_section_header("服务器状态", total, "dns")
            with ui.row().classes("gap-4 flex-wrap"):
                for server in state.scan_result.mcp_servers:
                    with ui.element("div").classes("w-96"):
                        health = state.get_health(server.name)
                        create_mcp_card(
                            server,
                            health=health,
                            on_click=lambda s=server: show_mcp_detail(s, state.get_health(s.name)),
                            show_actions=True
                        )
        else:
            create_empty_state(
                title="没有配置 MCP 服务器",
                description="浏览目录来安装热门 MCP 服务器",
                icon_name="dns",
                action_text="浏览目录",
                on_action=lambda: ui.navigate.to("/catalog")
            )


# =============================================================================
# 页面：目录
# =============================================================================

@ui.page("/catalog")
async def page_catalog():
    """
    目录页面：浏览和安装热门 MCP 服务器。
    """
    global state

    # 应用主题
    apply_theme()

    # 自动刷新检查器（每2秒检查一次）
    async def check_auto_refresh():
        if state and state.needs_refresh:
            logger.info("检测到配置变化，自动刷新...")
            ui.notify("检测到配置变化，正在刷新...", type="info")
            await state.refresh()
            ui.navigate.reload()

    ui.timer(2.0, check_auto_refresh)

    create_header(active="目录", on_theme_toggle=toggle_theme)
    
    catalog = state.catalog_manager.get_catalog() if state else None
    all_tags = state.catalog_manager.get_all_tags() if state else []
    
    # 获取已安装的服务器名称
    installed_names = set()
    if state and state.scan_result:
        installed_names = {s.name for s in state.scan_result.mcp_servers}
    
    with ui.column().classes("w-full max-w-7xl mx-auto p-6 gap-6"):
        ui.label("MCP 目录").classes("text-2xl font-bold")
        ui.label("发现并安装热门 MCP 服务器").classes("text-gray-500")
        
        # 搜索和筛选
        with ui.row().classes("gap-4 mt-4 items-center flex-wrap"):
            search_input = ui.input(placeholder="搜索...").props("outlined dense").classes("w-64")
            
            # 标签筛选
            with ui.row().classes("gap-2"):
                for tag in ["全部", "official", "database", "web", "community"]:
                    actual_tag = "all" if tag == "全部" else tag
                    if actual_tag == "all" or actual_tag in all_tags:
                        display = "全部" if tag == "全部" else tag
                        ui.button(
                            display,
                            on_click=lambda t=actual_tag: filter_by_tag(t)
                        ).props("flat dense")
        
        # 结果容器
        items_container = ui.row().classes("gap-4 flex-wrap mt-6")
        result_count = ui.label("").classes("text-sm text-gray-500")
        
        def show_items(items):
            """显示目录项。"""
            items_container.clear()
            result_count.set_text(f"共 {len(items)} 个结果")
            
            with items_container:
                if items:
                    for item in items:
                        is_installed = item.name.lower() in {n.lower() for n in installed_names}
                        with ui.element("div").classes("w-96"):
                            create_catalog_card(
                                item,
                                on_install=lambda i=item: handle_install(i),
                                installed=is_installed
                            )
                else:
                    create_empty_state(
                        title="没有找到匹配的结果",
                        description="尝试其他搜索词或标签",
                        icon_name="search_off"
                    )
        
        def filter_by_tag(tag: str):
            """按标签筛选。"""
            if not state or not catalog:
                return
            if tag == "all":
                show_items(catalog.items)
            else:
                show_items(state.catalog_manager.filter_by_tag(tag))
        
        def on_search(e):
            """搜索处理。"""
            if not state or not catalog:
                return
            query = e.value.strip()
            if query:
                show_items(state.catalog_manager.search(query))
            else:
                show_items(catalog.items)
        
        async def handle_install(item):
            """处理安装。"""
            if not item.install:
                ui.notify("此项目没有安装命令", type="warning")
                return
            
            show_install_dialog(item, do_install)
        
        async def do_install(item):
            """执行安装。"""
            if not state or not item.install:
                return

            # 检查 claude CLI 是否可用
            if not is_claude_cli_available():
                ui.notify(
                    "未检测到 claude CLI。请先安装 Claude Code CLI。",
                    type="warning",
                    position="top"
                )
                return

            ui.notify(f"正在安装 {item.name}...", type="info")

            result = await state.executor.run(item.install.command)

            if result.is_success():
                ui.notify(f"{item.name} 安装成功!", type="positive")
                # 刷新
                await state.refresh()
                ui.navigate.reload()
            else:
                ui.notify(f"安装失败: {result.message}", type="negative")
        
        search_input.on("input", on_search)
        
        # 初始显示
        if catalog:
            show_items(catalog.items)


# =============================================================================
# 页面：设置
# =============================================================================

@ui.page("/settings")
async def page_settings():
    """
    设置页面：应用配置和关于信息。
    """
    # 应用主题
    apply_theme()

    create_header(active="设置", on_theme_toggle=toggle_theme)
    
    with ui.column().classes("w-full max-w-3xl mx-auto p-6 gap-6"):
        ui.label("设置").classes("text-2xl font-bold")
        
        # 关于
        with ui.card().classes("w-full p-6"):
            ui.label("关于").classes("text-lg font-bold mb-4")
            
            with ui.grid(columns=2).classes("gap-4"):
                ui.label("应用名称").classes("text-gray-500")
                ui.label(APP_NAME)
                
                ui.label("版本").classes("text-gray-500")
                ui.label(APP_VERSION)
                
                ui.label("项目目录").classes("text-gray-500")
                ui.label(str(state.project_root) if state else "未知").classes("font-mono text-sm")
        
        # 快捷命令
        with ui.card().classes("w-full p-6"):
            ui.label("常用命令").classes("text-lg font-bold mb-4")
            ui.label("以下命令可在终端中使用:").classes("text-gray-500 mb-4")
            
            commands = [
                ("列出 MCP 服务器", "claude mcp list"),
                ("添加 MCP 服务器", "claude mcp add <name> -- <command>"),
                ("删除 MCP 服务器", "claude mcp remove <name>"),
                ("重置项目选择", "claude mcp reset-project-choices"),
            ]
            
            for desc, cmd in commands:
                with ui.row().classes("items-center gap-4 py-2 border-b"):
                    ui.label(desc).classes("text-sm w-40")
                    ui.code(cmd).classes("flex-1 text-xs")
                    ui.button(
                        icon="content_copy",
                        on_click=lambda c=cmd: (
                            ui.run_javascript(f'navigator.clipboard.writeText({repr(c)})'),
                            ui.notify("已复制", type="positive")
                        )
                    ).props("flat round size=sm")
        
        # 导出配置
        with ui.card().classes("w-full p-6"):
            ui.label("数据管理").classes("text-lg font-bold mb-4")
            
            def export_config():
                """导出配置。"""
                if not state or not state.scan_result:
                    ui.notify("没有可导出的数据", type="warning")
                    return
                
                import json
                data = {
                    "mcp_servers": [
                        {"name": s.name, "scope": s.scope, **s.raw_config}
                        for s in state.scan_result.mcp_servers
                    ],
                    "skills": [
                        {"name": s.name, "scope": s.scope, "path": str(s.path)}
                        for s in state.scan_result.skills
                    ],
                    "commands": [
                        {"name": c.name, "scope": c.scope, "path": str(c.path)}
                        for c in state.scan_result.commands
                    ],
                    "agents": [
                        {"name": a.name, "scope": a.scope, "path": str(a.path)}
                        for a in state.scan_result.agents
                    ],
                }
                
                json_str = json.dumps(data, indent=2, ensure_ascii=False)
                ui.download(json_str.encode(), "cc-console-export.json")
                ui.notify("配置已导出", type="positive")
            
            ui.button("导出配置", icon="download", on_click=export_config).props("outline")


# =============================================================================
# 应用入口
# =============================================================================

def main():
    """
    应用主入口。
    """
    global state
    
    # 获取项目目录
    project_root = Path.cwd()
    
    # 初始化应用状态
    state = AppState(project_root)
    
    # 启动文件监控
    state.start_watcher()
    
    # 启动信息
    logger.info(f"启动 {APP_NAME} v{APP_VERSION}")
    logger.info(f"访问地址: http://{SERVER_HOST}:{SERVER_PORT}")
    
    print(f"\n{'=' * 50}")
    print(f"  {APP_NAME} v{APP_VERSION}")
    print(f"  Claude Code 扩展管理控制台")
    print(f"{'=' * 50}")
    print(f"\n  访问地址: http://{SERVER_HOST}:{SERVER_PORT}")
    print(f"  按 Ctrl+C 停止\n")
    
    # 启动 NiceGUI
    ui.run(
        title=f"{APP_NAME} - Claude Code 扩展管理器",
        host=SERVER_HOST,
        port=SERVER_PORT,
        reload=False,
        show=True,
    )


if __name__ == "__main__":
    main()
