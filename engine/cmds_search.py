"""engine/cmds_search.py — search command group

Implemented per the specification document command list.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import click

from .cmds_base import emit, make_group, require_site
from .content.content_manager import ContentManager
from .core.utils import site_path


def register(cli, Ctx, pass_ctx):
    group = make_group(cli, "search", "Site search index")

    @group.command(name="rebuild", help="Rebuild search index")
    @click.pass_obj
    def rebuild(ctx):
        require_site(ctx)
        cm = ContentManager(ctx.site)
        index = []

        for content_type in ("product", "blog", "solution", "news", "page"):
            result = cm.list(content_type, page_size=10000)
            for item in result.get("items", []):
                index_item = {
                    "id": item.get("id", ""),
                    "type": content_type,
                    "slug": item.get("slug", ""),
                    "title": item.get("title", ""),
                    "description": item.get("description", ""),
                    "body": item.get("body", "")[:500],
                    "tags": item.get("tags", []),
                    "category": item.get("category", ""),
                    "status": item.get("status", ""),
                    "created_at": item.get("created_at", ""),
                }
                index.append(index_item)

        index_path = site_path(ctx.site) / "output" / "search-index.json"
        index_path.parent.mkdir(parents=True, exist_ok=True)
        index_path.write_text(json.dumps(index, indent=2, ensure_ascii=False), encoding="utf-8")

        result = {
            "action": "search_rebuild",
            "indexed_items": len(index),
            "index_path": str(index_path),
            "types": {ct: sum(1 for i in index if i["type"] == ct) for ct in ("product", "blog", "solution", "news", "page")},
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "message": f"Search index rebuilt, {len(index)} items total",
        }
        emit(ctx, result)