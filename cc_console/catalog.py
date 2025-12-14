"""
安装目录模块

管理热门 MCP 服务器的安装目录：
- 加载和解析 catalog.json
- 搜索和筛选功能
- 生成安装命令
"""

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from .config import MAX_SEARCH_RESULTS, DEFAULT_CATALOG_TAGS
from .logger import get_catalog_logger

# 获取日志记录器
logger = get_catalog_logger()


# =============================================================================
# 数据模型
# =============================================================================

@dataclass
class InstallInfo:
    """
    安装信息。
    
    属性:
        command: 安装命令（可直接执行）
        notes: 安装说明或注意事项
    """
    command: str
    notes: str = ""
    
    def get_claude_command(self) -> str:
        """获取 Claude Code 格式的安装命令。"""
        return self.command


@dataclass
class CatalogItem:
    """
    目录项。
    
    表示一个可安装的 MCP 服务器或插件。
    
    属性:
        id: 唯一标识符
        type: 类型（mcp, plugin-marketplace, plugin）
        name: 显示名称
        description: 描述
        tags: 标签列表（用于筛选）
        homepage: 项目主页 URL
        install: 安装信息
    """
    id: str
    type: str
    name: str
    description: str
    tags: list[str] = field(default_factory=list)
    homepage: str = ""
    install: Optional[InstallInfo] = None
    
    def has_tag(self, tag: str) -> bool:
        """检查是否包含指定标签。"""
        return tag.lower() in [t.lower() for t in self.tags]
    
    def matches_search(self, query: str) -> bool:
        """
        检查是否匹配搜索查询。
        
        搜索范围：名称、描述、标签
        """
        query_lower = query.lower()
        
        # 检查名称
        if query_lower in self.name.lower():
            return True
        
        # 检查描述
        if query_lower in self.description.lower():
            return True
        
        # 检查标签
        for tag in self.tags:
            if query_lower in tag.lower():
                return True
        
        return False
    
    def get_primary_tag(self) -> str:
        """获取主要标签（第一个标签）。"""
        return self.tags[0] if self.tags else "其他"


@dataclass
class Catalog:
    """
    完整目录。
    
    属性:
        version: 目录版本
        items: 目录项列表
    """
    version: str
    items: list[CatalogItem] = field(default_factory=list)
    
    def get_count(self) -> int:
        """获取目录项数量。"""
        return len(self.items)
    
    def get_by_id(self, item_id: str) -> Optional[CatalogItem]:
        """根据 ID 获取目录项。"""
        for item in self.items:
            if item.id == item_id:
                return item
        return None


# =============================================================================
# 目录管理器
# =============================================================================

class CatalogManager:
    """
    目录管理器。
    
    负责加载、搜索和筛选目录内容。
    
    使用示例:
        manager = CatalogManager()
        catalog = manager.load()
        
        # 搜索
        results = manager.search("database")
        
        # 按标签筛选
        official = manager.filter_by_tag("official")
    """
    
    def __init__(self, catalog_path: Optional[Path] = None):
        """
        初始化目录管理器。
        
        参数:
            catalog_path: catalog.json 文件路径，默认为包目录下的文件
        """
        if catalog_path is None:
            catalog_path = Path(__file__).parent.parent / "catalog.json"
        
        self.catalog_path = catalog_path
        self._catalog: Optional[Catalog] = None
        
        logger.debug(f"初始化目录管理器，文件路径: {catalog_path}")
    
    def load(self) -> Catalog:
        """
        加载目录文件。
        
        返回:
            Catalog 实例
        """
        if not self.catalog_path.exists():
            logger.warning(f"目录文件不存在: {self.catalog_path}")
            return Catalog(version="1.0.0", items=[])
        
        try:
            with open(self.catalog_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            items = []
            for item_data in data.get("items", []):
                # 解析安装信息
                install_data = item_data.get("install")
                install = None
                if install_data:
                    install = InstallInfo(
                        command=install_data.get("command", ""),
                        notes=install_data.get("notes", "")
                    )
                
                # 创建目录项
                item = CatalogItem(
                    id=item_data.get("id", ""),
                    type=item_data.get("type", "mcp"),
                    name=item_data.get("name", ""),
                    description=item_data.get("description", ""),
                    tags=item_data.get("tags", []),
                    homepage=item_data.get("homepage", ""),
                    install=install
                )
                items.append(item)
            
            self._catalog = Catalog(
                version=data.get("version", "1.0.0"),
                items=items
            )
            
            logger.info(f"已加载目录，共 {len(items)} 个项目")
            return self._catalog
            
        except json.JSONDecodeError as e:
            logger.error(f"目录文件 JSON 格式错误: {e}")
            return Catalog(version="1.0.0", items=[])
        except Exception as e:
            logger.error(f"加载目录文件失败: {e}")
            return Catalog(version="1.0.0", items=[])
    
    def get_catalog(self) -> Catalog:
        """
        获取目录。
        
        如果尚未加载，会自动加载。
        
        返回:
            Catalog 实例
        """
        if self._catalog is None:
            return self.load()
        return self._catalog
    
    def reload(self) -> Catalog:
        """
        重新加载目录。
        
        返回:
            Catalog 实例
        """
        self._catalog = None
        return self.load()
    
    # -------------------------------------------------------------------------
    # 搜索和筛选
    # -------------------------------------------------------------------------
    
    def search(self, query: str) -> list[CatalogItem]:
        """
        搜索目录项。
        
        参数:
            query: 搜索关键词
        
        返回:
            匹配的目录项列表
        """
        if not query:
            return self.get_catalog().items
        
        catalog = self.get_catalog()
        results = []
        
        for item in catalog.items:
            if item.matches_search(query):
                results.append(item)
                if len(results) >= MAX_SEARCH_RESULTS:
                    break
        
        logger.debug(f"搜索 '{query}' 返回 {len(results)} 个结果")
        return results
    
    def filter_by_type(self, item_type: str) -> list[CatalogItem]:
        """
        按类型筛选。
        
        参数:
            item_type: 项目类型（mcp, plugin-marketplace, plugin）
        
        返回:
            匹配的目录项列表
        """
        catalog = self.get_catalog()
        return [item for item in catalog.items if item.type == item_type]
    
    def filter_by_tag(self, tag: str) -> list[CatalogItem]:
        """
        按标签筛选。
        
        参数:
            tag: 标签名称
        
        返回:
            匹配的目录项列表
        """
        catalog = self.get_catalog()
        return [item for item in catalog.items if item.has_tag(tag)]
    
    def filter_by_tags(self, tags: list[str], match_all: bool = False) -> list[CatalogItem]:
        """
        按多个标签筛选。
        
        参数:
            tags: 标签列表
            match_all: True 表示必须匹配所有标签，False 表示匹配任一标签
        
        返回:
            匹配的目录项列表
        """
        if not tags:
            return self.get_catalog().items
        
        catalog = self.get_catalog()
        results = []
        
        for item in catalog.items:
            if match_all:
                # 必须匹配所有标签
                if all(item.has_tag(tag) for tag in tags):
                    results.append(item)
            else:
                # 匹配任一标签
                if any(item.has_tag(tag) for tag in tags):
                    results.append(item)
        
        return results
    
    # -------------------------------------------------------------------------
    # 标签管理
    # -------------------------------------------------------------------------
    
    def get_all_tags(self) -> list[str]:
        """
        获取所有唯一标签。
        
        返回:
            排序后的标签列表
        """
        catalog = self.get_catalog()
        tags = set()
        
        for item in catalog.items:
            tags.update(item.tags)
        
        return sorted(tags)
    
    def get_tag_counts(self) -> dict[str, int]:
        """
        获取每个标签的项目数量。
        
        返回:
            标签到数量的映射字典
        """
        catalog = self.get_catalog()
        counts: dict[str, int] = {}
        
        for item in catalog.items:
            for tag in item.tags:
                counts[tag] = counts.get(tag, 0) + 1
        
        return counts
    
    def get_default_tags(self) -> list[str]:
        """
        获取默认显示的标签列表。
        
        返回:
            标签列表
        """
        all_tags = self.get_all_tags()
        return [tag for tag in DEFAULT_CATALOG_TAGS if tag == "all" or tag in all_tags]


# =============================================================================
# 便捷函数
# =============================================================================

def get_catalog_manager(catalog_path: Optional[Path] = None) -> CatalogManager:
    """
    获取目录管理器实例。
    
    参数:
        catalog_path: catalog.json 文件路径
    
    返回:
        CatalogManager 实例
    """
    return CatalogManager(catalog_path)
