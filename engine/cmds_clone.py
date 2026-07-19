"""engine/cmds_clone.py — Clone command group"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

import click

from .cmds_base import emit, make_group, require_site
from .core.utils import ensure_dir, site_path

try:
    from src.sitecreat.acquisition.sitemap_crawler import SitemapCrawler
    from src.sitecreat.acquisition.content_extractor import ContentExtractor
    from src.sitecreat.crud.content_crud import ContentCRUD
    from src.sitecreat.builder.site_builder import SiteBuilder
    HAS_CLONE_DEPENDENCIES = True
except ImportError:
    HAS_CLONE_DEPENDENCIES = False


def register(cli, Ctx, pass_ctx):
    group = make_group(cli, "clone", """
One-click site cloning from URL or local files

\b
Quick Start:
  sitecreat clone from-url --name <name> --url <url>
  sitecreat clone from-local --name <name> --path <path>

\b
Execution Flow for from-url:
  Step 1: Create site directory structure
  Step 2: Generate site configuration (config/site.yaml)
  Step 3: Crawl sitemap and extract content
  Step 4: Categorize content (products/blog/solutions/news/pages)
  Step 5: Build static site (unless --no-build)

\b
Execution Flow for from-local:
  Step 1: Create site directory structure
  Step 2: Copy local HTML/Markdown files
  Step 3: Extract content and categorize
  Step 4: Build static site (unless --no-build)

Available Commands:
  from-url   - Clone website from URL (requires sitemap)
  from-local - Clone from local HTML/Markdown files
  status     - Check clone status

\b
Options for from-url:
  --name       (required) - Site name to create
  --url        (required) - Target website URL
  --site-type             - Site type: industrial-b2b / blog / portfolio / e-commerce / landing
  --languages             - Comma-separated languages (e.g., en,zh,de)
  --no-build              - Skip auto build after cloning

Example:
  sitecreat clone from-url --name moduleslink --url https://www.moduleslink.com --languages en,zh,de,fr,es,ru,ar
""")

    @group.command(name="from-url", help="""
Create new site by crawling target website

\b
Execution Flow:
  Step 1: Create site directory structure (sites/<name>/config, content, templates, etc.)
  Step 2: Generate site configuration (config/site.yaml) with languages and settings
  Step 3: Crawl sitemap and extract page content
  Step 4: Categorize content into products/blog/solutions/news/pages
  Step 5: Build static site (skip with --no-build)

\b
Required Options:
  --name       (required) - Site name to create (e.g., moduleslink)
  --url        (required) - Target website URL (e.g., https://www.moduleslink.com)

\b
Optional Options:
  --site-type             - Site type: industrial-b2b / blog / portfolio / e-commerce / landing (default: industrial-b2b)
  --languages             - Comma-separated languages (e.g., en,zh,de,fr,es,ru,ar) (default: en)
  --no-build              - Skip auto build after cloning

Example:
  sitecreat clone from-url --name moduleslink --url https://www.moduleslink.com --languages en,zh,de,fr,es,ru,ar

Note: Target website must have sitemap_index.xml or sitemap.xml for crawling
""")
    @click.option("--name", required=True, help="New site name")
    @click.option("--url", required=True, help="Target website URL")
    @click.option("--site-type", default="industrial-b2b", help="Site type")
    @click.option("--languages", default="en", help="Language list (comma-separated)")
    @click.option("--no-build", is_flag=True, help="Skip auto build")
    @click.pass_obj
    def clone_from_url(ctx, name, url, site_type, languages, no_build):
        if not HAS_CLONE_DEPENDENCIES:
            emit(ctx, {"status": "error", "message": "Clone dependencies not available"})
            return

        result = {
            "action": "clone_from_url",
            "name": name,
            "url": url,
            "site_type": site_type,
            "languages": languages,
            "no_build": no_build,
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "status": "pending",
        }

        try:
            sites_base = os.environ.get("SITECREAT_SITES_DIR", "sites")
            site_dir = os.path.join(sites_base, name)

            if os.path.exists(site_dir):
                result["status"] = "error"
                result["message"] = f"Site already exists: {site_dir}"
                emit(ctx, result)
                return

            os.makedirs(site_dir, exist_ok=True)
            for subdir in ["config", "content/products", "content/blog", "content/solutions",
                           "content/news", "content/pages", "templates", "output",
                           "assets/css", "assets/js", "assets/images", "i18n/en", "design"]:
                os.makedirs(os.path.join(site_dir, subdir), exist_ok=True)

            lang_list = languages.split(",") if languages else ["en"]
            config = {
                "site_name": name,
                "site_url": f"https://{name}.com",
                "lang": lang_list[0],
                "languages": lang_list,
                "default_language": lang_list[0],
                "theme": site_type,
                "regions": ["global"],
                "default_region": "global",
                "source_url": url,
            }

            config_path = os.path.join(site_dir, "config", "site.yaml")
            import yaml
            with open(config_path, "w", encoding="utf-8") as f:
                yaml.dump(config, f, allow_unicode=True, default_flow_style=False, sort_keys=False)

            design_system = {
                "version": "2.0",
                "site": name,
                "colors": {
                    "primary": "#1A5F7A",
                    "primary-dark": "#0D3B4F",
                    "primary-light": "#2E8BB0",
                    "accent": "#F5A623",
                    "success": "#27AE60",
                    "warning": "#F39C12",
                    "danger": "#E74C3C",
                },
                "typography": {
                    "font-family": {
                        "heading": "'Inter', 'Noto Sans SC', sans-serif",
                        "body": "'Inter', 'Noto Sans SC', sans-serif",
                    },
                    "font-size": {"h1": "2.5rem", "h2": "2rem", "h3": "1.5rem", "body": "1rem"},
                    "line-height": 1.6,
                },
                "breakpoints": {"sm": 576, "md": 768, "lg": 992, "xl": 1200, "xxl": 1920},
            }
            design_path = os.path.join(site_dir, "design", "design-system.yaml")
            with open(design_path, "w", encoding="utf-8") as f:
                yaml.dump(design_system, f, allow_unicode=True, default_flow_style=False, sort_keys=False)

            crawler = SitemapCrawler(timeout=30, max_retries=3, delay=0.5)
            crawl_result = crawler.crawl(url, fetch_pages=True)

            crud = ContentCRUD(site_dir)
            saved_by_type = {t: 0 for t in ["product", "blog", "solution", "news", "page"]}
            skipped_count = 0

            for page in crawl_result.pages:
                content_type = page.get("type", "page")
                if content_type == "other":
                    continue

                path = urlparse(page["url"]).path
                slug = path.strip("/").replace("/", "-").replace(".html", "").replace(".htm", "") or "index"

                data = {
                    "slug": slug,
                    "title": page.get("title", slug),
                    "description": page.get("description", ""),
                    "content": page.get("content", ""),
                    "source_url": page.get("url", ""),
                    "status": "draft",
                    "tags": [],
                    "created_at": datetime.now().isoformat(timespec="seconds"),
                    "updated_at": datetime.now().isoformat(timespec="seconds"),
                }

                if content_type == "product":
                    data["specs"] = {}
                    data["features"] = []
                    data["images"] = [img["src"] for img in page.get("images", [])]
                elif content_type == "blog":
                    data["excerpt"] = page.get("description", "")[:200]
                    data["cover_image"] = page.get("images", [{}])[0].get("src", "") if page.get("images") else ""
                    data["reading_time"] = len(page.get("content", "")) // 500
                elif content_type == "solution":
                    data["industry"] = ""
                    data["benefits"] = []
                elif content_type == "news":
                    data["date"] = page.get("lastmod", "")

                try:
                    crud.create(content_type, data)
                    saved_by_type[content_type] += 1
                except FileExistsError:
                    try:
                        crud.update(content_type, slug, data)
                        saved_by_type[content_type] += 1
                    except Exception:
                        skipped_count += 1
                except Exception:
                    skipped_count += 1

            if not no_build:
                builder = SiteBuilder(site_dir)
                stats = builder.build(clean=True)
                result["pages_generated"] = stats.get("pages_generated", 0)

            result["status"] = "success"
            result["message"] = f"Site cloned successfully: {name}"
            result["urls_found"] = len(crawl_result.urls) if hasattr(crawl_result, 'urls') else 0
            result["pages_crawled"] = len(crawl_result.pages) if hasattr(crawl_result, 'pages') else 0
            result["content_saved"] = saved_by_type
            result["site_dir"] = site_dir

        except Exception as e:
            result["status"] = "error"
            result["message"] = str(e)
            import traceback
            result["traceback"] = traceback.format_exc()

        emit(ctx, result)

    @group.command(name="from-local", help="""
Create new site by scanning local directory

Execution Flow:
  Step 1: Create site directory structure (sites/<name>/config, content, templates, etc.)
  Step 2: Copy local HTML/Markdown files to content directory
  Step 3: Extract content and categorize into products/blog/solutions/news/pages
  Step 4: Generate site configuration (config/site.yaml)
  Step 5: Build static site (skip with --no-build)

Required Options:
  --name       (required) - Site name to create (e.g., my-site)
  --path       (required) - Local directory path (e.g., ./my-website)

Optional Options:
  --site-type             - Site type: industrial-b2b / blog / portfolio / e-commerce / landing (default: industrial-b2b)
  --languages             - Comma-separated languages (e.g., en,zh) (default: en)
  --no-build              - Skip auto build after cloning

Supported File Types:
  HTML: .html, .htm
  Markdown: .md, .markdown
  Static assets: .css, .js, .png, .jpg, .jpeg, .gif, .svg, .webp

Example:
  sitecreat clone from-local --name my-site --path ./my-website --languages en,zh
""")
    @click.option("--name", required=True, help="New site name")
    @click.option("--path", required=True, help="Local directory path")
    @click.option("--site-type", default="industrial-b2b", help="Site type")
    @click.option("--languages", default="en", help="Language list")
    @click.option("--no-build", is_flag=True, help="Skip auto build")
    @click.pass_obj
    def clone_from_local(ctx, name, path, site_type, languages, no_build):
        if not HAS_CLONE_DEPENDENCIES:
            emit(ctx, {"status": "error", "message": "Clone dependencies not available"})
            return

        result = {
            "action": "clone_from_local",
            "name": name,
            "path": path,
            "site_type": site_type,
            "languages": languages,
            "no_build": no_build,
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "status": "pending",
        }

        try:
            sites_base = os.environ.get("SITECREAT_SITES_DIR", "sites")
            local_path = Path(path).resolve()
            site_dir = os.path.join(sites_base, name)

            if os.path.exists(site_dir):
                result["status"] = "error"
                result["message"] = f"Site already exists: {site_dir}"
                emit(ctx, result)
                return

            os.makedirs(site_dir, exist_ok=True)
            for subdir in ["config", "content/products", "content/blog", "content/solutions",
                           "content/news", "content/pages", "templates", "output",
                           "assets/css", "assets/js", "assets/images", "i18n/en", "design"]:
                os.makedirs(os.path.join(site_dir, subdir), exist_ok=True)

            lang_list = languages.split(",") if languages else ["en"]
            config = {
                "site_name": name,
                "site_url": f"https://{name}.com",
                "lang": lang_list[0],
                "languages": lang_list,
                "default_language": lang_list[0],
                "theme": site_type,
                "regions": ["global"],
                "default_region": "global",
                "source_path": str(local_path),
            }

            config_path = os.path.join(site_dir, "config", "site.yaml")
            import yaml
            with open(config_path, "w", encoding="utf-8") as f:
                yaml.dump(config, f, allow_unicode=True, default_flow_style=False, sort_keys=False)

            design_system = {
                "version": "2.0",
                "site": name,
                "colors": {
                    "primary": "#1A5F7A",
                    "primary-dark": "#0D3B4F",
                    "primary-light": "#2E8BB0",
                    "accent": "#F5A623",
                    "success": "#27AE60",
                    "warning": "#F39C12",
                    "danger": "#E74C3C",
                },
                "typography": {
                    "font-family": {
                        "heading": "'Inter', 'Noto Sans SC', sans-serif",
                        "body": "'Inter', 'Noto Sans SC', sans-serif",
                    },
                    "font-size": {"h1": "2.5rem", "h2": "2rem", "h3": "1.5rem", "body": "1rem"},
                    "line-height": 1.6,
                },
                "breakpoints": {"sm": 576, "md": 768, "lg": 992, "xl": 1200, "xxl": 1920},
            }
            design_path = os.path.join(site_dir, "design", "design-system.yaml")
            with open(design_path, "w", encoding="utf-8") as f:
                yaml.dump(design_system, f, allow_unicode=True, default_flow_style=False, sort_keys=False)

            extractor = ContentExtractor()
            html_files = list(local_path.rglob("*.html")) + list(local_path.rglob("*.htm"))
            md_files = list(local_path.rglob("*.md")) + list(local_path.rglob("*.markdown"))

            crud = ContentCRUD(site_dir)
            saved_count = 0
            skipped_count = 0

            for html_file in html_files:
                rel_path = html_file.relative_to(local_path)
                slug = str(rel_path).replace(".html", "").replace(".htm", "").replace("/", "-")

                try:
                    with open(html_file, "r", encoding="utf-8", errors="ignore") as f:
                        html = f.read()

                    extracted = extractor.extract(html, str(html_file))

                    content_type = "page"
                    if "product" in str(rel_path).lower():
                        content_type = "product"
                    elif "blog" in str(rel_path).lower() or "post" in str(rel_path).lower():
                        content_type = "blog"
                    elif "solution" in str(rel_path).lower():
                        content_type = "solution"
                    elif "news" in str(rel_path).lower():
                        content_type = "news"

                    data = {
                        "slug": slug,
                        "title": extracted.get("title", slug),
                        "description": extracted.get("description", ""),
                        "content": extracted.get("content", ""),
                        "source_url": str(html_file),
                        "status": "draft",
                        "tags": [],
                        "created_at": datetime.now().isoformat(timespec="seconds"),
                        "updated_at": datetime.now().isoformat(timespec="seconds"),
                    }

                    if content_type == "product":
                        data["specs"] = {}
                        data["features"] = []
                    elif content_type == "blog":
                        data["excerpt"] = extracted.get("description", "")[:200]
                    elif content_type == "solution":
                        data["industry"] = ""
                    elif content_type == "news":
                        data["date"] = ""

                    try:
                        crud.create(content_type, data)
                        saved_count += 1
                    except FileExistsError:
                        crud.update(content_type, slug, data)
                        saved_count += 1
                except Exception:
                    skipped_count += 1

            for md_file in md_files:
                rel_path = md_file.relative_to(local_path)
                slug = str(rel_path).replace(".md", "").replace(".markdown", "").replace("/", "-")

                try:
                    with open(md_file, "r", encoding="utf-8") as f:
                        content = f.read()

                    title = slug
                    lines = content.split("\n")
                    for line in lines[:10]:
                        if line.startswith("# "):
                            title = line[2:].strip()
                            break

                    data = {
                        "slug": slug,
                        "title": title,
                        "description": "",
                        "content": content,
                        "source_url": str(md_file),
                        "status": "draft",
                        "tags": [],
                        "created_at": datetime.now().isoformat(timespec="seconds"),
                        "updated_at": datetime.now().isoformat(timespec="seconds"),
                    }

                    try:
                        crud.create("page", data)
                        saved_count += 1
                    except FileExistsError:
                        crud.update("page", slug, data)
                        saved_count += 1
                except Exception:
                    skipped_count += 1

            assets_dir = os.path.join(site_dir, "assets")
            for ext in ["css", "js", "png", "jpg", "jpeg", "gif", "svg", "ico", "pdf"]:
                for asset in local_path.rglob(f"*.{ext}"):
                    try:
                        rel_asset = asset.relative_to(local_path)
                        dest = os.path.join(assets_dir, rel_asset)
                        os.makedirs(os.path.dirname(dest), exist_ok=True)
                        shutil.copy2(asset, dest)
                    except Exception:
                        pass

            if not no_build:
                builder = SiteBuilder(site_dir)
                stats = builder.build(clean=True)
                result["pages_generated"] = stats.get("pages_generated", 0)

            result["status"] = "success"
            result["message"] = f"Site cloned successfully: {name}"
            result["html_files"] = len(html_files)
            result["md_files"] = len(md_files)
            result["content_saved"] = saved_count
            result["site_dir"] = site_dir

        except Exception as e:
            result["status"] = "error"
            result["message"] = str(e)
            import traceback
            result["traceback"] = traceback.format_exc()

        emit(ctx, result)

    @group.command(name="status", help="View clone task status")
    @click.option("--name", required=True, help="Site name")
    @click.pass_obj
    def clone_status(ctx, name):
        require_site(ctx)
        sites_base = os.environ.get("SITECREAT_SITES_DIR", "sites")
        site_dir = os.path.join(sites_base, name)

        result = {
            "action": "clone_status",
            "name": name,
            "site_dir": site_dir,
            "exists": os.path.exists(site_dir),
            "timestamp": datetime.now().isoformat(timespec="seconds"),
        }

        if os.path.exists(site_dir):
            content_dir = os.path.join(site_dir, "content")
            if os.path.exists(content_dir):
                total_content = 0
                for ct in ["products", "blog", "solutions", "news", "pages"]:
                    ct_dir = os.path.join(content_dir, ct)
                    if os.path.exists(ct_dir):
                        total_content += len([f for f in os.listdir(ct_dir) if f.endswith(".yaml")])
                result["content_count"] = total_content
                result["status"] = "success"
                result["message"] = f"Site exists with {total_content} content items"
            else:
                result["status"] = "partial"
                result["message"] = "Site directory exists but no content found"
        else:
            result["status"] = "error"
            result["message"] = f"Site does not exist: {name}"

        emit(ctx, result)
