"""
弹窗模块

提供各种弹窗/对话框组件：
- 详情查看弹窗
- 确认对话框
- 安装进度弹窗
"""

from typing import Callable, Optional

from nicegui import ui

from ..scanner import MCPServer, Skill, Command, Agent
from ..health import HealthResult, HealthStatus
from ..catalog import CatalogItem
from ..executor import MCPCommandGenerator


# =============================================================================
# MCP 服务器详情弹窗
# =============================================================================

def show_mcp_detail(
    server: MCPServer,
    health: Optional[HealthResult] = None,
    on_delete: Optional[Callable] = None
):
    """
    显示 MCP 服务器详情弹窗。
    
    参数:
        server: MCP 服务器配置
        health: 健康检查结果
        on_delete: 删除回调
    """
    with ui.dialog() as dialog, ui.card().classes("w-full max-w-2xl"):
        # 标题栏
        with ui.row().classes("items-center justify-between w-full mb-4"):
            with ui.row().classes("items-center gap-2"):
                ui.icon("dns", color="primary", size="md")
                ui.label(server.name).classes("text-xl font-bold")
            ui.button(icon="close", on_click=dialog.close).props("flat round")
        
        # 基本信息
        ui.label("基本信息").classes("text-sm font-bold text-gray-500 mb-2")
        with ui.grid(columns=2).classes("gap-4 w-full mb-4"):
            _info_item("作用域", "用户级" if server.scope == "user" else "项目级")
            _info_item("传输方式", server.transport.upper())
            if server.command:
                _info_item("命令", server.command, code=True)
            if server.url:
                _info_item("URL", server.url)
        
        # 参数
        if server.args:
            ui.label("命令参数").classes("text-sm font-bold text-gray-500 mb-2")
            ui.code(" ".join(server.args)).classes("w-full mb-4")
        
        # 环境变量
        if server.env:
            ui.label("环境变量").classes("text-sm font-bold text-gray-500 mb-2")
            with ui.column().classes("gap-1 mb-4 w-full"):
                for key, value in server.env.items():
                    with ui.row().classes("items-center gap-2"):
                        ui.label(key).classes("font-mono text-sm font-bold")
                        ui.label("=").classes("text-gray-400")
                        # 隐藏敏感值
                        display_value = "****" if _is_sensitive_key(key) else value
                        ui.label(display_value).classes("font-mono text-sm text-gray-500")
        
        # 健康状态
        if health:
            ui.label("健康状态").classes("text-sm font-bold text-gray-500 mb-2")
            status_color = "green" if health.is_healthy() else "red" if health.status == HealthStatus.UNHEALTHY else "gray"
            with ui.row().classes("items-center gap-2 mb-2"):
                ui.icon(health.get_status_icon(), color=status_color)
                ui.label(health.message)
            
            if health.details:
                ui.code(health.details).classes("w-full text-xs")
            
            if health.suggestions:
                ui.label("修复建议").classes("text-sm font-bold text-gray-500 mt-4 mb-2")
                with ui.column().classes("gap-1"):
                    for suggestion in health.suggestions:
                        with ui.row().classes("items-start gap-2"):
                            ui.icon("arrow_right", size="xs", color="gray")
                            ui.label(suggestion).classes("text-sm")
        
        ui.separator().classes("my-4")
        
        # 操作按钮
        with ui.row().classes("justify-end gap-2 w-full"):
            # 复制命令
            cmd = MCPCommandGenerator.remove_server(server.name)
            ui.button("复制删除命令", icon="content_copy", on_click=lambda: _copy_and_notify(cmd)).props("flat")
            
            # 删除按钮
            if on_delete:
                ui.button("删除服务器", icon="delete", on_click=lambda: _confirm_delete(dialog, server, on_delete)).props("flat color=red")
            
            ui.button("关闭", on_click=dialog.close).props("flat")
    
    dialog.open()


# =============================================================================
# 技能详情弹窗
# =============================================================================

def show_skill_detail(skill: Skill):
    """
    显示技能详情弹窗。
    
    参数:
        skill: 技能配置
    """
    with ui.dialog() as dialog, ui.card().classes("w-full max-w-3xl max-h-[80vh]"):
        # 标题栏
        with ui.row().classes("items-center justify-between w-full mb-4"):
            with ui.row().classes("items-center gap-2"):
                ui.icon("psychology", color="purple", size="md")
                ui.label(skill.name).classes("text-xl font-bold")
                ui.badge("用户级" if skill.scope == "user" else "项目级")
            ui.button(icon="close", on_click=dialog.close).props("flat round")
        
        # 路径
        with ui.row().classes("items-center gap-2 mb-4"):
            ui.icon("folder", size="sm", color="gray")
            ui.label(str(skill.path)).classes("text-sm text-gray-500 font-mono")
        
        # 内容
        ui.label("内容预览").classes("text-sm font-bold text-gray-500 mb-2")
        with ui.scroll_area().classes("w-full h-96 border rounded"):
            ui.markdown(skill.content).classes("p-4")
        
        ui.separator().classes("my-4")
        
        # 操作
        with ui.row().classes("justify-end gap-2 w-full"):
            ui.button("复制内容", icon="content_copy", on_click=lambda: _copy_and_notify(skill.content)).props("flat")
            ui.button("关闭", on_click=dialog.close).props("flat")
    
    dialog.open()


# =============================================================================
# 命令详情弹窗
# =============================================================================

def show_command_detail(command: Command):
    """
    显示命令详情弹窗。
    
    参数:
        command: 命令配置
    """
    with ui.dialog() as dialog, ui.card().classes("w-full max-w-3xl max-h-[80vh]"):
        # 标题栏
        with ui.row().classes("items-center justify-between w-full mb-4"):
            with ui.row().classes("items-center gap-2"):
                ui.icon("terminal", color="green", size="md")
                ui.label(f"/{command.name}").classes("text-xl font-bold font-mono")
                ui.badge("用户级" if command.scope == "user" else "项目级")
            ui.button(icon="close", on_click=dialog.close).props("flat round")
        
        # 使用说明
        ui.label("使用方式").classes("text-sm font-bold text-gray-500 mb-2")
        with ui.row().classes("items-center gap-2 mb-4 p-3 bg-gray-100 rounded"):
            ui.label(f"在 Claude Code 中输入:").classes("text-sm")
            ui.code(f"/{command.name}").classes("text-sm")
        
        # 路径
        with ui.row().classes("items-center gap-2 mb-4"):
            ui.icon("folder", size="sm", color="gray")
            ui.label(str(command.path)).classes("text-sm text-gray-500 font-mono")
        
        # 内容
        ui.label("命令内容").classes("text-sm font-bold text-gray-500 mb-2")
        with ui.scroll_area().classes("w-full h-80 border rounded"):
            ui.markdown(command.content).classes("p-4")
        
        ui.separator().classes("my-4")
        
        with ui.row().classes("justify-end gap-2 w-full"):
            ui.button("复制命令名", icon="content_copy", on_click=lambda: _copy_and_notify(f"/{command.name}")).props("flat")
            ui.button("关闭", on_click=dialog.close).props("flat")
    
    dialog.open()


# =============================================================================
# 代理详情弹窗
# =============================================================================

def show_agent_detail(agent: Agent):
    """
    显示代理详情弹窗。
    
    参数:
        agent: 代理配置
    """
    with ui.dialog() as dialog, ui.card().classes("w-full max-w-3xl max-h-[80vh]"):
        # 标题栏
        with ui.row().classes("items-center justify-between w-full mb-4"):
            with ui.row().classes("items-center gap-2"):
                ui.icon("smart_toy", color="orange", size="md")
                ui.label(agent.name).classes("text-xl font-bold")
                ui.badge("用户级" if agent.scope == "user" else "项目级")
            ui.button(icon="close", on_click=dialog.close).props("flat round")
        
        # 基本信息
        if agent.model:
            with ui.row().classes("items-center gap-2 mb-4"):
                ui.label("模型:").classes("text-sm text-gray-500")
                ui.badge(agent.model, color="blue")
        
        # 可用工具
        if agent.tools:
            ui.label("可用工具").classes("text-sm font-bold text-gray-500 mb-2")
            with ui.row().classes("gap-2 flex-wrap mb-4"):
                for tool in agent.tools:
                    ui.badge(tool, color="gray")
        
        # 路径
        with ui.row().classes("items-center gap-2 mb-4"):
            ui.icon("folder", size="sm", color="gray")
            ui.label(str(agent.path)).classes("text-sm text-gray-500 font-mono")
        
        # 内容
        ui.label("代理配置").classes("text-sm font-bold text-gray-500 mb-2")
        with ui.scroll_area().classes("w-full h-80 border rounded"):
            ui.markdown(agent.content).classes("p-4")
        
        ui.separator().classes("my-4")
        
        with ui.row().classes("justify-end gap-2 w-full"):
            ui.button("关闭", on_click=dialog.close).props("flat")
    
    dialog.open()


# =============================================================================
# 确认对话框
# =============================================================================

def show_confirm(
    title: str,
    message: str,
    on_confirm: Callable,
    confirm_text: str = "确认",
    cancel_text: str = "取消",
    danger: bool = False
):
    """
    显示确认对话框。
    
    参数:
        title: 标题
        message: 消息内容
        on_confirm: 确认回调
        confirm_text: 确认按钮文本
        cancel_text: 取消按钮文本
        danger: 是否为危险操作
    """
    with ui.dialog() as dialog, ui.card().classes("p-6"):
        ui.label(title).classes("text-lg font-bold mb-4")
        ui.label(message).classes("text-gray-600 mb-6")
        
        with ui.row().classes("justify-end gap-2"):
            ui.button(cancel_text, on_click=dialog.close).props("flat")
            confirm_props = "color=red" if danger else ""
            ui.button(confirm_text, on_click=lambda: (on_confirm(), dialog.close())).props(confirm_props)
    
    dialog.open()


# =============================================================================
# 安装弹窗
# =============================================================================

def show_install_dialog(item: CatalogItem, on_install: Callable):
    """
    显示安装确认弹窗。
    
    参数:
        item: 目录项
        on_install: 安装回调
    """
    with ui.dialog() as dialog, ui.card().classes("w-full max-w-lg"):
        ui.label(f"安装 {item.name}").classes("text-lg font-bold mb-4")
        
        ui.label("将执行以下命令:").classes("text-sm text-gray-500 mb-2")
        if item.install:
            ui.code(item.install.command).classes("w-full mb-4")
            
            if item.install.notes:
                with ui.row().classes("items-start gap-2 p-3 bg-orange-50 rounded mb-4"):
                    ui.icon("warning", color="orange", size="sm")
                    ui.label(item.install.notes).classes("text-sm text-orange-700")
        
        with ui.row().classes("justify-end gap-2"):
            ui.button("取消", on_click=dialog.close).props("flat")
            ui.button("安装", icon="download", on_click=lambda: (on_install(item), dialog.close()))
    
    dialog.open()


# =============================================================================
# 工具函数
# =============================================================================

def _info_item(label: str, value: str, code: bool = False):
    """创建信息项。"""
    with ui.column().classes("gap-1"):
        ui.label(label).classes("text-xs text-gray-400")
        if code:
            ui.label(value).classes("font-mono text-sm")
        else:
            ui.label(value).classes("text-sm")


def _is_sensitive_key(key: str) -> bool:
    """判断是否为敏感的环境变量键。"""
    sensitive_words = ["key", "token", "secret", "password", "credential", "auth"]
    key_lower = key.lower()
    return any(word in key_lower for word in sensitive_words)


def _copy_and_notify(text: str):
    """复制并提示。"""
    ui.run_javascript(f'navigator.clipboard.writeText({repr(text)})')
    ui.notify("已复制到剪贴板", type="positive")


def _confirm_delete(dialog, server: MCPServer, on_delete: Callable):
    """确认删除。"""
    dialog.close()
    show_confirm(
        title=f"删除 {server.name}?",
        message=f"确定要删除 MCP 服务器 '{server.name}' 吗？此操作无法撤销。",
        on_confirm=lambda: on_delete(server),
        confirm_text="删除",
        danger=True
    )
