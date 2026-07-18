"""engine/migrate/migration_manager.py — 迁移manage器

MigrationManager — 从他 SSG/source码迁移本system
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from ..core.utils import dump_yaml, ensure_dir, site_path
from ..crawl.source_scanner import SourceScanner


class MigrationManager:
    """迁移manage器"""

    # support的sourcesystem
    SUPPORTED_SOURCES = ["wordpress", "jekyll", "hugo", "gatsby", "nextjs", "hexo", "custom", "html"]

    def __init__(self, site_name: str):
        self.site_name = site_name
        self.site_dir = site_path(site_name)
        self.migration_log = ensure_dir(self.site_dir / ".sitecreat" / "migrations")

    # ----------------------------------------
    # 迁移
    # ----------------------------------------

    def migrate(
        self,
        source_path: str,
        source_type: str = "custom",
        dry_run: bool = False,
        map_content_types: bool = True,
    ) -> dict:
        """执行迁移"""
        if source_type not in self.SUPPORTED_SOURCES:
            return {"error": f"notsupport的sourcesystem: {source_type}"}

        result = {
            "source_path": source_path,
            "source_type": source_type,
            "dry_run": dry_run,
            "started_at": datetime.now().isoformat(timespec="seconds"),
            "stats": {},
            "items": [],
        }

        # scansource码
        scanner = SourceScanner(source_path)
        scan_result = scanner.scan()

        result["stats"]["scanned"] = scan_result["summary"]

        # according tosourcetype转换
        if source_type == "wordpress":
            converted = self._from_wordpress(scan_result, dry_run)
        elif source_type == "jekyll":
            converted = self._from_jekyll(scan_result, dry_run)
        elif source_type == "hugo":
            converted = self._from_hugo(scan_result, dry_run)
        elif source_type == "gatsby" or source_type == "nextjs":
            converted = self._from_react(scan_result, dry_run)
        elif source_type == "hexo":
            converted = self._from_hexo(scan_result, dry_run)
        else:
            converted = self._from_custom(scan_result, dry_run)

        result["items"] = converted["items"]
        result["stats"]["converted"] = converted["stats"]
        result["status"] = "completed"
        result["completed_at"] = datetime.now().isoformat(timespec="seconds")

        # 记录log
        if not dry_run:
            self._log_migration(result)

        return result

    # ----------------------------------------
    # sourcesystem转换
    # ----------------------------------------

    def _from_wordpress(self, scan_result: dict, dry_run: bool) -> dict:
        """从 WordPress 迁移"""
        items = []
        # WordPress export通常 XML, 这里simplifyprocess
        for page in scan_result["pages"]:
            content_type = self._guess_content_type(page["path"])
            item = {
                "source": page["path"],
                "content_type": content_type,
                "title": page.get("title", ""),
                "slug": Path(page["path"]).stem,
                "body": "",  # 实际需要parse HTML
                "status": "migrated",
            }
            if not dry_run:
                self._save_content(content_type, item)
            items.append(item)

        return {"items": items, "stats": {"total": len(items)}}

    def _from_jekyll(self, scan_result: dict, dry_run: bool) -> dict:
        """从 Jekyll 迁移"""
        items = []
        # Jekyll use Markdown + frontmatter
        for md in scan_result["content"]:
            frontmatter = md.get("frontmatter", {})
            content_type = self._guess_content_type(md["path"])

            item = {
                "source": md["path"],
                "content_type": content_type,
                "title": frontmatter.get("title", md.get("title", "")),
                "slug": frontmatter.get("slug", Path(md["path"]).stem),
                "body": md.get("content", ""),
                "tags": frontmatter.get("tags", []),
                "category": frontmatter.get("category", ""),
                "date": frontmatter.get("date", ""),
                "status": "migrated",
            }
            if not dry_run:
                self._save_content(content_type, item)
            items.append(item)

        return {"items": items, "stats": {"total": len(items)}}

    def _from_hugo(self, scan_result: dict, dry_run: bool) -> dict:
        """从 Hugo 迁移"""
        return self._from_jekyll(scan_result, dry_run)  # 似结构

    def _from_react(self, scan_result: dict, dry_run: bool) -> dict:
        """从 Gatsby/Next.js 迁移"""
        items = []
        # React 项目通常有 Markdown contentfile
        for md in scan_result["content"]:
            content_type = self._guess_content_type(md["path"])
            item = {
                "source": md["path"],
                "content_type": content_type,
                "title": md.get("title", ""),
                "body": md.get("content", ""),
                "status": "migrated",
            }
            if not dry_run:
                self._save_content(content_type, item)
            items.append(item)

        # pagealso需要迁移
        for page in scan_result["pages"]:
            content_type = "page"
            item = {
                "source": page["path"],
                "content_type": content_type,
                "title": page.get("title", ""),
                "status": "migrated",
            }
            if not dry_run:
                self._save_content(content_type, item)
            items.append(item)

        return {"items": items, "stats": {"total": len(items)}}

    def _from_hexo(self, scan_result: dict, dry_run: bool) -> dict:
        """从 Hexo 迁移"""
        return self._from_jekyll(scan_result, dry_run)

    def _from_custom(self, scan_result: dict, dry_run: bool) -> dict:
        """从自定义/HTML 迁移"""
        items = []
        for page in scan_result["pages"]:
            content_type = self._guess_content_type(page["path"])
            item = {
                "source": page["path"],
                "content_type": content_type,
                "title": page.get("title", ""),
                "slug": Path(page["path"]).stem,
                "description": page.get("description", ""),
                "body": "",  # 实际需要parse
                "status": "migrated",
            }
            if not dry_run:
                self._save_content(content_type, item)
            items.append(item)

        return {"items": items, "stats": {"total": len(items)}}

    # ----------------------------------------
    # URL 重定向
    # ----------------------------------------

    def generate_redirects(self, url_mapping: dict[str, str]) -> dict:
        """generate URL 重定向configuration"""
        redirects = []
        for old_url, new_url in url_mapping.items():
            redirects.append({
                "from": old_url,
 "to": new_url,
                "type": 301,
            })

        # save
        redirects_path = self.site_dir / "config" / "redirects.yaml"
        dump_yaml({"redirects": redirects}, redirects_path)

        return {
            "total": len(redirects),
            "path": str(redirects_path),
        }

    def validate_redirects(self) -> dict:
        """validate重定向configuration"""
        redirects_path = self.site_dir / "config" / "redirects.yaml"
        if not redirects_path.exists():
            return {"valid": True, "count": 0}

        from ..core.utils import load_yaml
        data = load_yaml(redirects_path) or {}
        redirects = data.get("redirects", [])

        issues = []
        for r in redirects:
            if not r.get("from") or not r.get("to"):
                issues.append(f"效重定向: {r}")
            if r.get("from") == r.get("to"):
                issues.append(f"loop重定向: {r['from']}")

        return {
            "valid": len(issues) == 0,
            "count": len(redirects),
            "issues": issues,
        }

    # ----------------------------------------
    # helper
    # ----------------------------------------

    def _guess_content_type(self, path: str) -> str:
        """according topath猜测contenttype"""
        path_lower = path.lower()
        if "blog" in path_lower or "post" in path_lower or "article" in path_lower:
            return "blog"
        if "product" in path_lower:
            return "product"
        if "solution" in path_lower:
            return "solution"
        if "news" in path_lower:
            return "news"
        return "page"

    def _save_content(self, content_type: str, item: dict) -> None:
        """savecontent"""
        from ..content.content_manager import ContentManager
        cm = ContentManager(self.site_name)
        try:
            cm.create(content_type, item)
        except FileExistsError:
            pass  # exists则skip

    def _log_migration(self, result: dict) -> None:
        """记录迁移log"""
        from ..core.utils import dump_json
        log_id = datetime.now().strftime("%Y%m%d%H%M%S")
        dump_json(result, self.migration_log / f"migration_{log_id}.json")

    def list_migrations(self) -> list[dict]:
        """list迁移history"""
        from ..core.utils import load_json
        migrations = []
        for f in sorted(self.migration_log.glob("migration_*.json"), reverse=True):
            migrations.append(load_json(f))
        return migrations
