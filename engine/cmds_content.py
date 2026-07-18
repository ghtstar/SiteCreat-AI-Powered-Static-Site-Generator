"""engine/cmds_content.py — content command group (Content Management CRUD)

Plan V1.4 commands 218-249 (32 subcommands)
Integrates with engine/content/content_manager.py:ContentManager
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import click
import yaml

from .cmds_base import emit, make_group, require_site
from .content.content_manager import ContentManager


def _cm(ctx) -> ContentManager:
    return ContentManager(ctx.site)


def _editor_edit(path: Path) -> bool:
    """Open editor via $EDITOR"""
    import os
    editor = os.environ.get("EDITOR", "vi")
    try:
        subprocess.call([editor, str(path)])
        return True
    except Exception:
        return False


def register(cli, Ctx, pass_ctx):
    group = make_group(cli, "content", "Content Management CRUD (Product/Blog/Solution/News)")

    # === 218-249: V1.4 Content Management Commands ===
    @group.command(name="add-product", help="Add product (interactive/AI fill)")
    @click.option("--slug", required=True)
    @click.option("--title", required=True)
    @click.option("--description", default="")
    @click.option("--body", default="")
    @click.option("--sku")
    @click.option("--price", type=float, default=0.0)
    @click.option("--ai-fill", "ai_fill", is_flag=True, help="AI fill fields")
    @click.pass_obj
    def add_product(ctx, **kwargs):
        require_site(ctx)
        ai_fill = kwargs.pop("ai_fill", False)
        data = {
            "slug": kwargs["slug"],
            "title": kwargs["title"],
            "description": kwargs.get("description", ""),
            "body": kwargs.get("body", ""),
            "sku": kwargs.get("sku", ""),
            "price": kwargs.get("price", 0.0),
            "currency": "USD",
            "specs": {},
            "images": [],
            "features": [],
            "applications": [],
            "tags": [],
            "category": "",
            "status": "draft",
        }
        if ai_fill:
            data["description"] = data["description"] or f"[AI Filled] Description for {data['title']}"
            data["body"] = data["body"] or f"# {data['title']}\n\n[AI Auto-generated content]"
            data["features"] = data["features"] or ["feature-1", "feature-2", "feature-3"]
        emit(ctx, _cm(ctx).create("product", data))

    @group.command(name="import-products", help="Import products in bulk")
    @click.option("--file", "file", required=True, type=click.Path(exists=True))
    @click.option("--dry-run", "dry_run", is_flag=True)
    @click.pass_obj
    def import_products(ctx, file, dry_run):
        require_site(ctx)
        items = _load_items_file(file)
        emit(ctx, _cm(ctx).import_items("product", items, dry_run=dry_run))

    @group.command(name="list", help="Content list (pagination/filter/sort)")
    @click.option("--type", "type_", required=True, type=click.Choice(["product", "blog", "solution", "news", "page"]))
    @click.option("--filter", default=None)
    @click.option("--sort", default=None)
    @click.option("--page", default=1, type=int)
    @click.option("--page-size", default=20, type=int)
    @click.pass_obj
    def list_(ctx, type_, filter, sort, page, page_size):
        require_site(ctx)
        emit(ctx, _cm(ctx).list(type_, filter_expr=filter, sort_by=sort, page=page, page_size=page_size))

    @group.command(name="show", help="Content details")
    @click.option("--type", "type_", required=True)
    @click.option("--id", "id_", required=True)
    @click.pass_obj
    def show(ctx, type_, id_):
        require_site(ctx)
        item = _cm(ctx).get(type_, id_)
        emit(ctx, item if item else {"error": "Content not found"})

    @group.command(name="stats", help="Content statistics")
    @click.option("--type", "type_", required=True)
    @click.pass_obj
    def stats(ctx, type_):
        require_site(ctx)
        emit(ctx, _cm(ctx).stats(type_))

    @group.command(name="export", help="Content export")
    @click.option("--type", "type_", required=True)
    @click.option("--format", "fmt", type=click.Choice(["json", "yaml", "csv"]), default="json")
    @click.option("--output", "-o", type=click.Path(), help="Output file (default stdout)")
    @click.pass_obj
    def export(ctx, type_, fmt, output):
        require_site(ctx)
        content = _cm(ctx).export(type_, fmt=fmt)
        if output:
            Path(output).write_text(content, encoding="utf-8")
            emit(ctx, {"status": "exported", "type": type_, "format": fmt, "file": output, "size": len(content)})
        else:
            click.echo(content)

    @group.command(name="edit", help="Edit content in editor")
    @click.option("--type", "type_", required=True)
    @click.option("--id", "id_", required=True)
    @click.pass_obj
    def edit(ctx, type_, id_):
        require_site(ctx)
        cm = _cm(ctx)
        path = cm._item_path(type_, id_)
        if not path.exists():
            emit(ctx, {"error": f"Content not found: {type_}/{id_}"})
            return
        if _editor_edit(path):
            emit(ctx, {"status": "edited", "type": type_, "id": id_})
        else:
            emit(ctx, {"error": "Failed to launch editor"})

    @group.command(name="batch-update", help="Batch update")
    @click.option("--type", "type_", required=True)
    @click.option("--filter", required=True)
    @click.option("--field", required=True)
    @click.option("--value", required=True)
    @click.pass_obj
    def batch_update(ctx, type_, filter, field, value):
        require_site(ctx)
        # Auto type conversion
        if value.lower() in ("true", "false"):
            v = value.lower() == "true"
        elif value.replace(".", "", 1).isdigit():
            v = float(value) if "." in value else int(value)
        else:
            v = value
        emit(ctx, _cm(ctx).batch_update(type_, filter, field, v))

    @group.command(name="ai-optimize", help="AI content optimization")
    @click.option("--type", "type_", required=True)
    @click.option("--id", "id_", required=True)
    @click.pass_obj
    def ai_optimize(ctx, type_, id_):
        require_site(ctx)
        cm = _cm(ctx)
        item = cm.get(type_, id_)
        if not item:
            emit(ctx, {"error": "Content not found"})
            return
        updates = {}
        if not item.get("description"):
            updates["description"] = f"[AI Optimized] {item.get('title', '')} - Auto-generated description"
        if not item.get("body") or len(item.get("body", "")) < 100:
            updates["body"] = f"# {item.get('title', '')}\n\n[AI Enhanced] Auto-expanded content..."
        if not item.get("tags"):
            updates["tags"] = ["auto-tag-1", "auto-tag-2"]
        if updates:
            emit(ctx, cm.update(type_, id_, updates))
        else:
            emit(ctx, {"status": "no_changes", "id": id_, "message": "Content is already complete, no optimization needed"})

    @group.command(name="archive", help="Archive (soft delete)")
    @click.option("--type", "type_", required=True)
    @click.option("--id", "id_", required=True)
    @click.pass_obj
    def archive(ctx, type_, id_):
        require_site(ctx)
        emit(ctx, _cm(ctx).archive(type_, id_))

    @group.command(name="delete", help="Hard delete")
    @click.option("--type", "type_", required=True)
    @click.option("--id", "id_", required=True)
    @click.option("--force", is_flag=True)
    @click.pass_obj
    def delete(ctx, type_, id_, force):
        require_site(ctx)
        emit(ctx, _cm(ctx).delete(type_, id_, force=force))

    @group.command(name="reorder", help="Reorder content")
    @click.option("--type", "type_", required=True)
    @click.option("--id", "id_", required=True)
    @click.option("--order", type=int, required=True)
    @click.pass_obj
    def reorder(ctx, type_, id_, order):
        require_site(ctx)
        emit(ctx, _cm(ctx).update(type_, id_, {"order": order}))

    @group.command(name="feature", help="Set as featured")
    @click.option("--type", "type_", required=True)
    @click.option("--id", "id_", required=True)
    @click.option("--unset", is_flag=True, help="Unset featured")
    @click.pass_obj
    def feature(ctx, type_, id_, unset):
        require_site(ctx)
        emit(ctx, _cm(ctx).update(type_, id_, {"featured": not unset}))

    @group.command(name="config-compare", help="Compare tool config")
    @click.option("--fields", required=True, help="Field list (comma-separated)")
    @click.pass_obj
    def config_compare(ctx, fields):
        require_site(ctx)
        from ..core.utils import load_yaml, dump_yaml, site_path
        cfg_path = site_path(ctx.site) / "content" / "compare.yaml"
        cfg = load_yaml(cfg_path) or {}
        cfg["fields"] = [f.strip() for f in fields.split(",")]
        dump_yaml(cfg, cfg_path)
        emit(ctx, {"status": "configured", "fields": cfg["fields"], "file": str(cfg_path)})

    @group.command(name="config-selector", help="Selector tool config")
    @click.option("--filters", required=True, help="Filter list (comma-separated)")
    @click.pass_obj
    def config_selector(ctx, filters):
        require_site(ctx)
        from ..core.utils import load_yaml, dump_yaml, site_path
        cfg_path = site_path(ctx.site) / "content" / "selector.yaml"
        cfg = load_yaml(cfg_path) or {}
        cfg["filters"] = [f.strip() for f in filters.split(",")]
        dump_yaml(cfg, cfg_path)
        emit(ctx, {"status": "configured", "filters": cfg["filters"], "file": str(cfg_path)})

    @group.command(name="add-blog", help="Add blog (AI generated)")
    @click.option("--slug", required=True)
    @click.option("--title", required=True)
    @click.option("--excerpt", default="")
    @click.option("--body", default="")
    @click.option("--ai-generate", "ai_generate", is_flag=True)
    @click.pass_obj
    def add_blog(ctx, **kwargs):
        require_site(ctx)
        ai_generate = kwargs.pop("ai_generate", False)
        data = {
            "slug": kwargs["slug"],
            "title": kwargs["title"],
            "excerpt": kwargs.get("excerpt", ""),
            "body": kwargs.get("body", ""),
            "cover_image": "",
            "reading_time": 1,
            "toc": [],
            "tags": [],
            "category": "",
            "status": "draft",
        }
        if ai_generate:
            data["body"] = data["body"] or f"# {data['title']}\n\n[AI Auto-generated blog content]"
            data["excerpt"] = data["excerpt"] or f"[AI Summary] {data['title']}"
            data["reading_time"] = max(1, len(data["body"].split()) // 200)
        emit(ctx, _cm(ctx).create("blog", data))

    @group.command(name="import-blog", help="Import blog from Markdown")
    @click.option("--file", "file", required=True, type=click.Path(exists=True))
    @click.pass_obj
    def import_blog(ctx, file):
        require_site(ctx)
        text = Path(file).read_text(encoding="utf-8")
        lines = text.splitlines()
        title = lines[0].lstrip("# ").strip() if lines else Path(file).stem
        slug = Path(file).stem
        data = {
            "slug": slug,
            "title": title,
            "body": text,
            "excerpt": title,
            "status": "draft",
        }
        emit(ctx, _cm(ctx).create("blog", data))

    @group.command(name="add-category", help="Add category")
    @click.option("--type", "type_", required=True)
    @click.option("--name", required=True)
    @click.pass_obj
    def add_category(ctx, type_, name):
        require_site(ctx)
        emit(ctx, _cm(ctx).add_category(type_, name))

    @group.command(name="list-category", help="List categories")
    @click.option("--type", "type_", required=True)
    @click.pass_obj
    def list_category(ctx, type_):
        require_site(ctx)
        emit(ctx, _cm(ctx).list_categories(type_))

    @group.command(name="update-category", help="Update category")
    @click.option("--type", "type_", required=True)
    @click.option("--id", "id_", required=True, help="Old category name")
    @click.option("--name", required=True, help="New category name")
    @click.pass_obj
    def update_category(ctx, type_, id_, name):
        require_site(ctx)
        # Update category config
        from ..core.utils import load_yaml, dump_yaml, site_path
        cat_path = site_path(ctx.site) / "content" / "categories.yaml"
        cats = load_yaml(cat_path) or {}
        ct_cats = cats.get(type_, [])
        if id_ in ct_cats:
            idx = ct_cats.index(id_)
            ct_cats[idx] = name
            cats[type_] = ct_cats
            dump_yaml(cats, cat_path)
        # Sync update content
        cm = _cm(ctx)
        result = cm.list(type_, filter_expr=f"category=={id_}", page_size=10000)
        updated = 0
        for item in result["items"]:
            cm.update(type_, item["id"], {"category": name})
            updated += 1
        emit(ctx, {"status": "updated", "old": id_, "new": name, "items_updated": updated})

    @group.command(name="delete-category", help="Delete category")
    @click.option("--type", "type_", required=True)
    @click.option("--id", "id_", required=True)
    @click.pass_obj
    def delete_category(ctx, type_, id_):
        require_site(ctx)
        from ..core.utils import load_yaml, dump_yaml, site_path
        cat_path = site_path(ctx.site) / "content" / "categories.yaml"
        cats = load_yaml(cat_path) or {}
        ct_cats = cats.get(type_, [])
        if id_ in ct_cats:
            ct_cats.remove(id_)
            cats[type_] = ct_cats
            dump_yaml(cats, cat_path)
        emit(ctx, {"status": "deleted", "type": type_, "category": id_})

    @group.command(name="merge-tags", help="Merge tags")
    @click.option("--from", "from_", required=True)
    @click.option("--to", "to_", required=True)
    @click.pass_obj
    def merge_tags(ctx, from_, to_):
        require_site(ctx)
        emit(ctx, _cm(ctx).merge_tags(from_, to_))

    @group.command(name="tag-stats", help="Tag statistics")
    @click.option("--type", "type_", required=True)
    @click.pass_obj
    def tag_stats(ctx, type_):
        require_site(ctx)
        s = _cm(ctx).stats(type_)
        emit(ctx, {"type": type_, "top_tags": s.get("top_tags", []), "total_tags": len(s.get("top_tags", []))})

    @group.command(name="create-series", help="Create series")
    @click.option("--name", required=True)
    @click.option("--slug", required=True)
    @click.pass_obj
    def create_series(ctx, name, slug):
        require_site(ctx)
        emit(ctx, _cm(ctx).create_series(name, slug))

    @group.command(name="add-to-series", help="Add to series")
    @click.option("--slug", required=True)
    @click.option("--post", required=True)
    @click.pass_obj
    def add_to_series(ctx, slug, post):
        require_site(ctx)
        emit(ctx, _cm(ctx).add_to_series(slug, post))

    @group.command(name="submit-review", help="Submit for review")
    @click.option("--type", "type_", required=True)
    @click.option("--id", "id_", required=True)
    @click.pass_obj
    def submit_review(ctx, type_, id_):
        require_site(ctx)
        emit(ctx, _cm(ctx).submit_review(type_, id_))

    @group.command(name="approve", help="Approve review")
    @click.option("--type", "type_", required=True)
    @click.option("--id", "id_", required=True)
    @click.pass_obj
    def approve(ctx, type_, id_):
        require_site(ctx)
        emit(ctx, _cm(ctx).approve(type_, id_))

    @group.command(name="reject", help="Reject review")
    @click.option("--type", "type_", required=True)
    @click.option("--id", "id_", required=True)
    @click.option("--reason", required=True)
    @click.pass_obj
    def reject(ctx, type_, id_, reason):
        require_site(ctx)
        emit(ctx, _cm(ctx).reject(type_, id_, reason))

    @group.command(name="review-queue", help="Review queue")
    @click.pass_obj
    def review_queue(ctx):
        require_site(ctx)
        emit(ctx, _cm(ctx).review_queue())

    @group.command(name="publish", help="Publish")
    @click.option("--type", "type_", required=True)
    @click.option("--id", "id_", required=True)
    @click.pass_obj
    def publish(ctx, type_, id_):
        require_site(ctx)
        emit(ctx, _cm(ctx).publish(type_, id_))

    @group.command(name="unpublish", help="Unpublish")
    @click.option("--type", "type_", required=True)
    @click.option("--id", "id_", required=True)
    @click.pass_obj
    def unpublish(ctx, type_, id_):
        require_site(ctx)
        emit(ctx, _cm(ctx).unpublish(type_, id_))

    @group.command(name="calendar", help="Publication calendar")
    @click.option("--type", "type_", required=True)
    @click.pass_obj
    def calendar(ctx, type_):
        require_site(ctx)
        result = _cm(ctx).list(type_, page_size=10000)
        calendar_map = {}
        for item in result["items"]:
            d = item.get("published_at") or item.get("created_at", "")
            if d:
                date = d[:10]
                calendar_map.setdefault(date, []).append({"id": item.get("id"), "title": item.get("title"), "status": item.get("status")})
        emit(ctx, {"type": type_, "calendar": dict(sorted(calendar_map.items()))})


def _load_items_file(file_path: str) -> list:
    """Load content list from JSON/YAML file"""
    p = Path(file_path)
    text = p.read_text(encoding="utf-8")
    if p.suffix in (".json",):
        return json.loads(text)
    if p.suffix in (".yaml", ".yml"):
        data = yaml.safe_load(text)
        return data if isinstance(data, list) else data.get("items", [data])
    # Try JSON
    try:
        return json.loads(text)
    except Exception:
        return yaml.safe_load(text) or []
