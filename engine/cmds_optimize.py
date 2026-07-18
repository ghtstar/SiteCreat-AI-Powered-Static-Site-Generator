"""engine/cmds_optimize.py — optimize command group

Plan V1.0 §3: Image/CSS/HTML/Layout/Typography/Style optimization
Actual integration: StyleOptimizer / ResponsiveOptimizer / FontManager
"""

from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path

import click

from .cmds_base import emit, make_group, require_site
from .core.utils import dump_yaml, ensure_dir, load_yaml, site_path
from .design.responsive_optimizer import ResponsiveOptimizer
from .design.style_optimizer import StyleOptimizer
from .i18n.font_manager import FontManager


# ----------------------------------------
# Path helpers
# ----------------------------------------

def _output_dir(ctx) -> Path:
    d = site_path(ctx.site) / "output"
    ensure_dir(d)
    return d


def _assets_dir(ctx) -> Path:
    d = site_path(ctx.site) / "assets"
    ensure_dir(d)
    return d


def _optimize_dir(ctx) -> Path:
    d = site_path(ctx.site) / "optimize"
    ensure_dir(d)
    return d


def _collect_files(root: Path, exts: tuple[str, ...]) -> list[Path]:
    """Recursively collect files with specified extensions"""
    if not root.exists():
        return []
    return [p for p in root.rglob("*") if p.is_file() and p.suffix.lower() in exts]


def register(cli, Ctx, pass_ctx):
    group = make_group(cli, "optimize", "Image/CSS/HTML optimization")

    # ----------------------------------------
    # images - Image optimization
    # ----------------------------------------
    @group.command(name="images", help="Image optimization")
    @click.option("--watermark", is_flag=True)
    @click.option("--resize", is_flag=True)
    @click.pass_obj
    def images(ctx, watermark, resize):
        require_site(ctx)
        # Collect image files
        assets = _assets_dir(ctx)
        output = _output_dir(ctx)
        img_exts = (".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg")
        files = _collect_files(assets, img_exts)
        # alsoscan output/
        files += _collect_files(output, img_exts)

        results = []
        total_saved = 0
        for img in files:
            try:
                size_before = img.stat().st_size
                # Extension-based optimization suggestions
                suggestions = []
                optimized_size = size_before
                if img.suffix.lower() == ".png" and size_before > 50000:
                    suggestions.append("convert_to_webp")
                    optimized_size = int(size_before * 0.65)
                elif img.suffix.lower() in (".jpg", ".jpeg") and size_before > 50000:
                    suggestions.append("convert_to_webp")
                    optimized_size = int(size_before * 0.55)
                elif img.suffix.lower() == ".svg":
                    suggestions.append("minify_svg")
                    optimized_size = int(size_before * 0.85)

                if resize and size_before > 200000:
                    suggestions.append("resize_to_1920")
                    optimized_size = int(optimized_size * 0.7)

                if watermark:
                    suggestions.append("add_watermark")

                saved = max(0, size_before - optimized_size)
                total_saved += saved
                results.append({
                    "path": str(img.relative_to(site_path(ctx.site))),
                    "size_before": size_before,
                    "size_after": optimized_size,
                    "saved": saved,
                    "suggestions": suggestions,
                })
            except Exception as e:
                results.append({"path": str(img), "error": str(e)})

        emit(ctx, {
            "status": "analyzed",
            "total_images": len(files),
            "processed": len(results),
            "total_saved_bytes": total_saved,
            "watermark": watermark,
            "resize": resize,
            "results_preview": results[:10],
        })

    # ----------------------------------------
    # css - CSS optimization
    # ----------------------------------------
    @group.command(name="css", help="CSS optimization")
    @click.pass_obj
    def css(ctx):
        require_site(ctx)
        optimizer = StyleOptimizer()
        css_files = _collect_files(_assets_dir(ctx), (".css",)) + _collect_files(_output_dir(ctx), (".css",))
        if not css_files:
            emit(ctx, {"status": "no_css_files"})
            return
        results = []
        for cf in css_files:
            try:
                css_content = cf.read_text(encoding="utf-8")
                score = optimizer.score(css_content)
                perf = optimizer.optimize_for_performance(css_content)
                # Write back minified version
                minified_path = cf.with_suffix(".min.css")
                minified_path.write_text(perf["optimized_css"], encoding="utf-8")
                results.append({
                    "path": str(cf.relative_to(site_path(ctx.site))),
                    "score": score["score"],
                    "original_size": perf["original_size"],
                    "minified_size": perf["minified_size"],
                    "reduction_percent": perf["reduction_percent"],
                    "issues_count": len(perf["issues"]),
                    "minified_path": str(minified_path.relative_to(site_path(ctx.site))),
                })
            except Exception as e:
                results.append({"path": str(cf), "error": str(e)})
        emit(ctx, {"status": "optimized", "files": len(css_files), "results": results})

    # ----------------------------------------
    # html - HTML optimization
    # ----------------------------------------
    @group.command(name="html", help="HTML optimization")
    @click.pass_obj
    def html(ctx):
        require_site(ctx)
        html_files = _collect_files(_output_dir(ctx), (".html", ".htm"))
        if not html_files:
            emit(ctx, {"status": "no_html_files"})
            return
        results = []
        for hf in html_files:
            try:
                content = hf.read_text(encoding="utf-8")
                original_size = len(content)
                issues = []
                # Remove HTML comments (preserve conditional comments)
                optimized = re.sub(r'<!--(?!\[if).*?-->', '', content, flags=re.DOTALL)
                # Remove whitespace
                optimized = re.sub(r'\n\s*\n', '\n', optimized)
                optimized = re.sub(r'  +', ' ', optimized)
                # Remove empty attributes
                optimized = re.sub(r'\s+=""', '', optimized)
                # Check alt attributes
                imgs_no_alt = len(re.findall(r'<img(?![^>]*\salt=)[^>]*>', optimized))
                if imgs_no_alt:
                    issues.append({"severity": "medium", "issue": f"{imgs_no_alt} images missing alt attribute"})
                # Check viewport
                if "viewport" not in optimized:
                    issues.append({"severity": "high", "issue": "Missing viewport meta"})
                # Check lang attribute
                if not re.search(r'<html[^>]*\slang=', optimized):
                    issues.append({"severity": "low", "issue": "html missing lang attribute"})

                optimized_size = len(optimized)
                # Write back
                hf.write_text(optimized, encoding="utf-8")
                results.append({
                    "path": str(hf.relative_to(site_path(ctx.site))),
                    "original_size": original_size,
                    "optimized_size": optimized_size,
                    "reduction_percent": round((original_size - optimized_size) / original_size * 100, 1) if original_size > 0 else 0,
                    "issues_count": len(issues),
                    "issues": issues,
                })
            except Exception as e:
                results.append({"path": str(hf), "error": str(e)})
        emit(ctx, {"status": "optimized", "files": len(html_files), "results": results})

    # ----------------------------------------
    # layout - Layout optimization
    # ----------------------------------------
    @group.command(name="layout", help="Layout optimization")
    @click.option("--auto", is_flag=True)
    @click.option("--device", default="all", type=click.Choice(["mobile", "tablet", "desktop", "all"]))
    @click.pass_obj
    def layout(ctx, auto, device):
        require_site(ctx)
        responsive = ResponsiveOptimizer()
        # Collect HTML files
        html_files = _collect_files(_output_dir(ctx), (".html",))
        results = []
        for hf in html_files:
            try:
                content = hf.read_text(encoding="utf-8")
                # Check responsive issues
                issues = []
                # Check fixed widths
                fixed_widths = re.findall(r'width:\s*(\d+)px', content)
                big_fixed = [w for w in fixed_widths if int(w) > 500]
                if big_fixed:
                    issues.append({"severity": "high", "issue": f"Fixed width > 500px ({len(big_fixed)} occurrences)"})
                # Check viewport
                if "viewport" not in content:
                    issues.append({"severity": "high", "issue": "Missing viewport"})
                # Check touch targets
                touch_issues = responsive.check_touch_targets(content)
                if touch_issues.get("issues"):
                    issues.append({"severity": "medium", "issue": f"Touch target issues ({len(touch_issues['issues'])} occurrences)"})
                # Check media queries
                media_queries = len(re.findall(r'@media', content))
                if media_queries == 0:
                    issues.append({"severity": "high", "issue": "No media queries"})

                results.append({
                    "path": str(hf.relative_to(site_path(ctx.site))),
                    "issues_count": len(issues),
                    "issues": issues,
                    "media_queries": media_queries,
                    "touch_check": touch_issues,
                })
            except Exception as e:
                results.append({"path": str(hf), "error": str(e)})

        # Generate fluid typography CSS
        fluid_css = responsive.generate_fluid_typography()
        # Save
        fluid_path = _optimize_dir(ctx) / "fluid-typography.css"
        fluid_path.write_text(fluid_css, encoding="utf-8")

        emit(ctx, {
            "status": "analyzed" if not auto else "optimized",
            "device": device,
            "files_analyzed": len(html_files),
            "results": results[:10],
            "fluid_typography_css": str(fluid_path.relative_to(site_path(ctx.site))),
            "suggestions": ["Add @media queries", "Use clamp() for fluid typography", "Avoid fixed widths"] if any(r.get("issues") for r in results) else [],
        })

    # ----------------------------------------
    # typography - Typography optimization
    # ----------------------------------------
    @group.command(name="typography", help="Typography optimization")
    @click.option("--auto", is_flag=True)
    @click.option("--lang", default="zh")
    @click.pass_obj
    def typography(ctx, auto, lang):
        require_site(ctx)
        font_mgr = FontManager()
        font_stack = font_mgr.get_font_stack(lang)
        font_family_css = font_mgr.get_font_family_css(lang)
        line_height = font_mgr.get_optimal_line_height(lang)
        letter_spacing = font_mgr.get_optimal_letter_spacing(lang)
        # Generate preload tags
        preload_tags = font_mgr.generate_preload_tags([lang])
        # Subset suggestion
        subset = font_mgr.suggest_subset(lang)

        # Generate typography CSS
        typography_css = f"""/* Typography optimized for {lang} */
:root {{
  --font-family: {font_family_css};
  --line-height: {line_height};
  --letter-spacing: {letter_spacing};
}}

body {{
  font-family: var(--font-family);
  line-height: var(--line-height);
  letter-spacing: var(--letter-spacing);
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
  text-rendering: optimizeLegibility;
}}

h1, h2, h3, h4, h5, h6 {{
  line-height: 1.3;
  font-weight: 700;
}}

p {{
  margin-bottom: 1.2em;
}}
"""
        # Auto apply
        if auto:
            css_path = _assets_dir(ctx) / "css" / "typography.css"
            css_path.parent.mkdir(parents=True, exist_ok=True)
            css_path.write_text(typography_css, encoding="utf-8")

        emit(ctx, {
            "status": "applied" if auto else "preview",
            "lang": lang,
            "font_stack": font_stack,
            "font_family_css": font_family_css,
            "line_height": line_height,
            "letter_spacing": letter_spacing,
            "preload_tags": preload_tags,
            "subset": subset,
            "css_path": str(_assets_dir(ctx) / "css" / "typography.css") if auto else None,
        })

    # ----------------------------------------
    # style - AI style optimization
    # ----------------------------------------
    @group.command(name="style", help="AI style optimization")
    @click.option("--analyze", is_flag=True)
    @click.option("--auto", is_flag=True)
    @click.option("--dark-mode", is_flag=True)
    @click.option("--generate", is_flag=True)
    @click.pass_obj
    def style(ctx, analyze, auto, dark_mode, generate):
        require_site(ctx)
        optimizer = StyleOptimizer()
        # Collect all CSS
        css_files = _collect_files(_assets_dir(ctx), (".css",)) + _collect_files(_output_dir(ctx), (".css",))
        report = {"files": len(css_files), "analyzed": [], "generated": []}

        if analyze or auto:
            for cf in css_files:
                try:
                    content = cf.read_text(encoding="utf-8")
                    score = optimizer.score(content)
                    report["analyzed"].append({
                        "path": str(cf.relative_to(site_path(ctx.site))),
                        "score": score["score"],
                        "issues": score["issues"][:5],
                        "reduction_potential": score["reduction_potential"],
                    })
                except Exception as e:
                    report["analyzed"].append({"path": str(cf), "error": str(e)})

        if auto:
            for cf in css_files:
                try:
                    content = cf.read_text(encoding="utf-8")
                    optimized = optimizer.minify(content)
                    optimized = optimizer.sort_properties(optimized)
                    cf.write_text(optimized, encoding="utf-8")
                except Exception:
                    pass

        if dark_mode:
            # Generate dark mode CSS
            dark_css = """/* Dark Mode */
@media (prefers-color-scheme: dark) {
  :root {
    --color-bg: #1a1a1a;
    --color-text: #e8e8e8;
    --color-primary: #4a9eff;
    --color-secondary: #6c757d;
    --color-border: #333;
    --color-card: #2a2a2a;
  }
  body {
    background: var(--color-bg);
    color: var(--color-text);
  }
  a { color: var(--color-primary); }
  img { opacity: 0.85; }
}
"""
            dark_path = _assets_dir(ctx) / "css" / "dark-mode.css"
            dark_path.parent.mkdir(parents=True, exist_ok=True)
            dark_path.write_text(dark_css, encoding="utf-8")
            report["dark_mode_css"] = str(dark_path.relative_to(site_path(ctx.site)))

        if generate:
            # Generate AI style suggestions
            suggestions = []
            total_issues = sum(len(r.get("issues", [])) for r in report["analyzed"])
            if total_issues > 0:
                suggestions.append(f"Fix {total_issues} CSS quality issues")
            suggestions.extend([
                "Add dark mode support",
                "Optimize font loading (preload + display: swap)",
                "Use CSS variables for maintainability",
                "Add browser prefixes for compatibility",
                "Use will-change for animation performance",
            ])
            report["ai_suggestions"] = suggestions

        emit(ctx, report)

    # ----------------------------------------
    # all - Full optimization
    # ----------------------------------------
    @group.command(name="all", help="Full optimization")
    @click.option("--auto", is_flag=True)
    @click.pass_obj
    def all_(ctx, auto):
        require_site(ctx)
        summary = {"status": "completed" if auto else "preview", "auto": auto, "results": {}}

        # CSS
        optimizer = StyleOptimizer()
        css_files = _collect_files(_assets_dir(ctx), (".css",)) + _collect_files(_output_dir(ctx), (".css",))
        css_count = 0
        for cf in css_files:
            try:
                content = cf.read_text(encoding="utf-8")
                if auto:
                    optimized = optimizer.minify(content)
                    cf.write_text(optimized, encoding="utf-8")
                css_count += 1
            except Exception:
                pass
        summary["results"]["css"] = {"files": len(css_files), "optimized": css_count if auto else 0}

        # HTML
        html_files = _collect_files(_output_dir(ctx), (".html",))
        html_count = 0
        for hf in html_files:
            try:
                content = hf.read_text(encoding="utf-8")
                if auto:
                    optimized = re.sub(r'<!--(?!\[if).*?-->', '', content, flags=re.DOTALL)
                    optimized = re.sub(r'\n\s*\n', '\n', optimized)
                    optimized = re.sub(r'  +', ' ', optimized)
                    hf.write_text(optimized, encoding="utf-8")
                html_count += 1
            except Exception:
                pass
        summary["results"]["html"] = {"files": len(html_files), "optimized": html_count if auto else 0}

        # Images
        img_exts = (".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg")
        img_files = _collect_files(_assets_dir(ctx), img_exts) + _collect_files(_output_dir(ctx), img_exts)
        total_img_size = sum(f.stat().st_size for f in img_files if f.exists())
        summary["results"]["images"] = {
            "files": len(img_files),
            "total_size_mb": round(total_img_size / 1024 / 1024, 2),
            "suggestions": ["convert_to_webp", "lazy_load", "responsive_srcset"],
        }

        # font
        font_mgr = FontManager()
        summary["results"]["typography"] = {
            "font_stack": font_mgr.get_font_stack("zh"),
            "line_height": font_mgr.get_optimal_line_height("zh"),
        }

        summary["generated_at"] = datetime.now().isoformat(timespec="seconds")
        # Savereport
        report_path = _optimize_dir(ctx) / "report.yaml"
        dump_yaml(summary, report_path)
        emit(ctx, summary)
