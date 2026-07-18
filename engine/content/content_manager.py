"""engine/content/content_manager.py — Content Management CRUD

Solution V1.4: ContentManager
- product/blog/solution/news CRUD
- search/filter/sort/
- tag/category management
- series post management
- review workflow
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Optional

import yaml

from ..core.utils import dump_yaml, ensure_dir, load_yaml, site_path


# Content types
CONTENT_TYPES = ["product", "blog", "solution", "news", "page"]

# Base fields for each type
BASE_FIELDS = {
    "id": str,
    "slug": str,
    "title": str,
    "description": str,
    "body": str,
    "tags": list,
    "category": str,
    "status": str,  # draft/pending/published/archived
    "featured": bool,
    "order": int,
    "created_at": str,
    "updated_at": str,
    "published_at": str,
    "author": str,
    "source_url": str,
}

# Type-specific fields
TYPE_FIELDS = {
    "product": {
        "sku": str,
        "price": float,
        "currency": str,
        "specs": dict,
        "images": list,
        "datasheet_url": str,
        "categories": list,
        "related_products": list,
        "applications": list,
        "features": list,
    },
    "blog": {
        "excerpt": str,
        "cover_image": str,
        "series": str,
        "series_order": int,
        "reading_time": int,
        "toc": list,
        "references": list,
    },
    "solution": {
        "industry": str,
        "use_case": str,
        "benefits": list,
        "case_studies": list,
        "related_solutions": list,
    },
    "news": {
        "date": str,
        "location": str,
        "press_contact": str,
        "media_urls": list,
    },
    "page": {
        "template": str,
        "parent": str,
        "nav_title": str,
        "nav_order": int,
        "show_in_nav": bool,
    },
}


class ContentManager:
    """Content manager — CRUD + search + tags/categories + review"""

    def __init__(self, site_name: str):
        self.site_name = site_name
        self.site_dir = site_path(site_name)
        if not self.site_dir.exists():
            raise FileNotFoundError(f"Site not found: {self.site_dir}")
        self.content_dir = ensure_dir(self.site_dir / "content")

    # ----------------------------------------
    # Path helpers
    # ----------------------------------------

    def _type_dir(self, content_type: str) -> Path:
        if content_type not in CONTENT_TYPES:
            raise ValueError(f"Unknown content type: {content_type}")
        # blog and news are already plural, others add 's'
        dir_name = content_type if content_type.endswith("s") else content_type + "s"
        return ensure_dir(self.content_dir / dir_name)

    def _item_path(self, content_type: str, item_id: str) -> Path:
        return self._type_dir(content_type) / f"{item_id}.yaml"

    # ----------------------------------------
    # Create
    # ----------------------------------------

    def create(self, content_type: str, data: dict, ai_fill: bool = False) -> dict:
        """Create content"""
        # Generate ID
        item_id = data.get("id") or data.get("slug") or self._gen_id(content_type)
        data["id"] = item_id
        data["slug"] = data.get("slug", item_id)
        data["status"] = data.get("status", "draft")
        data["created_at"] = datetime.now().isoformat(timespec="seconds")
        data["updated_at"] = data["created_at"]

        # Validate
        self._validate(content_type, data)

        path = self._item_path(content_type, item_id)
        if path.exists():
            raise FileExistsError(f"Content already exists: {content_type}/{item_id}")

        dump_yaml(data, path)
        return {"id": item_id, "type": content_type, "path": str(path), "status": "created"}

    # ----------------------------------------
    # Read
    # ----------------------------------------

    def get(self, content_type: str, item_id: str) -> Optional[dict]:
        """Get single content item"""
        path = self._item_path(content_type, item_id)
        if not path.exists():
            return None
        return load_yaml(path)

    def list(
        self,
        content_type: str,
        filter_expr: str | None = None,
        sort_by: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> dict:
        """List content (with filter/sort)"""
        type_dir = self._type_dir(content_type)
        items = []
        for f in sorted(type_dir.glob("*.yaml")):
            item = load_yaml(f)
            if item:
                items.append(item)

        # Filter
        if filter_expr:
            items = self._apply_filter(items, filter_expr)

        # Sort
        if sort_by:
            reverse = sort_by.startswith("-")
            key = sort_by.lstrip("-")
            items.sort(key=lambda x: x.get(key, ""), reverse=reverse)

        total = len(items)
        start = (page - 1) * page_size
        end = start + page_size
        return {
            "type": content_type,
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": (total + page_size - 1) // page_size,
            "items": items[start:end],
        }

    # ----------------------------------------
    # Update
    # ----------------------------------------

    def update(self, content_type: str, item_id: str, updates: dict) -> dict:
        """Update content"""
        item = self.get(content_type, item_id)
        if not item:
            raise FileNotFoundError(f"Content not found: {content_type}/{item_id}")

        item.update(updates)
        item["updated_at"] = datetime.now().isoformat(timespec="seconds")
        self._validate(content_type, item)

        path = self._item_path(content_type, item_id)
        dump_yaml(item, path)
        return {"id": item_id, "type": content_type, "status": "updated"}

    def batch_update(
        self, content_type: str, filter_expr: str, field: str, value: Any
    ) -> dict:
        """Batch update"""
        result = self.list(content_type, filter_expr=filter_expr, page_size=10000)
        updated = 0
        for item in result["items"]:
            item_id = item.get("id")
            self.update(content_type, item_id, {field: value})
            updated += 1
        return {"updated": updated, "type": content_type}

    # ----------------------------------------
    # Delete
    # ----------------------------------------

    def archive(self, content_type: str, item_id: str) -> dict:
        """Archive (soft delete)"""
        return self.update(content_type, item_id, {"status": "archived"})

    def delete(self, content_type: str, item_id: str, force: bool = False) -> dict:
        """Hard delete"""
        path = self._item_path(content_type, item_id)
        if not path.exists():
            raise FileNotFoundError(f"Content not found: {content_type}/{item_id}")
        path.unlink()
        return {"id": item_id, "type": content_type, "status": "deleted"}

    # ----------------------------------------
    # Publish/Review
    # ----------------------------------------

    def submit_review(self, content_type: str, item_id: str) -> dict:
        return self.update(content_type, item_id, {"status": "pending"})

    def approve(self, content_type: str, item_id: str) -> dict:
        return self.update(content_type, item_id, {"status": "published", "published_at": datetime.now().isoformat(timespec="seconds")})

    def reject(self, content_type: str, item_id: str, reason: str) -> dict:
        item = self.get(content_type, item_id)
        if item:
            item["status"] = "draft"
            item["reject_reason"] = reason
            self.update(content_type, item_id, item)
        return {"id": item_id, "status": "rejected", "reason": reason}

    def publish(self, content_type: str, item_id: str) -> dict:
        return self.update(content_type, item_id, {"status": "published", "published_at": datetime.now().isoformat(timespec="seconds")})

    def unpublish(self, content_type: str, item_id: str) -> dict:
        return self.update(content_type, item_id, {"status": "draft"})

    def review_queue(self) -> list:
        """Review queue"""
        queue = []
        for ct in CONTENT_TYPES:
            result = self.list(ct, filter_expr="status==pending", page_size=1000)
            for item in result["items"]:
                queue.append({"type": ct, **item})
        return queue

    # ----------------------------------------
    # Tags/Categories
    # ----------------------------------------

    def add_category(self, content_type: str, name: str) -> dict:
        """Add category"""
        cat_path = self.content_dir / "categories.yaml"
        cats = load_yaml(cat_path) or {}
        ct_cats = cats.setdefault(content_type, [])
        if name not in ct_cats:
            ct_cats.append(name)
            dump_yaml(cats, cat_path)
        return {"type": content_type, "category": name, "status": "added"}

    def list_categories(self, content_type: str) -> list:
        cat_path = self.content_dir / "categories.yaml"
        cats = load_yaml(cat_path) or {}
        return cats.get(content_type, [])

    def merge_tags(self, from_tag: str, to_tag: str) -> dict:
        """Merge tags"""
        merged = 0
        for ct in CONTENT_TYPES:
            result = self.list(ct, page_size=10000)
            for item in result["items"]:
                tags = item.get("tags", [])
                if from_tag in tags:
                    tags = [to_tag if t == from_tag else t for t in tags]
                    self.update(ct, item["id"], {"tags": tags})
                    merged += 1
        return {"from": from_tag, "to": to_tag, "merged": merged}

    # ----------------------------------------
    # Series Posts
    # ----------------------------------------

    def create_series(self, name: str, slug: str) -> dict:
        """Create series"""
        series_path = self.content_dir / "series.yaml"
        series = load_yaml(series_path) or {}
        series[slug] = {"name": name, "posts": []}
        dump_yaml(series, series_path)
        return {"slug": slug, "name": name, "status": "created"}

    def add_to_series(self, series_slug: str, post_id: str) -> dict:
        """Add to series"""
        series_path = self.content_dir / "series.yaml"
        series = load_yaml(series_path) or {}
        if series_slug not in series:
            raise KeyError(f"Series not found: {series_slug}")
        posts = series[series_slug].setdefault("posts", [])
        if post_id not in posts:
            posts.append(post_id)
            dump_yaml(series, series_path)
        # Update blog post's series field
        self.update("blog", post_id, {"series": series_slug, "series_order": len(posts)})
        return {"series": series_slug, "post": post_id, "status": "added"}

    # ----------------------------------------
    # Statistics
    # ----------------------------------------

    def stats(self, content_type: str) -> dict:
        """Content statistics"""
        result = self.list(content_type, page_size=10000)
        items = result["items"]
        by_status = {}
        by_category = {}
        all_tags = {}
        for item in items:
            s = item.get("status", "unknown")
            by_status[s] = by_status.get(s, 0) + 1
            c = item.get("category", "uncategorized")
            by_category[c] = by_category.get(c, 0) + 1
            for t in item.get("tags", []):
                all_tags[t] = all_tags.get(t, 0) + 1
        return {
            "type": content_type,
            "total": len(items),
            "by_status": by_status,
            "by_category": by_category,
            "top_tags": sorted(all_tags.items(), key=lambda x: -x[1])[:10],
        }

    # ----------------------------------------
    # Import/Export
    # ----------------------------------------

    def export(self, content_type: str, fmt: str = "json") -> str:
        """Export"""
        import json
        result = self.list(content_type, page_size=10000)
        if fmt == "json":
            return json.dumps(result["items"], indent=2, ensure_ascii=False)
        if fmt == "yaml":
            return yaml.dump(result["items"], allow_unicode=True, default_flow_style=False)
        if fmt == "csv":
            import csv
            import io
            output = io.StringIO()
            if result["items"]:
                writer = csv.DictWriter(output, fieldnames=result["items"][0].keys())
                writer.writeheader()
                writer.writerows(result["items"])
            return output.getvalue()
        return ""

    def import_items(self, content_type: str, items: list, dry_run: bool = False) -> dict:
        """Batch import"""
        imported = 0
        skipped = 0
        for item in items:
            try:
                if dry_run:
                    imported += 1
                else:
                    self.create(content_type, item)
                    imported += 1
            except (FileExistsError, ValueError):
                skipped += 1
        return {"imported": imported, "skipped": skipped, "dry_run": dry_run}

    # ----------------------------------------
    # Helpers
    # ----------------------------------------

    def _gen_id(self, content_type: str) -> str:
        """Generate unique ID"""
        import uuid
        return f"{content_type}-{uuid.uuid4().hex[:8]}"

    def _validate(self, content_type: str, data: dict) -> None:
        """Validate content fields"""
        required = ["title", "slug"]
        for field in required:
            if not data.get(field):
                raise ValueError(f"Missing required field: {field}")

    def _apply_filter(self, items: list, expr: str) -> list:
        """Simple filter expression: field==value / field!=value / field~=value"""
        if "==" in expr:
            field, value = expr.split("==", 1)
            return [i for i in items if str(i.get(field.strip(), "")) == value.strip()]
        if "!=" in expr:
            field, value = expr.split("!=", 1)
            return [i for i in items if str(i.get(field.strip(), "")) != value.strip()]
        if "~=" in expr:
            field, value = expr.split("~=", 1)
            return [i for i in items if value.strip().lower() in str(i.get(field.strip(), "")).lower()]
        return items
