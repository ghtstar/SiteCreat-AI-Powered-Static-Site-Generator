"""engine/content/blog_manager.py — blog完整manage V1.4

BlogManager — 文章generate + 系列/category/标签manage + review workflow + 发布日历
"""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Optional

from ..core.utils import dump_yaml, load_yaml
from .content_manager import ContentManager


class BlogManager:
    """blogmanage器"""

    def __init__(self, site_name: str):
        self.cm = ContentManager(site_name)
        self.site_name = site_name

    # ----------------------------------------
    # 文章generate
    # ----------------------------------------

    def generate(
        self,
        title: str,
        topic: str,
        keywords: list[str] | None = None,
        tone: str = "professional",
        length: str = "medium",
        ai_generate: bool = False,
    ) -> dict:
        """generateblog文章"""
        data = {
            "id": self.cm._gen_id("blog"),
            "slug": self._slugify(title),
            "title": title,
            "topic": topic,
            "keywords": keywords or [],
            "tone": tone,
            "length": length,
            "status": "draft",
            "excerpt": "",
            "body": "",
            "tags": [],
            "category": "",
            "cover_image": "",
            "reading_time": 0,
            "toc": [],
            "references": [],
        }

        if ai_generate:
            # AI generatecontent(placeholder)
            data["body"] = f"# {title}\n\n(AI generate的contentplaceholder — theme: {topic})"
            data["excerpt"] = f"关于 {topic} 的professionalanalyze. "
            data["reading_time"] = 5
        else:
            data["body"] = f"# {title}\n\n请此处编辑content. "
            data["reading_time"] = 1

        return self.cm.create("blog", data)

    def import_markdown(self, file_path: str) -> dict:
        """从 Markdown importblog"""
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        text = path.read_text(encoding="utf-8")
        # 简单parse: 第一行title
        lines = text.split("\n")
        title = lines[0].lstrip("# ").strip() if lines else path.stem
        body = text

        data = {
            "id": self.cm._gen_id("blog"),
            "slug": path.stem,
            "title": title,
            "body": body,
            "status": "draft",
            "tags": [],
            "excerpt": "",
            "reading_time": max(1, len(text.split()) // 200),
        }
        return self.cm.create("blog", data)

    # ----------------------------------------
    # 系列manage
    # ----------------------------------------

    def create_series(self, name: str, slug: str | None = None) -> dict:
        """createblog系列"""
        slug = slug or self._slugify(name)
        return self.cm.create_series(name, slug)

    def add_to_series(self, series_slug: str, post_id: str) -> dict:
        return self.cm.add_to_series(series_slug, post_id)

    def list_series(self) -> dict:
        """listall系列"""
        series_path = self.cm.content_dir / "series.yaml"
        return load_yaml(series_path) or {}

    # ----------------------------------------
    # category/标签
    # ----------------------------------------

    def add_category(self, name: str) -> dict:
        return self.cm.add_category("blog", name)

    def list_categories(self) -> list:
        return self.cm.list_categories("blog")

    def tag_stats(self) -> dict:
        """标签statistics"""
        stats = self.cm.stats("blog")
        return {"top_tags": stats.get("top_tags", [])}

    def merge_tags(self, from_tag: str, to_tag: str) -> dict:
        return self.cm.merge_tags(from_tag, to_tag)

    # ----------------------------------------
    # review/发布
    # ----------------------------------------

    def submit_review(self, post_id: str) -> dict:
        return self.cm.submit_review("blog", post_id)

    def approve(self, post_id: str) -> dict:
        return self.cm.approve("blog", post_id)

    def reject(self, post_id: str, reason: str) -> dict:
        return self.cm.reject("blog", post_id, reason)

    def publish(self, post_id: str) -> dict:
        return self.cm.publish("blog", post_id)

    def unpublish(self, post_id: str) -> dict:
        return self.cm.unpublish("blog", post_id)

    def review_queue(self) -> list:
        return [i for i in self.cm.review_queue() if i.get("type") == "blog"]

    # ----------------------------------------
    # 发布日历
    # ----------------------------------------

    def calendar(self, month: str | None = None) -> dict:
        """发布日历"""
        result = self.cm.list("blog", filter_expr="status==published", page_size=10000)
        items = result["items"]

        if month:
            items = [i for i in items if i.get("published_at", "").startswith(month)]

        # 日期组
        by_date = {}
        for item in items:
            date = item.get("published_at", "")[:10]
            by_date.setdefault(date, []).append({
                "id": item.get("id"),
                "title": item.get("title"),
                "slug": item.get("slug"),
            })

        return {
            "month": month or "all",
            "total": len(items),
            "calendar": by_date,
        }

    def schedule(self, post_id: str, publish_date: str) -> dict:
        """安排发布"""
        return self.cm.update("blog", post_id, {
            "status": "scheduled",
            "scheduled_at": publish_date,
        })

    # ----------------------------------------
    # list/search
    # ----------------------------------------

    def list(
        self,
        filter_expr: str | None = None,
        sort_by: str = "-published_at",
        page: int = 1,
        page_size: int = 20,
    ) -> dict:
        return self.cm.list("blog", filter_expr, sort_by, page, page_size)

    def search(self, query: str, page: int = 1, page_size: int = 20) -> dict:
        """searchblog"""
        return self.cm.list("blog", filter_expr=f"title~={query}", page=page, page_size=page_size)

    # ----------------------------------------
    # helper
    # ----------------------------------------

    def _slugify(self, text: str) -> str:
        """generate slug"""
        import re
        slug = re.sub(r"[^\w\s-]", "", text.lower())
        slug = re.sub(r"[\s_]+", "-", slug).strip("-")
        return slug or "untitled"
