"""
配置扫描器模块

扫描 Claude Code 的各类扩展配置：
- MCP 服务器：从 ~/.claude.json 和 .mcp.json 读取
- Skills：从 ~/.claude/skills 和 .claude/skills 读取
- Commands：从 ~/.claude/commands 和 .claude/commands 读取
- Agents：从 ~/.claude/agents 和 .claude/agents 读取
"""

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

from .config import (
    CLAUDE_HOME,
    CLAUDE_JSON,
    CLAUDE_SKILLS_DIR,
    CLAUDE_COMMANDS_DIR,
    CLAUDE_AGENTS_DIR,
    PROJECT_MCP_FILE,
    PROJECT_CLAUDE_DIR,
)
from .logger import get_scanner_logger

# 获取日志记录器
logger = get_scanner_logger()


# =============================================================================
# 数据模型
# =============================================================================

@dataclass
class MCPServer:
    """
    MCP 服务器配置。
    
    属性:
        name: 服务器名称（配置中的 key）
        scope: 作用域，"user" 表示用户级，"project" 表示项目级
        transport: 传输方式，"stdio" 或 "sse"
        command: stdio 类型的启动命令
        args: 命令参数列表
        url: sse 类型的服务器 URL
        env: 环境变量字典
        raw_config: 原始配置字典（用于编辑和导出）
    """
    name: str
    scope: str
    transport: str
    command: Optional[str] = None
    args: list[str] = field(default_factory=list)
    url: Optional[str] = None
    env: dict[str, str] = field(default_factory=dict)
    raw_config: dict = field(default_factory=dict)
    
    def get_full_command(self) -> str:
        """获取完整的启动命令字符串。"""
        if self.command:
            parts = [self.command] + self.args
            return " ".join(parts)
        return ""
    
    def get_env_keys(self) -> list[str]:
        """获取环境变量的键列表。"""
        return list(self.env.keys())


@dataclass
class Skill:
    """
    Claude Code 技能配置。
    
    技能是可复用的提示模板，用于完成特定任务。
    
    属性:
        name: 技能名称（目录名或文件名）
        scope: 作用域
        path: 技能文件路径
        description: 技能描述（从内容中提取）
        content: 技能完整内容
    """
    name: str
    scope: str
    path: Path
    description: str = ""
    content: str = ""


@dataclass
class Command:
    """
    Claude Code 斜杠命令配置。
    
    斜杠命令是快捷指令，可通过 /命令名 触发。
    
    属性:
        name: 命令名称（不含斜杠）
        scope: 作用域
        path: 命令文件路径
        description: 命令描述
        content: 命令完整内容
    """
    name: str
    scope: str
    path: Path
    description: str = ""
    content: str = ""


@dataclass
class Agent:
    """
    Claude Code 代理配置。
    
    代理是专门化的 AI 助手，有特定的工具和能力。
    
    属性:
        name: 代理名称
        scope: 作用域
        path: 代理文件路径
        description: 代理描述
        model: 使用的模型
        tools: 可用工具列表
        content: 代理完整内容
    """
    name: str
    scope: str
    path: Path
    description: str = ""
    model: Optional[str] = None
    tools: list[str] = field(default_factory=list)
    content: str = ""


@dataclass
class ScanResult:
    """
    扫描结果汇总。
    
    包含所有扫描到的扩展配置和可能的错误信息。
    
    属性:
        mcp_servers: MCP 服务器列表
        skills: 技能列表
        commands: 命令列表
        agents: 代理列表
        errors: 扫描过程中的错误信息
    """
    mcp_servers: list[MCPServer] = field(default_factory=list)
    skills: list[Skill] = field(default_factory=list)
    commands: list[Command] = field(default_factory=list)
    agents: list[Agent] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    
    def get_summary(self) -> dict[str, int]:
        """获取扫描结果摘要。"""
        return {
            "mcp_servers": len(self.mcp_servers),
            "skills": len(self.skills),
            "commands": len(self.commands),
            "agents": len(self.agents),
            "errors": len(self.errors),
        }


# =============================================================================
# 扫描器类
# =============================================================================

class Scanner:
    """
    Claude Code 配置扫描器。
    
    负责扫描用户级和项目级的所有扩展配置。
    
    使用示例:
        scanner = Scanner(Path.cwd())
        result = scanner.scan_all()
        print(f"找到 {len(result.mcp_servers)} 个 MCP 服务器")
    """
    
    def __init__(self, project_root: Optional[Path] = None):
        """
        初始化扫描器。
        
        参数:
            project_root: 项目根目录，默认为当前工作目录
        """
        self.project_root = project_root or Path.cwd()
        self.project_claude = self.project_root / PROJECT_CLAUDE_DIR
        self.project_mcp_json = self.project_root / PROJECT_MCP_FILE
        
        logger.debug(f"初始化扫描器，项目根目录: {self.project_root}")
    
    def scan_all(self) -> ScanResult:
        """
        执行完整扫描。
        
        扫描所有用户级和项目级的扩展配置。
        
        返回:
            ScanResult 包含所有扫描结果
        """
        result = ScanResult()
        
        logger.info("开始扫描 Claude Code 配置...")
        
        # 扫描 MCP 服务器
        result.mcp_servers.extend(self._scan_mcp_user(result))
        result.mcp_servers.extend(self._scan_mcp_project(result))
        
        # 扫描技能
        result.skills.extend(self._scan_skills_user(result))
        result.skills.extend(self._scan_skills_project(result))
        
        # 扫描命令
        result.commands.extend(self._scan_commands_user(result))
        result.commands.extend(self._scan_commands_project(result))
        
        # 扫描代理
        result.agents.extend(self._scan_agents_user(result))
        result.agents.extend(self._scan_agents_project(result))
        
        summary = result.get_summary()
        logger.info(
            f"扫描完成: {summary['mcp_servers']} 个 MCP, "
            f"{summary['skills']} 个技能, "
            f"{summary['commands']} 个命令, "
            f"{summary['agents']} 个代理, "
            f"{summary['errors']} 个错误"
        )
        
        return result
    
    # -------------------------------------------------------------------------
    # MCP 服务器扫描
    # -------------------------------------------------------------------------
    
    def _scan_mcp_user(self, result: ScanResult) -> list[MCPServer]:
        """扫描用户级 MCP 服务器配置。"""
        servers = []
        
        if not CLAUDE_JSON.exists():
            logger.debug(f"用户配置文件不存在: {CLAUDE_JSON}")
            return servers
        
        try:
            with open(CLAUDE_JSON, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            mcp_servers = data.get("mcpServers", {})
            for name, config in mcp_servers.items():
                server = self._parse_mcp_config(name, config, "user")
                if server:
                    servers.append(server)
                    logger.debug(f"发现用户级 MCP 服务器: {name}")
                    
        except json.JSONDecodeError as e:
            error_msg = f"用户配置文件 JSON 格式错误: {e}"
            logger.error(error_msg)
            result.errors.append(error_msg)
        except PermissionError:
            error_msg = f"无权限读取用户配置文件: {CLAUDE_JSON}"
            logger.error(error_msg)
            result.errors.append(error_msg)
        except Exception as e:
            error_msg = f"读取用户配置文件失败: {e}"
            logger.error(error_msg)
            result.errors.append(error_msg)
        
        return servers
    
    def _scan_mcp_project(self, result: ScanResult) -> list[MCPServer]:
        """扫描项目级 MCP 服务器配置。"""
        servers = []
        
        if not self.project_mcp_json.exists():
            logger.debug(f"项目 MCP 配置不存在: {self.project_mcp_json}")
            return servers
        
        try:
            with open(self.project_mcp_json, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            mcp_servers = data.get("mcpServers", {})
            for name, config in mcp_servers.items():
                server = self._parse_mcp_config(name, config, "project")
                if server:
                    servers.append(server)
                    logger.debug(f"发现项目级 MCP 服务器: {name}")
                    
        except json.JSONDecodeError as e:
            error_msg = f"项目 MCP 配置 JSON 格式错误: {e}"
            logger.error(error_msg)
            result.errors.append(error_msg)
        except Exception as e:
            error_msg = f"读取项目 MCP 配置失败: {e}"
            logger.error(error_msg)
            result.errors.append(error_msg)
        
        return servers
    
    def _parse_mcp_config(self, name: str, config: dict, scope: str) -> Optional[MCPServer]:
        """
        解析单个 MCP 服务器配置。
        
        参数:
            name: 服务器名称
            config: 配置字典
            scope: 作用域
        
        返回:
            MCPServer 实例，解析失败返回 None
        """
        if not isinstance(config, dict):
            logger.warning(f"MCP 配置格式无效: {name}")
            return None
        
        # 判断传输类型
        if "command" in config:
            return MCPServer(
                name=name,
                scope=scope,
                transport="stdio",
                command=config.get("command"),
                args=config.get("args", []),
                env=config.get("env", {}),
                raw_config=config
            )
        elif "url" in config:
            return MCPServer(
                name=name,
                scope=scope,
                transport="sse",
                url=config.get("url"),
                env=config.get("env", {}),
                raw_config=config
            )
        
        logger.warning(f"MCP 配置缺少 command 或 url: {name}")
        return None
    
    # -------------------------------------------------------------------------
    # 技能扫描
    # -------------------------------------------------------------------------
    
    def _scan_skills_user(self, result: ScanResult) -> list[Skill]:
        """扫描用户级技能。"""
        return self._scan_skills_dir(CLAUDE_SKILLS_DIR, "user", result)
    
    def _scan_skills_project(self, result: ScanResult) -> list[Skill]:
        """扫描项目级技能。"""
        return self._scan_skills_dir(self.project_claude / "skills", "project", result)
    
    def _scan_skills_dir(self, skills_dir: Path, scope: str, result: ScanResult) -> list[Skill]:
        """
        扫描技能目录。
        
        技能可以是：
        1. 目录形式：包含 SKILL.md 文件
        2. 文件形式：单个 .md 文件
        """
        skills = []
        
        if not skills_dir.exists():
            return skills
        
        try:
            for item in skills_dir.iterdir():
                if item.is_dir():
                    # 目录形式的技能
                    skill_file = item / "SKILL.md"
                    if skill_file.exists():
                        skill = self._parse_skill(item.name, skill_file, scope)
                        if skill:
                            skills.append(skill)
                elif item.suffix == ".md":
                    # 文件形式的技能
                    skill = self._parse_skill(item.stem, item, scope)
                    if skill:
                        skills.append(skill)
        except PermissionError:
            error_msg = f"无权限访问技能目录: {skills_dir}"
            logger.warning(error_msg)
            result.errors.append(error_msg)
        
        return skills
    
    def _parse_skill(self, name: str, path: Path, scope: str) -> Optional[Skill]:
        """解析技能文件。"""
        try:
            content = path.read_text(encoding='utf-8')
            description = self._extract_description(content)
            return Skill(
                name=name,
                scope=scope,
                path=path,
                description=description,
                content=content
            )
        except Exception as e:
            logger.warning(f"解析技能文件失败 {path}: {e}")
            return None
    
    # -------------------------------------------------------------------------
    # 命令扫描
    # -------------------------------------------------------------------------
    
    def _scan_commands_user(self, result: ScanResult) -> list[Command]:
        """扫描用户级命令。"""
        return self._scan_commands_dir(CLAUDE_COMMANDS_DIR, "user", result)
    
    def _scan_commands_project(self, result: ScanResult) -> list[Command]:
        """扫描项目级命令。"""
        return self._scan_commands_dir(self.project_claude / "commands", "project", result)
    
    def _scan_commands_dir(self, commands_dir: Path, scope: str, result: ScanResult) -> list[Command]:
        """扫描命令目录。"""
        commands = []
        
        if not commands_dir.exists():
            return commands
        
        try:
            for item in commands_dir.rglob("*.md"):
                # 命令名是相对路径（不含 .md 扩展名）
                rel_path = item.relative_to(commands_dir)
                name = str(rel_path.with_suffix(""))
                cmd = self._parse_command(name, item, scope)
                if cmd:
                    commands.append(cmd)
        except PermissionError:
            error_msg = f"无权限访问命令目录: {commands_dir}"
            logger.warning(error_msg)
            result.errors.append(error_msg)
        
        return commands
    
    def _parse_command(self, name: str, path: Path, scope: str) -> Optional[Command]:
        """解析命令文件。"""
        try:
            content = path.read_text(encoding='utf-8')
            description = self._extract_description(content)
            return Command(
                name=name,
                scope=scope,
                path=path,
                description=description,
                content=content
            )
        except Exception as e:
            logger.warning(f"解析命令文件失败 {path}: {e}")
            return None
    
    # -------------------------------------------------------------------------
    # 代理扫描
    # -------------------------------------------------------------------------
    
    def _scan_agents_user(self, result: ScanResult) -> list[Agent]:
        """扫描用户级代理。"""
        return self._scan_agents_dir(CLAUDE_AGENTS_DIR, "user", result)
    
    def _scan_agents_project(self, result: ScanResult) -> list[Agent]:
        """扫描项目级代理。"""
        return self._scan_agents_dir(self.project_claude / "agents", "project", result)
    
    def _scan_agents_dir(self, agents_dir: Path, scope: str, result: ScanResult) -> list[Agent]:
        """扫描代理目录。"""
        agents = []
        
        if not agents_dir.exists():
            return agents
        
        try:
            for item in agents_dir.rglob("*.md"):
                rel_path = item.relative_to(agents_dir)
                name = str(rel_path.with_suffix(""))
                agent = self._parse_agent(name, item, scope)
                if agent:
                    agents.append(agent)
        except PermissionError:
            error_msg = f"无权限访问代理目录: {agents_dir}"
            logger.warning(error_msg)
            result.errors.append(error_msg)
        
        return agents
    
    def _parse_agent(self, name: str, path: Path, scope: str) -> Optional[Agent]:
        """
        解析代理文件。
        
        代理文件可能包含 YAML frontmatter，格式如：
        ---
        description: 代理描述
        model: claude-3-opus
        tools: [Read, Write, Bash]
        ---
        """
        try:
            content = path.read_text(encoding='utf-8')
            description = ""
            model = None
            tools = []
            
            # 解析 YAML frontmatter
            if content.startswith("---"):
                end = content.find("---", 3)
                if end != -1:
                    frontmatter = content[3:end]
                    for line in frontmatter.split("\n"):
                        line = line.strip()
                        if line.startswith("description:"):
                            description = line.split(":", 1)[1].strip().strip('"\'')
                        elif line.startswith("model:"):
                            model = line.split(":", 1)[1].strip().strip('"\'')
                        elif line.startswith("tools:"):
                            tools_part = line.split(":", 1)[1].strip()
                            if tools_part.startswith("["):
                                tools = [t.strip().strip('"\'') for t in tools_part.strip("[]").split(",") if t.strip()]
            
            # 如果 frontmatter 中没有描述，从内容中提取
            if not description:
                description = self._extract_description(content)
            
            return Agent(
                name=name,
                scope=scope,
                path=path,
                description=description,
                model=model,
                tools=tools,
                content=content
            )
        except Exception as e:
            logger.warning(f"解析代理文件失败 {path}: {e}")
            return None
    
    # -------------------------------------------------------------------------
    # 工具方法
    # -------------------------------------------------------------------------
    
    def _extract_description(self, content: str) -> str:
        """
        从 Markdown 内容中提取描述。
        
        取第一个有意义的非空行作为描述。
        """
        lines = content.split("\n")
        in_frontmatter = False
        
        for line in lines:
            line = line.strip()
            
            # 跳过 frontmatter
            if line == "---":
                in_frontmatter = not in_frontmatter
                continue
            if in_frontmatter:
                continue
            
            # 跳过空行
            if not line:
                continue
            
            # 移除 Markdown 标题前缀
            if line.startswith("#"):
                line = line.lstrip("#").strip()
            
            # 返回第一个有意义的行
            if line:
                max_len = 100
                if len(line) > max_len:
                    return line[:max_len] + "..."
                return line
        
        return ""


# =============================================================================
# 便捷函数
# =============================================================================

def get_scanner(project_root: Optional[Path] = None) -> Scanner:
    """
    获取扫描器实例。
    
    参数:
        project_root: 项目根目录
    
    返回:
        Scanner 实例
    """
    return Scanner(project_root)
