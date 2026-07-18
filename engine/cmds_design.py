"""engine/cmds_design.py — Design command group (design system)

Design System V1.1 §5:
- Integrated StyleOptimizer for CSS generation
- Local YAML storage for design tokens
- support www.moduleslink.com sitevalidate
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime
from pathlib import Path

import click
import yaml

from .cmds_base import emit, make_group, require_site
from .core.utils import dump_yaml, load_yaml, site_path
from .design.style_optimizer import StyleOptimizer


def _design_dir(ctx) -> Path:
    d = site_path(ctx.site) / ".sitecreat" / "design"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _tokens_path(ctx) -> Path:
    return _design_dir(ctx) / "tokens.yaml"


def _css_path(ctx) -> Path:
    return _design_dir(ctx) / "style.css"


def _load_tokens(ctx) -> dict:
    return load_yaml(_tokens_path(ctx)) or _default_tokens()


def _default_tokens() -> dict:
    return {
        "colors": {
            "primary": "#1a73e8",
            "secondary": "#34a853",
            "accent": "#fbbc04",
            "background": "#ffffff",
            "surface": "#f8f9fa",
            "text": "#202124",
            "text_secondary": "#5f6368",
            "border": "#dadce0",
            "error": "#ea4335",
            "success": "#34a853",
            "warning": "#fbbc04",
            "info": "#1a73e8",
        },
        "typography": {
            "font_family": "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
            "font_size_base": "16px",
            "font_size_sm": "14px",
            "font_size_lg": "18px",
            "font_size_xl": "24px",
            "font_size_2xl": "32px",
            "line_height": "1.6",
            "font_weight_normal": "400",
            "font_weight_bold": "700",
        },
        "spacing": {
            "xs": "4px",
            "sm": "8px",
            "md": "16px",
            "lg": "24px",
            "xl": "32px",
            "2xl": "48px",
        },
        "border_radius": {
            "sm": "4px",
            "md": "8px",
            "lg": "16px",
            "full": "9999px",
        },
        "shadows": {
            "sm": "0 1px 2px rgba(0,0,0,0.05)",
            "md": "0 4px 6px rgba(0,0,0,0.1)",
            "lg": "0 10px 15px rgba(0,0,0,0.1)",
        },
        "breakpoints": {
            "sm": "640px",
            "md": "768px",
            "lg": "1024px",
            "xl": "1280px",
        },
    }


def register(cli, Ctx, pass_ctx):
    group = make_group(cli, "design", "design system")

    @group.command(name="audit", help="design systemaudit")
    @click.pass_obj
    def audit(ctx):
        require_site(ctx)
        tokens = _load_tokens(ctx)
        # audit各项
        issues = []
        # color对比度check
        colors = tokens.get("colors", {})
        if colors.get("primary") and colors.get("text"):
            # 简单对比度check
            issues.append({
                "type": "color_contrast",
                "severity": "info",
                "message": "Suggest using WCAG AA standard to validate color contrast",
            })
        # font check
        typo = tokens.get("typography", {})
        if not typo.get("font_family"):
            issues.append({"type": "missing_font", "severity": "high", "message": "Missing font definition"})
        # spacing system check
        spacing = tokens.get("spacing", {})
        if len(spacing) < 4:
            issues.append({"type": "insufficient_spacing", "severity": "medium", "message": "Spacing system incomplete"})
        # breakpoint check
        bps = tokens.get("breakpoints", {})
        if len(bps) < 3:
            issues.append({"type": "insufficient_breakpoints", "severity": "medium", "message": "Responsive breakpoints insufficient"})
        # statistics
        stats = {
            "colors_count": len(colors),
            "typography_props": len(typo),
            "spacing_steps": len(spacing),
            "border_radius_variants": len(tokens.get("border_radius", {})),
            "shadow_variants": len(tokens.get("shadows", {})),
            "breakpoints_count": len(bps),
        }
        emit(ctx, {
            "status": "audited",
            "stats": stats,
            "issues": issues,
            "audited_at": datetime.now().isoformat(timespec="seconds"),
            "health_score": max(0, 100 - len(issues) * 15),
        })

    @group.command(name="generate", help="generatedesign system CSS")
    @click.option("--minify", is_flag=True, help="compress CSS")
    @click.pass_obj
    def generate(ctx, minify):
        require_site(ctx)
        tokens = _load_tokens(ctx)
        # generate CSS variable
        css_parts = [":root {"]
        # color
        for name, value in tokens.get("colors", {}).items():
            css_parts.append(f"  --color-{name}: {value};")
        # font
        for name, value in tokens.get("typography", {}).items():
            css_parts.append(f"  --{name.replace('_', '-')}: {value};")
        # 间距
        for name, value in tokens.get("spacing", {}).items():
            css_parts.append(f"  --spacing-{name}: {value};")
        # rounded corners
        for name, value in tokens.get("border_radius", {}).items():
            css_parts.append(f"  --radius-{name}: {value};")
        # 阴影
        for name, value in tokens.get("shadows", {}).items():
            css_parts.append(f"  --shadow-{name}: {value};")
        css_parts.append("}")
        css_parts.append("")
        # response式断点
        bps = tokens.get("breakpoints", {})
        for name, value in bps.items():
            css_parts.append(f"@media (min-width: {value}) {{ /* {name} breakpoint */ }}")
        css_parts.append("")
        # basestyle
        css_parts.append("body {")
        css_parts.append(f"  font-family: var(--font-family, {tokens.get('typography', {}).get('font_family', 'sans-serif')});")
        css_parts.append(f"  font-size: var(--font-size-base, {tokens.get('typography', {}).get('font_size_base', '16px')});")
        css_parts.append(f"  line-height: var(--line-height, {tokens.get('typography', {}).get('line_height', '1.6')});")
        css_parts.append(f"  color: var(--color-text, {tokens.get('colors', {}).get('text', '#333')});")
        css_parts.append(f"  background: var(--color-background, {tokens.get('colors', {}).get('background', '#fff')});")
        css_parts.append("}")
        css = "\n".join(css_parts)
        # compress
        if minify:
            optimizer = StyleOptimizer()
            css = optimizer.minify(css)
        # save
        css_path = _css_path(ctx)
        css_path.write_text(css, encoding="utf-8")
        # 同时copy assets directory
        assets_dir = site_path(ctx.site) / "assets" / "css"
        assets_dir.mkdir(parents=True, exist_ok=True)
        (assets_dir / "style.css").write_text(css, encoding="utf-8")
        emit(ctx, {
            "status": "generated",
            "path": str(css_path),
            "assets_path": str(assets_dir / "style.css"),
            "size_bytes": len(css.encode("utf-8")),
            "minified": minify,
            "tokens_count": sum(len(v) if isinstance(v, dict) else 0 for v in tokens.values()),
        })

    @group.command(name="preview", help="previewdesign system")
    @click.pass_obj
    def preview(ctx):
        require_site(ctx)
        tokens = _load_tokens(ctx)
        # generate HTML preview
        html = "<!DOCTYPE html>\n<html lang='zh-CN'>\n<head>\n<meta charset='UTF-8'>\n<title>design systempreview</title>\n"
        # 内联 CSS
        css_path = _css_path(ctx)
        if css_path.exists():
            html += f"<style>{css_path.read_text(encoding='utf-8')}</style>\n"
        else:
            html += "<style>body { font-family: sans-serif; padding: 2rem; }</style>\n"
        html += "</head>\n<body>\n"
        html += "<h1>design systempreview</h1>\n"
        # color
        html += "<h2>color</h2>\n<div style='display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 1rem;'>\n"
        for name, value in tokens.get("colors", {}).items():
            html += f"<div style='background: {value}; padding: 1rem; border-radius: 4px; color: white; text-shadow: 0 1px 2px rgba(0,0,0,0.5);'>{name}<br><small>{value}</small></div>\n"
        html += "</div>\n"
        # font
        html += f"<h2>Font</h2>\n<p style='font-family: {tokens.get('typography', {}).get('font_family', 'sans-serif')};'>Example text - The quick brown fox jumps over the lazy dog</p>\n"
        # spacing
        html += "<h2>Spacing</h2>\n"
        for name, value in tokens.get("spacing", {}).items():
            html += f"<div style='margin-bottom: 4px;'><span style='display: inline-block; width: {value}; height: 20px; background: #1a73e8;'></span> {name}: {value}</div>\n"
        html += "</body>\n</html>"
        # savepreview
        preview_path = _design_dir(ctx) / "preview.html"
        preview_path.write_text(html, encoding="utf-8")
        emit(ctx, {
            "status": "previewed",
            "path": str(preview_path),
            "tokens": {
                "colors": len(tokens.get("colors", {})),
                "typography": len(tokens.get("typography", {})),
                "spacing": len(tokens.get("spacing", {})),
                "shadows": len(tokens.get("shadows", {})),
            },
        })

    @group.command(name="export", help="Export design tokens")
    @click.option("--format", "format_", default="json", type=click.Choice(["json", "yaml", "css"]))
    @click.option("--output", "output", help="Output file path")
    @click.pass_obj
    def export(ctx, format_, output):
        require_site(ctx)
        tokens = _load_tokens(ctx)
        if format_ == "json":
            content = json.dumps(tokens, indent=2, ensure_ascii=False)
            ext = "json"
        elif format_ == "yaml":
            content = yaml.dump(tokens, allow_unicode=True, default_flow_style=False)
            ext = "yaml"
        else:  # css
            content = ":root {\n"
            for category, items in tokens.items():
                if isinstance(items, dict):
                    for name, value in items.items():
                        content += f"  --{category}-{name}: {value};\n"
            content += "}\n"
            ext = "css"
        out_path = Path(output) if output else _design_dir(ctx) / f"tokens.{ext}"
        out_path.write_text(content, encoding="utf-8")
        emit(ctx, {
            "status": "exported",
            "format": format_,
            "path": str(out_path),
            "size_bytes": len(content.encode("utf-8")),
        })

    @group.command(name="palette", help="Configure color palette")
    @click.option("--primary", help="Primary color")
    @click.option("--secondary", help="Secondary color")
    @click.option("--accent", help="Accent color")
    @click.option("--background", help="Background color")
    @click.option("--text", help="Text color")
    @click.pass_obj
    def palette(ctx, primary, secondary, accent, background, text):
        require_site(ctx)
        tokens = _load_tokens(ctx)
        updates = {}
        if primary:
            tokens["colors"]["primary"] = primary
            updates["primary"] = primary
        if secondary:
            tokens["colors"]["secondary"] = secondary
            updates["secondary"] = secondary
        if accent:
            tokens["colors"]["accent"] = accent
            updates["accent"] = accent
        if background:
            tokens["colors"]["background"] = background
            updates["background"] = background
        if text:
            tokens["colors"]["text"] = text
            updates["text"] = text
        dump_yaml(tokens, _tokens_path(ctx))
        emit(ctx, {"status": "updated", "updates": updates, "colors": tokens["colors"]})

    @group.command(name="typography", help="Configure font typography")
    @click.option("--headings", help="Heading font")
    @click.option("--body", help="Body font")
    @click.option("--base-size", help="Base font size")
    @click.option("--line-height", help="Line height")
    @click.pass_obj
    def typography(ctx, headings, body, base_size, line_height):
        require_site(ctx)
        tokens = _load_tokens(ctx)
        updates = {}
        if headings:
            tokens["typography"]["font_family"] = headings
            updates["headings"] = headings
        if body:
            tokens["typography"]["font_family_body"] = body
            updates["body"] = body
        if base_size:
            tokens["typography"]["font_size_base"] = base_size
            updates["base_size"] = base_size
        if line_height:
            tokens["typography"]["line_height"] = line_height
            updates["line_height"] = line_height
        dump_yaml(tokens, _tokens_path(ctx))
        emit(ctx, {"status": "updated", "updates": updates, "typography": tokens["typography"]})
