"""engine/cmds_layout.py — layout command group

Regional layout adaptation, grid configuration, and layout optimization.
"""

from __future__ import annotations

from datetime import datetime

import click

from .cmds_base import emit, make_group, require_site
from .core.utils import dump_yaml, load_yaml, site_path


def register(cli, Ctx, pass_ctx):
    group = make_group(cli, "layout", "Regional layout adaptation")

    @group.command(name="audit", help="Layout regional adaptation audit")
    @click.option("--region")
    @click.pass_obj
    def audit(ctx, region):
        require_site(ctx)
        region = region or "china"
        issues = []
        if region in ["middle_east", "arabic"]:
            issues.append({"check": "RTL support", "status": "required"})
        if region in ["east_asia"]:
            issues.append({"check": "CJK font stack", "status": "required"})
        if region in ["india"]:
            issues.append({"check": "Devanagari font", "status": "required"})
        emit(ctx, {"region": region, "issues": issues, "recommendations": [f"Optimize layout for {region} region"]})

    @group.command(name="adapt", help="Adapt layout for specified region")
    @click.option("--region")
    @click.option("--all", "all_", is_flag=True)
    @click.pass_obj
    def adapt(ctx, region, all_):
        require_site(ctx)
        regions = ["china", "east_asia", "middle_east", "india", "west"] if all_ else [region or "china"]
        results = {}
        for r in regions:
            tokens_path = site_path(ctx.site) / ".sitecreat" / "design" / "tokens.yaml"
            tokens = load_yaml(tokens_path) or {}
            if r == "middle_east":
                tokens["direction"] = "rtl"
            else:
                tokens["direction"] = "ltr"
            tokens["target_region"] = r
            dump_yaml(tokens, tokens_path)
            results[r] = {"direction": tokens["direction"], "status": "adapted"}
        emit(ctx, {"regions": regions, "results": results})

    @group.command(name="preview", help="Preview specified region layout")
    @click.option("--region")
    @click.option("--device")
    @click.option("--all", "all_", is_flag=True)
    @click.pass_obj
    def preview(ctx, region, device, all_):
        require_site(ctx)
        region = region or "china"
        device = device or "desktop"
        emit(ctx, {"region": region, "device": device, "preview_url": f"http://localhost:3000/?region={region}&device={device}"})

    @group.command(name="density", help="Set regional information density")
    @click.option("--set", "set_", required=True)
    @click.option("--region", required=True)
    @click.pass_obj
    def density(ctx, set_, region):
        require_site(ctx)
        tokens_path = site_path(ctx.site) / ".sitecreat" / "design" / "tokens.yaml"
        tokens = load_yaml(tokens_path) or {}
        tokens["density"] = {region: set_}
        dump_yaml(tokens, tokens_path)
        emit(ctx, {"region": region, "density": set_, "status": "updated"})

    @group.command(name="cta", help="CTA style regional adaptation")
    @click.option("--adapt", is_flag=True)
    @click.option("--region", required=True)
    @click.pass_obj
    def cta(ctx, adapt, region):
        require_site(ctx)
        cta_styles = {
            "china": {"button_text": "Buy Now", "color": "#DE2910", "style": "direct"},
            "east_asia": {"button_text": "Buy Now", "color": "#B22234", "style": "polite"},
            "middle_east": {"button_text": "Buy Now", "color": "#007A33", "style": "formal"},
            "west": {"button_text": "Buy Now", "color": "#3C3B6E", "style": "direct"},
        }
        if adapt:
            tokens_path = site_path(ctx.site) / ".sitecreat" / "design" / "tokens.yaml"
            tokens = load_yaml(tokens_path) or {}
            tokens["cta"] = cta_styles.get(region, cta_styles["west"])
            dump_yaml(tokens, tokens_path)
        emit(ctx, {"region": region, "cta_style": cta_styles.get(region, cta_styles["west"]), "adapted": adapt})

    @group.command(name="report", help="Layout adaptation report")
    @click.pass_obj
    def report(ctx):
        require_site(ctx)
        tokens_path = site_path(ctx.site) / ".sitecreat" / "design" / "tokens.yaml"
        tokens = load_yaml(tokens_path) or {}
        emit(ctx, {
            "site": ctx.site,
            "generated_at": datetime.now().isoformat(timespec="seconds"),
            "direction": tokens.get("direction", "ltr"),
            "target_region": tokens.get("target_region", "china"),
            "grid": tokens.get("grid", {}),
        })

    @group.command(name="regional", help="Regional layout adaptation")
    @click.pass_obj
    def regional(ctx):
        require_site(ctx)
        regions = [
            {"code": "china", "name": "China", "direction": "ltr", "font": "Noto Sans SC"},
            {"code": "east_asia", "name": "East Asia", "direction": "ltr", "font": "Noto Sans CJK"},
            {"code": "middle_east", "name": "Middle East", "direction": "rtl", "font": "Noto Naskh Arabic"},
            {"code": "india", "name": "India", "direction": "ltr", "font": "Noto Sans Devanagari"},
            {"code": "west", "name": "Western", "direction": "ltr", "font": "Inter"},
        ]
        emit(ctx, {"regions": regions})

    @group.command(name="apply", help="Apply regional layout")
    @click.option("--region", required=True)
    @click.pass_obj
    def apply(ctx, region):
        require_site(ctx)
        tokens_path = site_path(ctx.site) / ".sitecreat" / "design" / "tokens.yaml"
        tokens = load_yaml(tokens_path) or {}
        font_map = {
            "china": "Noto Sans SC, SimHei, sans-serif",
            "east_asia": "Noto Sans CJK, sans-serif",
            "middle_east": "Noto Naskh Arabic, sans-serif",
            "india": "Noto Sans Devanagari, sans-serif",
            "west": "Inter, Arial, sans-serif",
        }
        tokens["typography"] = tokens.get("typography", {})
        tokens["typography"]["font_family"] = font_map.get(region, font_map["west"])
        tokens["direction"] = "rtl" if region == "middle_east" else "ltr"
        tokens["target_region"] = region
        dump_yaml(tokens, tokens_path)
        emit(ctx, {"region": region, "font_family": tokens["typography"]["font_family"], "direction": tokens["direction"]})

    @group.command(name="regions", help="List all regional layout configurations")
    @click.pass_obj
    def regions(ctx):
        require_site(ctx)
        regions = [
            {"code": "china", "name": "China", "direction": "ltr"},
            {"code": "east_asia", "name": "East Asia", "direction": "ltr"},
            {"code": "middle_east", "name": "Middle East", "direction": "rtl"},
            {"code": "india", "name": "India", "direction": "ltr"},
            {"code": "west", "name": "Western", "direction": "ltr"},
            {"code": "europe", "name": "Europe", "direction": "ltr"},
        ]
        emit(ctx, {"regions": regions})

    @group.command(name="optimize", help="Layout optimization")
    @click.pass_obj
    def optimize(ctx):
        require_site(ctx)
        tokens_path = site_path(ctx.site) / ".sitecreat" / "design" / "tokens.yaml"
        tokens = load_yaml(tokens_path) or {}
        tokens["optimizations"] = {
            "lazy_load_images": True,
            "responsive_images": True,
            "critical_css": True,
        }
        dump_yaml(tokens, tokens_path)
        emit(ctx, {"optimizations": tokens["optimizations"], "status": "optimized"})

    @group.command(name="grid", help="Configure grid system")
    @click.option("--columns", type=int, default=12, help="Number of columns")
    @click.option("--gap", type=int, default=24, help="Gap (px)")
    @click.pass_obj
    def grid(ctx, columns, gap):
        require_site(ctx)
        design_dir = site_path(ctx.site) / ".sitecreat" / "design"
        design_dir.mkdir(parents=True, exist_ok=True)
        tokens_path = design_dir / "tokens.yaml"
        tokens = load_yaml(tokens_path) or _default_layout_tokens()
        tokens["grid"] = {
            "columns": columns,
            "gap": f"{gap}px",
            "gutter": f"{gap // 2}px",
        }
        dump_yaml(tokens, tokens_path)
        emit(ctx, {"status": "updated", "grid": tokens["grid"]})


def _default_layout_tokens():
    return {
        "grid": {
            "columns": 12,
            "gap": "24px",
            "gutter": "12px",
        }
    }
