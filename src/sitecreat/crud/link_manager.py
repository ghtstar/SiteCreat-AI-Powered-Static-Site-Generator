"""链接configurationmanage器

managecontent间的关联关系, auto-generate内部链接, 面包屑导航等. 
"""

import os
import yaml
from typing import Optional

from ..models.content_model import TYPE_TO_DIR, DIR_TO_TYPE

# type展示标签
_TYPE_LABELS = {
    "product": "Products",
    "blog": "Blog",
    "solution": "Solutions",
    "news": "News",
    "page": "Pages",
}


class LinkManager:
    """链接configurationmanage器"""

    def __init__(self, site_dir: str):
        self.site_dir = site_dir
        self.content_dir = os.path.join(site_dir, "content")

    def add_link(self, from_type: str, from_id: str,
                 to_type: str, to_id: str, label: str = "") -> bool:
        """add关联关系"""
        filepath = self._get_filepath(from_type, from_id)
        if not os.path.exists(filepath):
            return False

        with open(filepath, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}

        related = data.get("related_items", [])
        item = {"type": to_type, "id": to_id}
        if label:
            item["label"] = label

        if item not in related:
            related.append(item)
            data["related_items"] = related
            self._save(from_type, from_id, data)

        return True

    def remove_link(self, from_type: str, from_id: str,
                    to_type: str, to_id: str) -> bool:
        """remove关联关系"""
        filepath = self._get_filepath(from_type, from_id)
        if not os.path.exists(filepath):
            return False

        with open(filepath, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}

        related = data.get("related_items", [])
        new_related = [
            r for r in related
            if not (r.get("type") == to_type and r.get("id") == to_id)
        ]

        if len(new_related) != len(related):
            data["related_items"] = new_related
            self._save(from_type, from_id, data)
            return True

        return False

    def get_related(self, content_type: str, content_id: str) -> list:
        """getcontent的关联list"""
        filepath = self._get_filepath(content_type, content_id)
        if not os.path.exists(filepath):
            return []

        with open(filepath, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}

        return data.get("related_items", [])

    def find_reverse_links(self, content_type: str, content_id: str) -> list:
        """查找哪些content关联了currentcontent(反向链接)"""
        results = []
        search_target = {"type": content_type, "id": content_id}

        if not os.path.isdir(self.content_dir):
            return results

        for dirname in os.listdir(self.content_dir):
            dir_path = os.path.join(self.content_dir, dirname)
            if not os.path.isdir(dir_path):
                continue

            from_type = DIR_TO_TYPE.get(dirname, dirname.rstrip("s"))

            for filename in os.listdir(dir_path):
                if not filename.endswith((".yaml", ".yml")):
                    continue

                filepath = os.path.join(dir_path, filename)
                with open(filepath, "r", encoding="utf-8") as f:
                    data = yaml.safe_load(f) or {}

                related = data.get("related_items", [])
                for r in related:
                    if r.get("type") == content_type and r.get("id") == content_id:
                        results.append({
                            "type": from_type,
                            "id": data.get("id", filename[:-5]),
                            "title": data.get("title", ""),
                        })
                        break

        return results

    def remove_all_links_to(self, content_type: str, content_id: str):
        """removeall指向该content的关联"""
        if not os.path.isdir(self.content_dir):
            return

        for dirname in os.listdir(self.content_dir):
            dir_path = os.path.join(self.content_dir, dirname)
            if not os.path.isdir(dir_path):
                continue

            from_type = DIR_TO_TYPE.get(dirname, dirname.rstrip("s"))

            for filename in os.listdir(dir_path):
                if not filename.endswith((".yaml", ".yml")):
                    continue

                filepath = os.path.join(dir_path, filename)
                with open(filepath, "r", encoding="utf-8") as f:
                    data = yaml.safe_load(f) or {}

                related = data.get("related_items", [])
                new_related = [
                    r for r in related
                    if not (r.get("type") == content_type and r.get("id") == content_id)
                ]

                if len(new_related) != len(related):
                    data["related_items"] = new_related
                    self._save(from_type, data.get("id", filename[:-5]), data)

    def build_link_graph(self) -> dict:
        """build全站链接图"""
        graph = {"nodes": [], "edges": []}
        seen_nodes = set()

        if not os.path.isdir(self.content_dir):
            return graph

        for dirname in os.listdir(self.content_dir):
            dir_path = os.path.join(self.content_dir, dirname)
            if not os.path.isdir(dir_path):
                continue

            ctype = DIR_TO_TYPE.get(dirname, dirname.rstrip("s"))

            for filename in os.listdir(dir_path):
                if not filename.endswith((".yaml", ".yml")):
                    continue

                filepath = os.path.join(dir_path, filename)
                with open(filepath, "r", encoding="utf-8") as f:
                    data = yaml.safe_load(f) or {}

                node_id = f"{ctype}/{data.get('id', filename[:-5])}"
                if node_id not in seen_nodes:
                    graph["nodes"].append({
                        "id": node_id,
                        "type": ctype,
                        "content_id": data.get("id", ""),
                        "title": data.get("title", ""),
                        "status": data.get("status", ""),
                    })
                    seen_nodes.add(node_id)

                # add边
                for r in data.get("related_items", []):
                    target_id = f"{r.get('type')}/{r.get('id')}"
                    graph["edges"].append({
                        "source": node_id,
                        "target": target_id,
                        "label": r.get("label", ""),
                    })

        return graph

    def generate_breadcrumbs(self, content_type: str, content_id: str) -> list:
        """generate面包屑导航"""
        dir_name = TYPE_TO_DIR.get(content_type, content_type + "s")
        type_label = _TYPE_LABELS.get(content_type, content_type.capitalize() + "s")
        breadcrumbs = [
            {"label": "Home", "url": "/"},
            {"label": type_label, "url": f"/{dir_name}/"},
        ]

        data = self._load(content_type, content_id)
        if data:
            if data.get("category"):
                breadcrumbs.append({
                    "label": data["category"].title(),
                    "url": f"/{dir_name}/?category={data['category']}",
                })
            breadcrumbs.append({
                "label": data.get("title", content_id),
                "url": f"/{dir_name}/{content_id}",
            })

        return breadcrumbs

    def generate_internal_links(self, content_type: str, content_id: str) -> list:
        """according to关联关系generate内部链接regiondata"""
        related = self.get_related(content_type, content_id)
        links = []

        for r in related:
            target_data = self._load(r["type"], r["id"])
            if target_data:
                r_dir = TYPE_TO_DIR.get(r["type"], r["type"] + "s")
                links.append({
                    "type": r["type"],
                    "id": r["id"],
                    "title": target_data.get("title", r["id"]),
                    "description": target_data.get("description", ""),
                    "url": f"/{r_dir}/{r['id']}/",
                    "label": r.get("label", ""),
                    "image": target_data.get("metadata", {}).get("og_image", ""),
                })

        return links

    def _get_filepath(self, content_type: str, content_id: str) -> str:
        dir_name = TYPE_TO_DIR.get(content_type, content_type + "s")
        return os.path.join(self.content_dir, dir_name, f"{content_id}.yaml")

    def _load(self, content_type: str, content_id: str) -> Optional[dict]:
        filepath = self._get_filepath(content_type, content_id)
        if not os.path.exists(filepath):
            return None
        with open(filepath, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}

    def _save(self, content_type: str, content_id: str, data: dict):
        filepath = self._get_filepath(content_type, content_id)
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        with open(filepath, "w", encoding="utf-8") as f:
            yaml.dump(data, f, allow_unicode=True, default_flow_style=False, sort_keys=False)
