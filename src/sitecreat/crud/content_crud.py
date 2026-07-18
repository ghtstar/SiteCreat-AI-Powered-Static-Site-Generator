"""content CRUD manage器

provide blog/products/solutions/news 的增删改查operation. 
"""

import os
import re
import yaml
from datetime import datetime
from typing import Optional

from ..models.content_model import (
    CONTENT_TYPES, TYPE_TO_DIR, DIR_TO_TYPE,
    ContentModel, ProductContent, BlogContent, SolutionContent, NewsContent,
)


class ContentCRUD:
    """content CRUD manage器"""

    def __init__(self, site_dir: str):
        self.site_dir = site_dir
        self.content_dir = os.path.join(site_dir, "content")

    def list(self, content_type: str = None, status: str = None,
             category: str = None, tag: str = None) -> list:
        """listcontent"""
        results = []

        if content_type:
            dir_name = TYPE_TO_DIR.get(content_type, content_type + "s")
            dirs = [dir_name]
        else:
            dirs = os.listdir(self.content_dir) if os.path.isdir(self.content_dir) else []

        for dirname in dirs:
            dir_path = os.path.join(self.content_dir, dirname)
            if not os.path.isdir(dir_path):
                continue

            ctype = DIR_TO_TYPE.get(dirname, dirname.rstrip("s"))

            for filename in sorted(os.listdir(dir_path)):
                if not filename.endswith((".yaml", ".yml")):
                    continue

                filepath = os.path.join(dir_path, filename)
                with open(filepath, "r", encoding="utf-8") as f:
                    data = yaml.safe_load(f) or {}

                # filter
                if status and data.get("status") != status:
                    continue
                if category and data.get("category") != category:
                    continue
                if tag and tag not in data.get("tags", []):
                    continue

                data["_type"] = ctype
                data["_filepath"] = filepath
                results.append(data)

        return results

    def get(self, content_type: str, content_id: str) -> Optional[dict]:
        """get单content"""
        filepath = self._get_filepath(content_type, content_id)
        if not filepath or not os.path.exists(filepath):
            return None

        with open(filepath, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
        data["_type"] = content_type
        data["_filepath"] = filepath
        return data

    def add(self, content_type: str, data: dict) -> dict:
        """addcontent"""
        # generate ID 和 slug
        content_id = data.get("id", "")
        if not content_id:
            title = data.get("title", "")
            content_id = self._slugify(title) if title else f"new-{datetime.now().strftime('%Y%m%d%H%M%S')}"
            data["id"] = content_id

        if not data.get("slug"):
            data["slug"] = content_id

        # settingsdefault值
        now = datetime.now().strftime("%Y-%m-%d")
        data.setdefault("status", "draft")
        data.setdefault("category", "general")
        data.setdefault("tags", [])
        data.setdefault("published_date", now)
        data.setdefault("updated_date", now)
        data.setdefault("related_items", [])
        data.setdefault("metadata", {})

        # checkexists
        filepath = self._get_filepath(content_type, content_id)
        if filepath and os.path.exists(filepath):
            raise FileExistsError(f"contentexists: {content_type}/{content_id}")

        # save
        self._save(content_type, content_id, data)

        return {
            "type": content_type,
            "id": content_id,
            "filepath": self._get_filepath(content_type, content_id),
            "status": "created",
        }

    def edit(self, content_type: str, content_id: str, updates: dict) -> dict:
        """编辑content"""
        filepath = self._get_filepath(content_type, content_id)
        if not filepath or not os.path.exists(filepath):
            raise FileNotFoundError(f"Content not found: {content_type}/{content_id}")

        with open(filepath, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}

        # update字段
        data.update(updates)
        data["updated_date"] = datetime.now().strftime("%Y-%m-%d")

        self._save(content_type, content_id, data)

        return {
            "type": content_type,
            "id": content_id,
            "filepath": filepath,
            "status": "updated",
        }

    def delete(self, content_type: str, content_id: str, force: bool = False) -> dict:
        """deletecontent"""
        filepath = self._get_filepath(content_type, content_id)
        if not filepath or not os.path.exists(filepath):
            raise FileNotFoundError(f"Content not found: {content_type}/{content_id}")

        # readcontent以check关联
        with open(filepath, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}

        # check被他content关联
        if not force:
            from .link_manager import LinkManager
            lm = LinkManager(self.site_dir)
            linked_by = lm.find_reverse_links(content_type, content_id)
            if linked_by:
                raise ValueError(
                    f"content被 {len(linked_by)} content关联, use --force 强制delete: "
                    + ", ".join(f"{l['type']}/{l['id']}" for l in linked_by[:5])
                )

        # deletefile
        os.remove(filepath)

        # clean他content的关联
        from .link_manager import LinkManager
        lm = LinkManager(self.site_dir)
        lm.remove_all_links_to(content_type, content_id)

        return {
            "type": content_type,
            "id": content_id,
            "status": "deleted",
        }

    def publish(self, content_type: str, content_id: str) -> dict:
        """发布content"""
        return self.edit(content_type, content_id, {"status": "published"})

    def unpublish(self, content_type: str, content_id: str) -> dict:
        """取消发布"""
        return self.edit(content_type, content_id, {"status": "draft"})

    def duplicate(self, content_type: str, content_id: str, new_id: str = None) -> dict:
        """copycontent"""
        data = self.get(content_type, content_id)
        if not data:
            raise FileNotFoundError(f"Content not found: {content_type}/{content_id}")

        data.pop("_type", None)
        data.pop("_filepath", None)
        data["id"] = new_id or f"{content_id}-copy"
        data["slug"] = data["id"]
        data["title"] = f"{data.get('title', '')} (Copy)"
        data["status"] = "draft"

        return self.add(content_type, data)

    def export(self, content_type: str = None, format: str = "yaml") -> dict:
        """exportcontent"""
        items = self.list(content_type=content_type)
        exported = []

        for item in items:
            item.pop("_type", None)
            item.pop("_filepath", None)
            exported.append(item)

        return {
            "format": format,
            "count": len(exported),
            "items": exported,
        }

    def _get_filepath(self, content_type: str, content_id: str) -> Optional[str]:
        """getcontentfilepath"""
        dir_name = TYPE_TO_DIR.get(content_type, content_type + "s")
        return os.path.join(self.content_dir, dir_name, f"{content_id}.yaml")

    def _save(self, content_type: str, content_id: str, data: dict):
        """savecontentfile"""
        filepath = self._get_filepath(content_type, content_id)
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        with open(filepath, "w", encoding="utf-8") as f:
            yaml.dump(data, f, allow_unicode=True, default_flow_style=False, sort_keys=False)

    @staticmethod
    def _slugify(text: str) -> str:
        """将文本转为 URL 友好的 slug"""
        text = text.lower().strip()
        text = re.sub(r"[^\w\s-]", "", text)
        text = re.sub(r"[\s_]+", "-", text)
        text = re.sub(r"-+", "-", text)
        return text.strip("-")[:60]
