"""engine/cmds_color.py — color command group

Color cultural adaptation, color scheme suggestions and contrast checks.
"""

from __future__ import annotations

from datetime import datetime

import click

from .cmds_base import emit, make_group, require_site
from .core.utils import dump_yaml, load_yaml, site_path
from .i18n.cultural_adapter import CulturalAdapter


def register(cli, Ctx, pass_ctx):
    group = make_group(cli, "color", "Color Cultural Adaptation")

    @group.command(name="audit", help="Color cultural conflict audit")
    @click.option("--region")
    @click.option("--all", "all_", is_flag=True)
    @click.pass_obj
    def audit(ctx, region, all_):
        require_site(ctx)
        adapter = CulturalAdapter()
        regions = ["china", "east_asia", "middle_east", "india", "west", "europe"] if all_ else [region or "china"]
        results = {}
        for r in regions:
            color_checks = {}
            for color in ["red", "white", "green", "yellow", "black", "blue"]:
                color_checks[color] = adapter.check_color_safety(color, r)
            results[r] = {
                "safe_colors": [c for c, v in color_checks.items() if v["safe"]],
                "unsafe_colors": [c for c, v in color_checks.items() if not v["safe"]],
                "details": color_checks,
            }
        emit(ctx, {"regions": regions, "results": results})

    @group.command(name="check", help="Product color scheme detection and suggestions")
    @click.option("--product", required=True)
    @click.pass_obj
    def check(ctx, product):
        require_site(ctx)
        from .content.content_manager import ContentManager
        cm = ContentManager(ctx.site)
        item = cm.get("product", product)
        if not item:
            emit(ctx, {"error": f"Product not found: {product}"})
            return
        adapter = CulturalAdapter()
        suggestions = []
        for region in ["china", "east_asia", "middle_east"]:
            safe_colors = adapter.get_safe_colors(region)
            suggestions.append({"region": region, "safe_colors": safe_colors})
        emit(ctx, {"product": product, "suggestions": suggestions})

    @group.command(name="suggest", help="Generate color suggestions for specified region")
    @click.option("--region", required=True)
    @click.pass_obj
    def suggest(ctx, region):
        require_site(ctx)
        adapter = CulturalAdapter()
        safe_colors = adapter.get_safe_colors(region)
        holiday = adapter.get_active_holiday(region)
        emit(ctx, {
            "region": region,
            "safe_colors": safe_colors,
            "avoid_colors": adapter.get_avoid_colors(region),
            "active_holiday": holiday,
        })

    @group.command(name="holiday", help="Holiday color schemes")
    @click.option("--list", "list_", is_flag=True)
    @click.option("--apply")
    @click.option("--auto", is_flag=True)
    @click.option("--start", is_flag=True)
    @click.option("--status", is_flag=True)
    @click.pass_obj
    def holiday(ctx, list_, apply, auto, start, status):
        require_site(ctx)
        adapter = CulturalAdapter()
        if list_:
            holidays = adapter.list_holidays()
            emit(ctx, {"holidays": holidays})
        elif status:
            active = adapter.get_active_holiday("china")
            emit(ctx, {"active_holiday": active, "date": datetime.now().isoformat(timespec="days")})
        elif apply:
            tokens_path = site_path(ctx.site) / ".sitecreat" / "design" / "tokens.yaml"
            tokens = load_yaml(tokens_path) or {}
            holiday_colors = adapter.get_holiday_colors(apply)
            tokens["holiday_colors"] = holiday_colors
            dump_yaml(tokens, tokens_path)
            emit(ctx, {"status": "applied", "holiday": apply, "colors": holiday_colors})
        else:
            emit(ctx, {"action": "color holiday", "options": {"list": list_, "apply": apply, "auto": auto}})

    @group.command(name="generate-css", help="Generate color CSS")
    @click.pass_obj
    def generate_css(ctx):
        require_site(ctx)
        tokens_path = site_path(ctx.site) / ".sitecreat" / "design" / "tokens.yaml"
        tokens = load_yaml(tokens_path) or {}
        colors = tokens.get("colors", {})
        css = ":root {\n"
        for name, value in colors.items():
            css += f"  --color-{name}: {value};\n"
        css += "}\n"
        output_path = site_path(ctx.site) / "output" / "css" / "colors.css"
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(css, encoding="utf-8")
        emit(ctx, {"status": "generated", "path": str(output_path), "colors": list(colors.keys())})

    @group.command(name="report", help="Color detection report")
    @click.pass_obj
    def report(ctx):
        require_site(ctx)
        adapter = CulturalAdapter()
        report_data = {
            "site": ctx.site,
            "generated_at": datetime.now().isoformat(timespec="seconds"),
            "region_checks": {},
        }
        for region in ["china", "east_asia", "middle_east", "india", "west"]:
            safe = adapter.get_safe_colors(region)
            avoid = adapter.get_avoid_colors(region)
            report_data["region_checks"][region] = {"safe": safe, "avoid": avoid}
        emit(ctx, report_data)

    @group.command(name="national-day", help="National day color schemes")
    @click.option("--list", "list_", is_flag=True)
    @click.option("--apply", is_flag=True)
    @click.option("--country")
    @click.option("--auto", is_flag=True)
    @click.option("--start", is_flag=True)
    @click.pass_obj
    def national_day(ctx, list_, apply, country, auto, start):
        require_site(ctx)
        adapter = CulturalAdapter()
        national_days = {
            "CN": {"date": "10-01", "colors": ["#DE2910", "#FFDE00"]},
            "US": {"date": "07-04", "colors": ["#3C3B6E", "#B22234", "#FFFFFF"]},
            "JP": {"date": "12-23", "colors": ["#BC002D"]},
        }
        if list_:
            emit(ctx, {"national_days": national_days})
        elif apply and country:
            nd = national_days.get(country.upper())
            if nd:
                tokens_path = site_path(ctx.site) / ".sitecreat" / "design" / "tokens.yaml"
                tokens = load_yaml(tokens_path) or {}
                tokens["national_colors"] = nd["colors"]
                dump_yaml(tokens, tokens_path)
                emit(ctx, {"status": "applied", "country": country, "colors": nd["colors"]})
            else:
                emit(ctx, {"error": f"Country not found: {country}"})
        else:
            emit(ctx, {"action": "color national-day", "country": country})

    @group.command(name="contrast", help="Color contrast check")
    @click.option("--text", default="#333333", help="Text color")
    @click.option("--bg", default="#ffffff", help="Background color")
    @click.pass_obj
    def contrast(ctx, text, bg):
        require_site(ctx)
        text_rgb = _hex_to_rgb(text)
        bg_rgb = _hex_to_rgb(bg)
        contrast_ratio = _calculate_contrast(text_rgb, bg_rgb)
        aa_pass = contrast_ratio >= 4.5
        aaa_pass = contrast_ratio >= 7.0
        emit(ctx, {
            "text_color": text,
            "bg_color": bg,
            "contrast_ratio": round(contrast_ratio, 2),
            "wcag_aa": "pass" if aa_pass else "fail",
            "wcag_aaa": "pass" if aaa_pass else "fail",
            "recommendation": "Contrast meets WCAG AA standard" if aa_pass else f"Suggest increasing contrast, current {round(contrast_ratio, 2)}:1, target ≥ 4.5:1",
        })


def _hex_to_rgb(hex_color):
    hex_color = hex_color.lstrip("#")
    if len(hex_color) == 3:
        hex_color = ''.join(c * 2 for c in hex_color)
    return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))


def _calculate_contrast(rgb1, rgb2):
    def _relative_luminance(rgb):
        r, g, b = rgb
        r, g, b = r/255, g/255, b/255
        r = r/12.92 if r <= 0.03928 else ((r+0.055)/1.055)**2.4
        g = g/12.92 if g <= 0.03928 else ((g+0.055)/1.055)**2.4
        b = b/12.92 if b <= 0.03928 else ((b+0.055)/1.055)**2.4
        return 0.2126*r + 0.7152*g + 0.0722*b
    l1 = _relative_luminance(rgb1)
    l2 = _relative_luminance(rgb2)
    return (max(l1, l2) + 0.05) / (min(l1, l2) + 0.05)
