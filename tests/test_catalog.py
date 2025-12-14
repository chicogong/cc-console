"""
测试目录管理模块
"""
import json
import tempfile
from pathlib import Path
import pytest
from cc_console.catalog import CatalogManager, CatalogItem, InstallInfo


class TestCatalogManager:
    """测试 CatalogManager 类。"""

    @pytest.fixture
    def sample_catalog_file(self):
        """创建示例目录文件。"""
        catalog_data = {
            "version": "1.0",
            "items": [
                {
                    "id": "filesystem",
                    "type": "mcp",
                    "name": "Filesystem",
                    "description": "File system access",
                    "tags": ["official", "file"],
                    "homepage": "https://example.com/filesystem",
                    "install": {
                        "command": "claude mcp add filesystem -- npx -y @test/filesystem",
                        "notes": "Test install"
                    }
                },
                {
                    "id": "database",
                    "type": "mcp",
                    "name": "Database",
                    "description": "Database operations",
                    "tags": ["database", "sql"],
                    "homepage": "https://example.com/db",
                    "install": {
                        "command": "claude mcp add database -- npx -y @test/database"
                    }
                }
            ]
        }

        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(catalog_data, f)
            temp_path = Path(f.name)

        yield temp_path

        # 清理
        temp_path.unlink()

    def test_load_catalog(self, sample_catalog_file):
        """测试加载目录。"""
        manager = CatalogManager(catalog_path=sample_catalog_file)
        catalog = manager.get_catalog()

        assert catalog is not None
        assert len(catalog.items) == 2
        assert catalog.items[0].name == "Filesystem"
        assert catalog.items[1].name == "Database"

    def test_search_by_name(self, sample_catalog_file):
        """测试按名称搜索。"""
        manager = CatalogManager(catalog_path=sample_catalog_file)
        results = manager.search("filesystem")

        assert len(results) == 1
        assert results[0].name == "Filesystem"

    def test_search_by_description(self, sample_catalog_file):
        """测试按描述搜索。"""
        manager = CatalogManager(catalog_path=sample_catalog_file)
        results = manager.search("operations")

        assert len(results) == 1
        assert results[0].name == "Database"

    def test_search_case_insensitive(self, sample_catalog_file):
        """测试搜索不区分大小写。"""
        manager = CatalogManager(catalog_path=sample_catalog_file)
        results = manager.search("FILESYSTEM")

        assert len(results) == 1
        assert results[0].name == "Filesystem"

    def test_filter_by_tag(self, sample_catalog_file):
        """测试按标签筛选。"""
        manager = CatalogManager(catalog_path=sample_catalog_file)
        results = manager.filter_by_tag("official")

        assert len(results) == 1
        assert results[0].name == "Filesystem"

    def test_filter_by_multiple_tags(self, sample_catalog_file):
        """测试按多个标签筛选。"""
        manager = CatalogManager(catalog_path=sample_catalog_file)
        results = manager.filter_by_tags(["database", "sql"])

        assert len(results) == 1
        assert results[0].name == "Database"

    def test_get_all_tags(self, sample_catalog_file):
        """测试获取所有标签。"""
        manager = CatalogManager(catalog_path=sample_catalog_file)
        tags = manager.get_all_tags()

        assert "official" in tags
        assert "file" in tags
        assert "database" in tags
        assert "sql" in tags
        assert len(tags) == 4

    def test_search_with_limit(self, sample_catalog_file):
        """测试搜索结果限制。"""
        manager = CatalogManager(catalog_path=sample_catalog_file)
        # 搜索空字符串会返回所有结果
        results = manager.search("", max_results=1)

        assert len(results) == 1

    def test_empty_catalog(self):
        """测试空目录。"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump({"version": "1.0", "items": []}, f)
            temp_path = Path(f.name)

        try:
            manager = CatalogManager(catalog_path=temp_path)
            catalog = manager.get_catalog()

            assert catalog is not None
            assert len(catalog.items) == 0
        finally:
            temp_path.unlink()

    def test_catalog_not_found(self):
        """测试目录文件不存在。"""
        manager = CatalogManager(catalog_path=Path("/nonexistent/catalog.json"))
        catalog = manager.get_catalog()

        # 应该返回 None 或空目录，而不是抛出异常
        assert catalog is None or len(catalog.items) == 0
