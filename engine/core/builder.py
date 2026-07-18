"""engine/core/builder.py — Build Engine

Full/incremental/debug mode building.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from .config_loader import ConfigLoader
from .incremental_builder import IncrementalBuilder
from .utils import (
    clean_dir,
    copy_tree,
    dump_json,
    echo,
    ensure_dir,
    error,
    header,
    info,
    load_yaml,
    project_root,
    site_path,
    success,
    warn,
)


class Builder:
    """Website build engine"""

    def __init__(
        self,
        site_name: str,
        config: dict | None = None,
        debug: bool = False,
        no_ai: bool = False,
        dry_run: bool = False,
    ):
        self.site_name = site_name
        self.site_dir = site_path(site_name)
        if not self.site_dir.exists():
            raise FileNotFoundError(f"Site not found: {self.site_dir}")
        self.config = config or ConfigLoader(site=site_name).all()
        self.debug = debug
        self.no_ai = no_ai
        self.dry_run = dry_run

        self.content_dir = self.site_dir / "content"
        self.templates_dir = self.site_dir / "templates"
        self.output_dir = self.site_dir / self.config.get("build", {}).get("output_dir", "output")
        self.cache_dir = self.site_dir / ".sitecreat" / "cache"

        # Default language list
        site_cfg = self.config.get("site", {})
        self.languages = site_cfg.get("languages", ["en"])
        self.default_lang = site_cfg.get("default_language", "en")

        self.incremental = IncrementalBuilder(self.cache_dir, self.languages)

    # ----------------------------------------
    # Build Entry
    # ----------------------------------------

    def build(
        self,
        incremental: bool = False,
        force: bool = False,
        from_migration: bool = False,
        lang: str | None = None,
        page: str | None = None,
    ) -> dict:
        """Build website"""
        header(f"Building site {self.site_name}")

        if force:
            incremental = False
            info("Force full rebuild")

        if self.dry_run:
            warn("Dry run mode: no actual writes")

        # 1. Detect changes (incremental mode)
        changes = {"added": [], "modified": [], "deleted": [], "unchanged": []}
        affected: set[str] = set()
        if incremental:
            info("Detecting file changes...")
            changes = self.incremental.detect_changes(self.content_dir)
            affected = self.incremental.get_affected_outputs(changes)
            if "*" in affected:
                info("Template/config changes detected, triggering full rebuild")
                incremental = False
                affected = set()
            else:
                success(
                    f"Changes: +{len(changes['added'])} ~{len(changes['modified'])} "
                    f"-{len(changes['deleted'])} ={len(changes['unchanged'])}"
                )

        # 2. Prepare output directory
        if not incremental:
            if self.dry_run:
                info(f"[Dry run] Would clean {self.output_dir}")
            else:
                if self.output_dir.exists():
                    clean_dir(self.output_dir)
                ensure_dir(self.output_dir)

        # 3. Collect content
        content = self._collect_content(lang)
        info(f"Collected {sum(len(v) for v in content.values())} content items")

        # 4. Build pages
        target_langs = [lang] if lang else self.languages
        built_pages = 0
        for l in target_langs:
            built_pages += self._build_language(l, content, incremental, affected, page)

        # 5. Copy static assets
        if not incremental:
            self._copy_assets()

        # 6. Generate SEO files
        if not incremental or affected:
            self._generate_seo_files(content)

        # 7. Generate report
        report = self.incremental.build_report(changes, affected)
        report["site"] = self.site_name
        report["languages"] = target_langs
        report["built_pages"] = built_pages
        report["timestamp"] = datetime.now().isoformat(timespec="seconds")
        report["mode"] = "incremental" if incremental else "full"

        dump_json(report, self.cache_dir / "last_build_report.json")
        success(f"Build complete: {built_pages} pages, mode={'incremental' if incremental else 'full'}")
        return report

    # ----------------------------------------
    # Collect Content
    # ----------------------------------------

    def _collect_content(self, lang: str | None = None) -> dict[str, list[dict]]:
        """Collect all content"""
        result: dict[str, list[dict]] = {
            "pages": [],
            "products": [],
            "blog": [],
            "solutions": [],
            "news": [],
        }
        if not self.content_dir.exists():
            return result

        type_dirs = {
            "pages": "pages",
            "products": "products",
            "blog": "blog",
            "solutions": "solutions",
            "news": "news",
        }
        for content_type, dir_name in type_dirs.items():
            type_dir = self.content_dir / dir_name
            if not type_dir.exists():
                continue
            for f in sorted(type_dir.iterdir()):
                if f.is_file() and f.suffix in (".yaml", ".yml", ".md", ".markdown"):
                    item = self._load_content_file(f)
                    if item:
                        result[content_type].append(item)
        return result

    def _load_content_file(self, filepath: Path) -> dict | None:
        """Load single content file"""
        try:
            if filepath.suffix in (".yaml", ".yml"):
                data = load_yaml(filepath)
            elif filepath.suffix in (".md", ".markdown"):
                text = filepath.read_text(encoding="utf-8")
                # Simple front-matter parsing
                if text.startswith("---"):
                    parts = text.split("---", 2)
                    if len(parts) >= 3:
                        data = load_yaml(parts[1]) or {}
                        data["body"] = parts[2].strip()
                    else:
                        data = {"body": text, "title": filepath.stem}
                else:
                    data = {"body": text, "title": filepath.stem}
            else:
                return None

            data.setdefault("slug", filepath.stem)
            data.setdefault("title", filepath.stem)
            data.setdefault("source_file", str(filepath))
            return data
        except Exception as e:
            warn(f"Failed to load content file {filepath}: {e}")
            return None

    # ----------------------------------------
    # Build Single Language
    # ----------------------------------------

    def _build_language(
        self,
        lang: str,
        content: dict[str, list[dict]],
        incremental: bool,
        affected: set[str],
        page_filter: str | None,
    ) -> int:
        """Build single language version"""
        lang_dir = self.output_dir / lang
        if not incremental:
            ensure_dir(lang_dir)

        built = 0
        # Home page
        if not page_filter or page_filter == "index":
            built += self._render_page(lang, "index.html", content)
        # Content pages
        for content_type, items in content.items():
            if not items:
                continue
            # List page
            list_slug = content_type if content_type != "pages" else None
            if list_slug and (not page_filter or page_filter == list_slug):
                built += self._render_list_page(lang, content_type, items)
            # Detail page
            for item in items:
                slug = item.get("slug", "")
                if page_filter and page_filter != slug:
                    continue
                built += self._render_detail_page(lang, content_type, item)
        return built

    def _render_page(self, lang: str, filename: str, content: dict, **ctx) -> int:
        """Render single page"""
        if self.dry_run:
            info(f"[Dry run] Render {lang}/{filename}")
            return 1
        out_file = self.output_dir / lang / filename
        out_file.parent.mkdir(parents=True, exist_ok=True)
        # Simplified rendering: write minimal HTML
        html = self._wrap_html(
            title=content.get("pages", [{}])[0].get("title", self.site_name) if content.get("pages") else self.site_name,
            body=f"<h1>{self.site_name}</h1><p>Language: {lang}</p>",
            lang=lang,
        )
        out_file.write_text(html, encoding="utf-8")
        return 1

    def _render_list_page(self, lang: str, content_type: str, items: list[dict]) -> int:
        if self.dry_run:
            info(f"[Dry run] Render list {lang}/{content_type}/index.html")
            return 1
        out_file = self.output_dir / lang / content_type / "index.html"
        out_file.parent.mkdir(parents=True, exist_ok=True)
        item_html = "\n".join(
            f'<li><a href="/{lang}/{content_type}/{it.get("slug", "")}/">{it.get("title", "")}</a></li>'
            for it in items
        )
        html = self._wrap_html(
            title=f"{content_type} - {self.site_name}",
            body=f"<h1>{content_type}</h1><ul>{item_html}</ul>",
            lang=lang,
        )
        out_file.write_text(html, encoding="utf-8")
        return 1

    def _render_detail_page(self, lang: str, content_type: str, item: dict) -> int:
        if self.dry_run:
            info(f"[Dry run] Render detail {lang}/{content_type}/{item.get('slug', '')}/index.html")
            return 1
        slug = item.get("slug", "untitled")
        out_file = self.output_dir / lang / content_type / slug / "index.html"
        out_file.parent.mkdir(parents=True, exist_ok=True)
        body = item.get("body", "")
        title = item.get("title", slug)
        html = self._wrap_html(
            title=f"{title} - {self.site_name}",
            body=f"<h1>{title}</h1><div>{body}</div>",
            lang=lang,
        )
        out_file.write_text(html, encoding="utf-8")
        return 1

    # ----------------------------------------
    # Helpers
    # ----------------------------------------

    def _wrap_html(self, title: str, body: str, lang: str = "en") -> str:
        return (
            "<!DOCTYPE html>\n"
            f'<html lang="{lang}">\n<head>\n'
            '<meta charset="UTF-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1.0">\n'
            f"<title>{title}</title>\n"
            f'<meta name="description" content="{title} - Industrial automation solutions and power modules from ModulesLink">\n'
            '<meta name="theme-color" content="#1a73e8">\n'
            '<link rel="canonical" href="https://www.moduleslink.com">\n'
            "</head>\n<body>\n"
            f"<main>{body}</main>\n"
            "</body>\n</html>\n"
        )

    def _copy_assets(self) -> None:
        """Copy static assets"""
        assets_src = self.site_dir / "assets"
        if assets_src.exists() and not self.dry_run:
            target = self.output_dir / "assets"
            count = copy_tree(assets_src, target, overwrite=True)
            info(f"Copied {count} asset files")

    def _generate_seo_files(self, content: dict[str, list[dict]]) -> None:
        """Generate SEO files"""
        if self.dry_run:
            info("[Dry run] Would generate sitemap.xml / robots.txt")
            return
        # robots.txt
        domain = self.config.get("site", {}).get("domain", "")
        robots = f"User-agent: *\nAllow: /\nSitemap: https://{domain}/sitemap.xml\n"
        (self.output_dir / "robots.txt").write_text(robots, encoding="utf-8")

        # sitemap.xml
        urls = [f"https://{domain}/"]
        for lang in self.languages:
            for content_type, items in content.items():
                if content_type == "pages":
                    continue
                for item in items:
                    slug = item.get("slug", "")
                    urls.append(f"https://{domain}/{lang}/{content_type}/{slug}/")
        url_xml = "\n".join(
            f"  <url><loc>{u}</loc></url>" for u in urls
        )
        sitemap = (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            f"{url_xml}\n"
            "</urlset>\n"
        )
        (self.output_dir / "sitemap.xml").write_text(sitemap, encoding="utf-8")
