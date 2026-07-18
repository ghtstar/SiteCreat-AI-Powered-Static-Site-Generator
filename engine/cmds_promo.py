"""engine/cmds_promo.py — promo command group (Promotional Asset Generation and Distribution)

Plan V1.5 §20.2: Promotional Marketing Ecosystem
Integrates engine/promo/promotion_engine.py:PromotionEngine + local asset library
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime
from pathlib import Path

import click
import yaml

from .cmds_base import emit, make_group, require_site
from .content.content_manager import ContentManager
from .core.utils import dump_yaml, load_yaml, site_path
from .promo.promotion_engine import PromotionEngine


def _promo_dir(ctx) -> Path:
    d = site_path(ctx.site) / "promo-assets"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _asset_path(ctx, asset_id: str) -> Path:
    return _promo_dir(ctx) / f"{asset_id}.yaml"


def _save_asset(ctx, asset: dict) -> Path:
    aid = asset.get("id") or f"asset-{uuid.uuid4().hex[:8]}"
    asset["id"] = aid
    asset["created_at"] = datetime.now().isoformat(timespec="seconds")
    path = _asset_path(ctx, aid)
    dump_yaml(asset, path)
    return path


def _list_assets(ctx, type_=None, product=None) -> list:
    results = []
    for f in _promo_dir(ctx).glob("*.yaml"):
        a = load_yaml(f) or {}
        if type_ and a.get("type") != type_:
            continue
        if product and a.get("product") != product:
            continue
        results.append(a)
    return results


def _gen_copy_text(kind: str, ctx, **kwargs) -> dict:
    """Generate copy text by type"""
    product = kwargs.get("product")
    topic = kwargs.get("topic")
    slug = kwargs.get("slug")
    title = product or topic or slug or "Our Product"

    if kind == "social":
        return {
            "type": "social",
            "platform": "twitter/linkedin",
            "text": f"🚀 Introducing {title}! Designed for industrial applications, superior performance, industry-leading reliability.\nLearn more: https://www.moduleslink.com/{slug or ''}",
            "hashtags": ["#Industrial", "#B2B", "#Electronics"],
        }
    if kind == "ad":
        return {
            "type": "ad",
            "headline": f"{title} for Efficiency",
            "primary_text": f"Discover the powerful performance of {title}, designed for demanding industrial environments. Contact us now for a custom solution.",
            "cta": "Contact Now",
            "url": f"https://www.moduleslink.com/{slug or ''}",
        }
    if kind == "email":
        return {
            "type": "email",
            "subject": f"[ModulesLink] {title} — Your Next-Gen Industrial Solution",
            "body": f"Dear Customer:\n\nWe are pleased to introduce {title}. With innovative design and stable performance, this product has been validated in multiple industrial scenarios.\n\nCore Advantages:\n- High Reliability\n- Superior Performance\n- Industrial-grade Quality\n\nClick to learn more: https://www.moduleslink.com/{slug or ''}\n\nBest regards,\nModulesLink Team",
        }
    if kind == "press-release":
        return {
            "type": "press-release",
            "headline": f"ModulesLink Launches {title} — Industrial-grade Innovation Solution",
            "body": f"[2026] ModulesLink today announces the launch of {title}, designed for industrial automation scenarios...",
            "media_contact": "press@moduleslink.com",
        }
    if kind == "blog-promo":
        return {
            "type": "blog-promo",
            "text": f"📚 New Article Published: {title}\nDeep dive into technical details and practical experience.\nRead full article: https://www.moduleslink.com/blog/{slug or ''}",
        }
    if kind == "forum":
        return {
            "type": "forum",
            "title": f"Discussion: Practical Applications of {title} in Industrial Scenarios",
            "body": f"Want to know about {title}'s real-world performance? Let's discuss:\n- How is the performance?\n- Comparison with similar products?\n- Suitable scenarios?",
        }
    return {"type": kind, "text": f"Promotional copy: {title}"}


def register(cli, Ctx, pass_ctx):
    group = make_group(cli, "promo", "Promotional Asset Generation")

    @group.command(name="image", help="AI generate promotional images (generate image specs)")
    @click.option("--type", "type_", default='product')
    @click.option("--product")
    @click.option("--style", default="modern")
    @click.option("--batch", is_flag=True, help="Batch generate for all products")
    @click.pass_obj
    def image(ctx, type_, product, style, batch):
        require_site(ctx)
        assets = []
        if batch:
            cm = ContentManager(ctx.site)
            result = cm.list(type_, page_size=10000)
            for item in result["items"]:
                a = {
                    "type": "image",
                    "subtype": type_,
                    "product": item.get("id"),
                    "title": item.get("title"),
                    "style": style,
                    "specs": {
                        "size": "1200x630",
                        "format": "PNG",
                        "scene": "Product Main Image",
                        "prompt": f"Generate {style} style industrial promotional image for {item.get('title')}",
                    },
                }
                _save_asset(ctx, a)
                assets.append(a["id"])
        else:
            if not product:
                emit(ctx, {"error": "Require --product or --batch"})
                return
            a = {
                "type": "image",
                "subtype": type_,
                "product": product,
                "style": style,
                "specs": {
                    "size": "1200x630",
                    "format": "PNG",
                    "scene": "Product Main Image",
                "prompt": f"Generate {style} style promotional image for product {product}",
                },
            }
            _save_asset(ctx, a)
            assets.append(a["id"])
        emit(ctx, {"status": "generated", "type": "image", "assets": assets, "count": len(assets)})

    @group.command(name="video", help="AI generate promotional videos (generate video scripts)")
    @click.option("--type", "type_", default='product')
    @click.option("--product")
    @click.option("--duration", type=int, default=30)
    @click.option("--multi-language", is_flag=True)
    @click.option("--batch", is_flag=True)
    @click.pass_obj
    def video(ctx, type_, product, duration, multi_language, batch):
        require_site(ctx)
        assets = []
        if batch:
            cm = ContentManager(ctx.site)
            result = cm.list(type_, page_size=10000)
            for item in result["items"]:
                a = {
                    "type": "video",
                    "product": item.get("id"),
                    "title": item.get("title"),
                    "duration": duration,
                    "multi_language": multi_language,
                    "languages": ["en", "zh", "de", "ja"] if multi_language else ["en"],
                    "script": {
                        "scene1": f"Show overall appearance of {item.get('title')}",
                        "scene2": "Close-up of key features",
                        "scene3": "Application scenario demo",
                        "scene4": "Brand logo + CTA",
                    },
                }
                _save_asset(ctx, a)
                assets.append(a["id"])
        else:
            if not product:
                emit(ctx, {"error": "Require --product or --batch"})
                return
            a = {
                "type": "video",
                "product": product,
                "duration": duration,
                "multi_language": multi_language,
                "languages": ["en", "zh", "de", "ja"] if multi_language else ["en"],
                "script": {
                    "scene1": "Product overview",
                    "scene2": "Feature close-up",
                    "scene3": "Application scenario",
                    "scene4": "CTA",
                },
            }
            _save_asset(ctx, a)
            assets.append(a["id"])
        emit(ctx, {"status": "generated", "type": "video", "assets": assets, "count": len(assets)})

    @group.command(name="copy", help="Generate copy")
    @click.option("--type", "type_", required=True, type=click.Choice(['social', 'ad', 'email', 'press-release', 'blog-promo', 'forum']))
    @click.option("--product")
    @click.option("--platforms")
    @click.option("--campaign")
    @click.option("--sequence")
    @click.option("--topic")
    @click.option("--slug")
    @click.option("--batch", is_flag=True)
    @click.option("--ab-test", type=int, default=1)
    @click.pass_obj
    def copy(ctx, **kwargs):
        require_site(ctx)
        type_ = kwargs["type_"]
        batch = kwargs.get("batch", False)
        ab_test = kwargs.get("ab_test", 1)
        results = []
        if batch:
            cm = ContentManager(ctx.site)
            for ct in ("product", "blog"):
                result = cm.list(ct, page_size=10000)
                for item in result["items"]:
                    kwargs["product"] = item.get("title")
                    kwargs["slug"] = item.get("slug")
                    for v in range(ab_test):
                        a = _gen_copy_text(type_, ctx, **kwargs)
                        a["ab_variant"] = chr(65 + v)  # A, B, C...
                        a["product"] = item.get("id")
                        _save_asset(ctx, a)
                        results.append(a["id"])
        else:
            for v in range(ab_test):
                a = _gen_copy_text(type_, ctx, **kwargs)
                a["ab_variant"] = chr(65 + v)
                _save_asset(ctx, a)
                results.append(a["id"])
        emit(ctx, {"status": "generated", "type": "copy", "subtype": type_, "assets": results, "count": len(results)})

    @group.command(name="asset-list", help="List promotional assets")
    @click.option("--type", "type_")
    @click.option("--product")
    @click.pass_obj
    def asset_list(ctx, type_, product):
        require_site(ctx)
        emit(ctx, _list_assets(ctx, type_=type_, product=product))

    @group.command(name="asset-export", help="Export promotional assets")
    @click.option("--id", "id_", required=True)
    @click.option("--format", "format_", required=True, type=click.Choice(["json", "yaml", "csv"]))
    @click.option("--output", "-o", type=click.Path())
    @click.pass_obj
    def asset_export(ctx, id_, format_, output):
        require_site(ctx)
        path = _asset_path(ctx, id_)
        if not path.exists():
            emit(ctx, {"error": "Asset not found"})
            return
        data = load_yaml(path) or {}
        if format_ == "json":
            content = json.dumps(data, indent=2, ensure_ascii=False)
        elif format_ == "yaml":
            content = yaml.dump(data, allow_unicode=True, default_flow_style=False)
        else:
            import csv, io
            out = io.StringIO()
            writer = csv.writer(out)
            writer.writerow(["key", "value"])
            for k, v in data.items():
                writer.writerow([k, str(v)])
            content = out.getvalue()
        if output:
            Path(output).write_text(content, encoding="utf-8")
            emit(ctx, {"status": "exported", "id": id_, "format": format_, "file": output})
        else:
            click.echo(content)

    @group.command(name="asset-delete", help="Delete promotional assets")
    @click.option("--id", "id_", required=True)
    @click.pass_obj
    def asset_delete(ctx, id_):
        require_site(ctx)
        path = _asset_path(ctx, id_)
        if path.exists():
            path.unlink()
            emit(ctx, {"status": "deleted", "id": id_})
        else:
            emit(ctx, {"error": "Asset not found"})

    @group.command(name="brand-kit", help="Update brand kit")
    @click.option("--update", is_flag=True)
    @click.pass_obj
    def brand_kit(ctx, update):
        require_site(ctx)
        kit_path = site_path(ctx.site) / "promo-assets" / "brand-kit.yaml"
        kit = load_yaml(kit_path) or {
            "brand": "ModulesLink",
            "colors": {"primary": "#2563eb", "secondary": "#10b981", "accent": "#f59e0b"},
            "fonts": {"heading": "Inter", "body": "Source Sans Pro"},
            "logo": "/assets/logo.svg",
            "tagline": "Connecting Modules, Powering Innovation",
            "contact": "contact@moduleslink.com",
        }
        if update:
            kit["updated_at"] = datetime.now().isoformat(timespec="seconds")
            dump_yaml(kit, kit_path)
        emit(ctx, {"status": "ok", "brand_kit": kit, "file": str(kit_path)})

    @group.command(name="engine", help="Promotion engine info")
    @click.option("--start", is_flag=True)
    @click.pass_obj
    def engine(ctx, start):
        require_site(ctx)
        pe = PromotionEngine(ctx.site)
        emit(ctx, {
            "engine": "PromotionEngine",
            "started": start,
            "platforms": list(pe.PLATFORMS.keys()),
            "campaigns": len(pe.list_campaigns()),
        })

    @group.command(name="generate", help="Generate all promotional assets")
    @click.option("--type", "type_", default='all', help="product/blog/all")
    @click.pass_obj
    def generate(ctx, type_):
        require_site(ctx)
        cm = ContentManager(ctx.site)
        pe = PromotionEngine(ctx.site)
        types = ["product", "blog"] if type_ == "all" else [type_]
        total = 0
        for ct in types:
            result = cm.list(ct, page_size=10000)
            for item in result["items"]:
                # eachcontent generation social + ad 文案
                for kind in ("social", "ad"):
                    a = _gen_copy_text(kind, ctx, product=item.get("title"), slug=item.get("slug"))
                    a["product"] = item.get("id")
                    _save_asset(ctx, a)
                    total += 1
        emit(ctx, {"status": "generated", "total_assets": total, "scope": type_})

    @group.command(name="engine-start", help="Start promotion engine (start distribution tasks)")
    @click.pass_obj
    def engine_start(ctx):
        require_site(ctx)
        # startengine: 把all social 文案发allplatform(placeholder)
        pe = PromotionEngine(ctx.site)
        assets = _list_assets(ctx, type_="social")
        total = 0
        for a in assets:
            content = {
                "id": a.get("id"),
                "title": a.get("text", "")[:50],
                "description": a.get("text", ""),
                "url": f"https://www.moduleslink.com/{a.get('product', '')}",
                "tags": a.get("hashtags", []),
            }
            result = pe.promote(content, ["twitter", "linkedin", "facebook"])
            total += result.get("platforms", 0)
        emit(ctx, {"status": "started", "assets_processed": len(assets), "posts_generated": total})

    @group.command(name="kit", help="Promotion kit")
    @click.option("--type", "type_", required=True, type=click.Choice(['product-launch', 'blog-promo', 'trend-jacking', 'case-study']))
    @click.option("--product")
    @click.option("--slug")
    @click.option("--topic")
    @click.option("--customer")
    @click.option("--perfect", is_flag=True)
    @click.pass_obj
    def kit(ctx, **kwargs):
        require_site(ctx)
        type_ = kwargs["type_"]
        perfect = kwargs.get("perfect", False)
        kit_assets = []

        if type_ == "product-launch":
            for kind in ("social", "ad", "email", "press-release"):
                a = _gen_copy_text(kind, ctx, **kwargs)
                _save_asset(ctx, a)
                kit_assets.append({"kind": kind, "id": a["id"]})
            # 视频规格
            v = {
                "type": "video",
                "product": kwargs.get("product"),
                "duration": 60,
                "script": {"scene1": "Product overview", "scene2": "Feature close-up", "scene3": "Application scenario", "scene4": "CTA"},
            }
            _save_asset(ctx, v)
            kit_assets.append({"kind": "video", "id": v["id"]})

        elif type_ == "blog-promo":
            for kind in ("social", "blog-promo", "forum"):
                a = _gen_copy_text(kind, ctx, **kwargs)
                _save_asset(ctx, a)
                kit_assets.append({"kind": kind, "id": a["id"]})

        elif type_ == "trend-jacking":
            for kind in ("social", "forum"):
                a = _gen_copy_text(kind, ctx, **kwargs)
                _save_asset(ctx, a)
                kit_assets.append({"kind": kind, "id": a["id"]})

        elif type_ == "case-study":
            for kind in ("social", "email", "press-release"):
                a = _gen_copy_text(kind, ctx, **kwargs)
                _save_asset(ctx, a)
                kit_assets.append({"kind": kind, "id": a["id"]})

        if perfect:
            # Perfect mode: attach multi-platform distribution plan
            pe = PromotionEngine(ctx.site)
            content = {
                "id": kwargs.get("product") or kwargs.get("slug") or "kit",
                "title": kwargs.get("product") or kwargs.get("topic") or "Promotion Kit",
                "description": "Kit promotion content",
                "url": f"https://www.moduleslink.com/{kwargs.get('slug', '')}",
            }
            schedule = pe.schedule_campaign(
                content,
                ["twitter", "linkedin", "facebook", "email"],
                start_date=datetime.now().isoformat(timespec="seconds"),
                duration_days=7,
            )
            emit(ctx, {"status": "perfect_completed", "kit_type": type_, "assets": kit_assets, "campaign": schedule})
            return

        emit(ctx, {"status": "generated", "kit_type": type_, "assets": kit_assets, "count": len(kit_assets)})
