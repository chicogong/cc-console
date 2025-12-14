"""
UI 组件模块

提供可复用的 UI 组件：
- 统计卡片
- MCP 服务器卡片
- 技能/命令/代理卡片
- 目录项卡片
"""

from typing import Callable, Optional

from nicegui import ui

from ..config import SCOPE_COLORS, TRANSPORT_COLORS, COLORS
from ..scanner import MCPServer, Skill, Command, Agent
from ..health import HealthResult, HealthStatus
from ..catalog import CatalogItem


# =============================================================================
# 样式常量
# =============================================================================

# 卡片基础样式
CARD_CLASSES = "p-4 hover:shadow-lg transition-shadow"

# 标题样式
TITLE_CLASSES = "font-bold text-lg"

# 描述样式
DESC_CLASSES = "text-sm text-gray-500 mt-2"

# 小字样式
SMALL_CLASSES = "text-xs text-gray-400"


# =============================================================================
# 通用组件
# =============================================================================

def create_header(active: str = "", on_navigate: Optional[Callable] = None, on_theme_toggle: Optional[Callable] = None):
    """
    创建导航头部。

    参数:
        active: 当前活动页面名称
        on_navigate: 导航回调函数
        on_theme_toggle: 主题切换回调函数
    """
    with ui.header().classes("bg-gray-900 items-center justify-between px-8"):
        # Logo 和标题
        with ui.row().classes("items-center gap-3"):
            ui.icon("hub", color="primary", size="md")
            ui.label("cc-console").classes("text-xl font-bold text-white")
            ui.label("Claude Code 扩展管理器").classes("text-sm text-gray-400 hidden md:block")

        # 导航按钮和主题切换
        with ui.row().classes("gap-2 items-center"):
            navs = [
                ("首页", "/", "home"),
                ("健康", "/health", "monitor_heart"),
                ("目录", "/catalog", "apps"),
                ("设置", "/settings", "settings"),
            ]
            for name, path, icon in navs:
                is_active = name == active
                with ui.button(on_click=lambda p=path: ui.navigate.to(p)).props(
                    f"flat {'color=primary' if is_active else 'color=white'}"
                ):
                    ui.icon(icon, size="sm")
                    ui.label(name).classes("ml-1 hidden sm:block")

            # 主题切换按钮
            if on_theme_toggle:
                ui.button(
                    icon="light_mode",
                    on_click=on_theme_toggle
                ).props("flat round color=white").tooltip("切换主题")


def create_stat_card(
    title: str,
    value: int,
    icon_name: str,
    color: str,
    subtitle: str = ""
):
    """
    创建统计卡片。
    
    参数:
        title: 标题
        value: 数值
        icon_name: Material 图标名称
        color: 图标颜色
        subtitle: 副标题
    """
    with ui.card().classes("p-5"):
        with ui.row().classes("items-center gap-4"):
            # 图标
            with ui.element("div").classes(f"p-3 rounded-xl bg-{color}-50"):
                ui.icon(icon_name, color=color, size="lg")
            
            # 数值和标题
            with ui.column().classes("gap-0"):
                ui.label(str(value)).classes("text-3xl font-bold")
                ui.label(title).classes("text-sm text-gray-500")
                if subtitle:
                    ui.label(subtitle).classes("text-xs text-gray-400")


def create_section_header(title: str, count: int = 0, icon_name: str = ""):
    """
    创建区域标题。
    
    参数:
        title: 标题文本
        count: 项目数量
        icon_name: 图标名称
    """
    with ui.row().classes("items-center gap-2 mb-4"):
        if icon_name:
            ui.icon(icon_name, color="gray", size="sm")
        ui.label(title).classes("text-lg font-bold")
        if count > 0:
            ui.badge(str(count), color="gray")


def create_empty_state(
    title: str,
    description: str = "",
    icon_name: str = "inbox",
    action_text: str = "",
    on_action: Optional[Callable] = None
):
    """
    创建空状态提示。
    
    参数:
        title: 标题
        description: 描述
        icon_name: 图标名称
        action_text: 操作按钮文本
        on_action: 操作回调
    """
    with ui.card().classes("p-12 text-center"):
        ui.icon(icon_name, size="xl", color="gray")
        ui.label(title).classes("text-xl text-gray-500 mt-4")
        if description:
            ui.label(description).classes("text-sm text-gray-400 mt-2")
        if action_text and on_action:
            ui.button(action_text, icon="add", on_click=on_action).classes("mt-4")


# =============================================================================
# 标签组件
# =============================================================================

def create_scope_badge(scope: str):
    """创建作用域标签。"""
    color = SCOPE_COLORS.get(scope, "gray")
    label = "用户" if scope == "user" else "项目"
    ui.badge(label, color=color)


def create_transport_badge(transport: str):
    """创建传输类型标签。"""
    color = TRANSPORT_COLORS.get(transport, "gray")
    ui.badge(transport.upper(), color=color)


def create_status_icon(status: HealthStatus):
    """创建状态图标。"""
    if status == HealthStatus.HEALTHY:
        ui.icon("check_circle", color="green", size="sm")
    elif status == HealthStatus.UNHEALTHY:
        ui.icon("error", color="red", size="sm")
    else:
        ui.icon("help", color="gray", size="sm")


# =============================================================================
# MCP 服务器卡片
# =============================================================================

def create_mcp_card(
    server: MCPServer,
    health: Optional[HealthResult] = None,
    on_click: Optional[Callable] = None,
    on_delete: Optional[Callable] = None,
    show_actions: bool = True
):
    """
    创建 MCP 服务器卡片。
    
    参数:
        server: MCP 服务器配置
        health: 健康检查结果
        on_click: 点击回调
        on_delete: 删除回调
        show_actions: 是否显示操作按钮
    """
    status = health.status if health else HealthStatus.UNKNOWN
    
    with ui.card().classes(CARD_CLASSES).on("click", lambda: on_click(server) if on_click else None):
        # 头部：名称和状态
        with ui.row().classes("items-center justify-between w-full"):
            with ui.row().classes("items-center gap-2"):
                ui.icon("dns", color="primary")
                ui.label(server.name).classes(TITLE_CLASSES)
            create_status_icon(status)
        
        # 标签
        with ui.row().classes("gap-2 mt-2"):
            create_scope_badge(server.scope)
            create_transport_badge(server.transport)
        
        # 命令/URL
        if server.command:
            with ui.row().classes("items-center gap-2 mt-3"):
                ui.icon("terminal", size="xs", color="gray")
                ui.label(server.command).classes("text-sm text-gray-500 font-mono truncate")
        elif server.url:
            with ui.row().classes("items-center gap-2 mt-3"):
                ui.icon("link", size="xs", color="gray")
                ui.label(server.url).classes("text-sm text-gray-500 truncate")
        
        # 健康状态消息
        if health and health.message:
            ui.label(health.message).classes("text-xs text-gray-400 mt-2")
        
        # 操作按钮
        if show_actions:
            with ui.row().classes("gap-1 mt-3"):
                ui.button(icon="visibility", on_click=lambda: on_click(server) if on_click else None).props("flat round size=sm").tooltip("查看详情")
                ui.button(icon="content_copy", on_click=lambda: copy_to_clipboard(server.get_full_command())).props("flat round size=sm").tooltip("复制命令")
                if on_delete:
                    ui.button(icon="delete", on_click=lambda: on_delete(server)).props("flat round size=sm color=red").tooltip("删除")


# =============================================================================
# 技能卡片
# =============================================================================

def create_skill_card(
    skill: Skill,
    on_click: Optional[Callable] = None,
    show_actions: bool = True
):
    """
    创建技能卡片。
    
    参数:
        skill: 技能配置
        on_click: 点击回调
        show_actions: 是否显示操作按钮
    """
    with ui.card().classes(CARD_CLASSES).on("click", lambda: on_click(skill) if on_click else None):
        # 头部
        with ui.row().classes("items-center gap-2"):
            ui.icon("psychology", color="purple")
            ui.label(skill.name).classes(TITLE_CLASSES)
            create_scope_badge(skill.scope)
        
        # 描述
        if skill.description:
            ui.label(skill.description).classes(DESC_CLASSES + " line-clamp-2")
        
        # 操作
        if show_actions:
            with ui.row().classes("gap-1 mt-3"):
                ui.button(icon="visibility", on_click=lambda: on_click(skill) if on_click else None).props("flat round size=sm").tooltip("查看内容")
                ui.button(icon="folder_open", on_click=lambda: open_in_finder(skill.path)).props("flat round size=sm").tooltip("打开文件位置")


# =============================================================================
# 命令卡片
# =============================================================================

def create_command_card(
    command: Command,
    on_click: Optional[Callable] = None,
    show_actions: bool = True
):
    """
    创建命令卡片。
    
    参数:
        command: 命令配置
        on_click: 点击回调
        show_actions: 是否显示操作按钮
    """
    with ui.card().classes(CARD_CLASSES).on("click", lambda: on_click(command) if on_click else None):
        # 头部
        with ui.row().classes("items-center gap-2"):
            ui.icon("terminal", color="green")
            ui.label(f"/{command.name}").classes(TITLE_CLASSES + " font-mono")
            create_scope_badge(command.scope)
        
        # 描述
        if command.description:
            ui.label(command.description).classes(DESC_CLASSES + " line-clamp-2")
        
        # 操作
        if show_actions:
            with ui.row().classes("gap-1 mt-3"):
                ui.button(icon="visibility", on_click=lambda: on_click(command) if on_click else None).props("flat round size=sm").tooltip("查看内容")
                ui.button(icon="content_copy", on_click=lambda: copy_to_clipboard(f"/{command.name}")).props("flat round size=sm").tooltip("复制命令")


# =============================================================================
# 代理卡片
# =============================================================================

def create_agent_card(
    agent: Agent,
    on_click: Optional[Callable] = None,
    show_actions: bool = True
):
    """
    创建代理卡片。
    
    参数:
        agent: 代理配置
        on_click: 点击回调
        show_actions: 是否显示操作按钮
    """
    with ui.card().classes(CARD_CLASSES).on("click", lambda: on_click(agent) if on_click else None):
        # 头部
        with ui.row().classes("items-center gap-2"):
            ui.icon("smart_toy", color="orange")
            ui.label(agent.name).classes(TITLE_CLASSES)
            create_scope_badge(agent.scope)
        
        # 模型
        if agent.model:
            ui.badge(agent.model, color="blue").classes("mt-2")
        
        # 描述
        if agent.description:
            ui.label(agent.description).classes(DESC_CLASSES + " line-clamp-2")
        
        # 工具
        if agent.tools:
            with ui.row().classes("gap-1 mt-2 flex-wrap"):
                for tool in agent.tools[:5]:
                    ui.badge(tool, color="gray")
                if len(agent.tools) > 5:
                    ui.badge(f"+{len(agent.tools) - 5}", color="gray")
        
        # 操作
        if show_actions:
            with ui.row().classes("gap-1 mt-3"):
                ui.button(icon="visibility", on_click=lambda: on_click(agent) if on_click else None).props("flat round size=sm").tooltip("查看内容")


# =============================================================================
# 目录项卡片
# =============================================================================

def create_catalog_card(
    item: CatalogItem,
    on_install: Optional[Callable] = None,
    installed: bool = False
):
    """
    创建目录项卡片。
    
    参数:
        item: 目录项
        on_install: 安装回调
        installed: 是否已安装
    """
    with ui.card().classes(CARD_CLASSES):
        # 头部
        with ui.row().classes("items-start justify-between w-full"):
            with ui.column().classes("gap-1 flex-1"):
                with ui.row().classes("items-center gap-2"):
                    ui.label(item.name).classes(TITLE_CLASSES)
                    if installed:
                        ui.badge("已安装", color="green")
                ui.label(item.description).classes("text-sm text-gray-500")
            
            # 链接
            if item.homepage:
                ui.button(icon="open_in_new", on_click=lambda: ui.navigate.to(item.homepage, new_tab=True)).props("flat round size=sm").tooltip("项目主页")
        
        # 标签
        with ui.row().classes("gap-1 mt-3 flex-wrap"):
            for tag in item.tags[:4]:
                color = "green" if tag == "official" else "purple" if tag == "community" else "gray"
                ui.badge(tag, color=color)
        
        # 安装命令
        if item.install:
            with ui.expansion("安装命令", icon="terminal").classes("w-full mt-3"):
                with ui.row().classes("items-center gap-2 w-full"):
                    ui.code(item.install.command).classes("flex-1 text-xs")
                    ui.button(icon="content_copy", on_click=lambda: copy_to_clipboard(item.install.command)).props("flat round size=sm").tooltip("复制")
                
                if item.install.notes:
                    ui.label(f"注意: {item.install.notes}").classes("text-xs text-orange-500 mt-2")
                
                # 安装按钮
                if on_install and not installed:
                    ui.button(
                        "一键安装",
                        icon="download",
                        on_click=lambda: on_install(item)
                    ).props("outline").classes("mt-3")


# =============================================================================
# 工具函数
# =============================================================================

def copy_to_clipboard(text: str):
    """复制文本到剪贴板。"""
    ui.run_javascript(f'navigator.clipboard.writeText({repr(text)})')
    ui.notify("已复制到剪贴板", type="positive")


def open_in_finder(path):
    """在 Finder 中打开文件位置。"""
    import subprocess
    try:
        subprocess.run(["open", "-R", str(path)], check=True)
    except Exception:
        ui.notify("无法打开文件位置", type="negative")
