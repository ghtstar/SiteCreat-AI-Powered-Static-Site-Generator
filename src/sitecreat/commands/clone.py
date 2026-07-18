"""clone command group: one-click new site creation"""

import argparse
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

from ..acquisition import SitemapCrawler, ContentExtractor, AcquisitionManager
from ..crud import ContentCRUD
from ..builder import SiteBuilder
from . import _utils

HANDLERS = {}


def register(subparsers):
    """Register clone command group"""
    p = subparsers.add_parser("clone", help="One-click new site creation")
    clone_sub = p.add_subparsers(dest="clone_cmd", metavar="<subcommand>")

    sp_url = clone_sub.add_parser("from-url", help="Create new site by crawling target website via sitemap_index.xml")
    sp_url.add_argument("--name", required=True, help="New site name")
    sp_url.add_argument("--url", required=True, help="Target website's sitemap_index.xml URL")
    sp_url.add_argument("--site-type", default="industrial-b2b", help="Site type")
    sp_url.add_argument("--languages", default="en", help="Language list (comma-separated)")
    sp_url.add_argument("--no-build", action="store_true", help="Skip auto build")

    sp_local = clone_sub.add_parser("from-local", help="Create new site by scanning local directory")
    sp_local.add_argument("--name", required=True, help="New site name")
    sp_local.add_argument("--path", required=True, help="Local directory path")
    sp_local.add_argument("--site-type", default="industrial-b2b", help="Site type")
    sp_local.add_argument("--languages", default="en", help="Language list")
    sp_local.add_argument("--no-build", action="store_true", help="Skip auto build")

    sp_status = clone_sub.add_parser("status", help="View clone task status")
    sp_status.add_argument("--name", required=True, help="Site name")

    HANDLERS["clone"] = cmd_clone


def cmd_clone(args, ctx):
    """clone command entry"""
    cmd = args.clone_cmd
    if cmd == "from-url":
        cmd_clone_from_url(args, ctx)
    elif cmd == "from-local":
        cmd_clone_from_local(args, ctx)
    elif cmd == "status":
        cmd_clone_status(args, ctx)
    else:
        print("Error: Please specify subcommand: from-url / from-local / status")
        sys.exit(1)


def cmd_clone_from_url(args, ctx):
    """Create new site by crawling target website via sitemap_index.xml"""
    start_time = datetime.now()
    sites_base = _utils.get_sites_base() if hasattr(_utils, 'get_sites_base') else os.environ.get("SITECREAT_SITES_DIR", "sites")
    site_dir = os.path.join(sites_base, args.name)

    print(f"[Clone] Creating site from URL: {args.name}")
    print(f"        Source: {args.url}")

    try:
        if os.path.exists(site_dir):
            raise FileExistsError(f"Site already exists: {site_dir}")

        os.makedirs(site_dir, exist_ok=True)
        for subdir in ["config", "content/products", "content/blog", "content/solutions",
                       "content/news", "content/pages", "templates", "output",
                       "assets/css", "assets/js", "assets/images", "i18n/en", "design"]:
            os.makedirs(os.path.join(site_dir, subdir), exist_ok=True)

        parsed_url = urlparse(args.url)
        domain = parsed_url.netloc

        languages = args.languages.split(",") if args.languages else ["en"]
        config = {
            "site_name": args.name,
            "site_url": f"https://{args.name}.com",
            "lang": languages[0],
            "languages": languages,
            "default_language": languages[0],
            "theme": args.site_type,
            "regions": ["global"],
            "default_region": "global",
            "source_url": args.url,
        }
        _utils.save_site_config(site_dir, config)

        design_system = {
            "version": "2.0",
            "site": args.name,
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
            import yaml
            yaml.dump(design_system, f, allow_unicode=True, default_flow_style=False, sort_keys=False)

        print(f"[Clone] ✅ Site directory initialized")

        print(f"[Clone] 🕷️ Crawling sitemap: {args.url}")
        crawler = SitemapCrawler(timeout=30, max_retries=3, delay=0.5)
        crawl_result = crawler.crawl(args.url, fetch_pages=True)

        print(f"[Clone] ✅ Crawl completed: {len(crawl_result.urls)} URLs, {len(crawl_result.pages)} pages")

        print(f"[Clone] 💾 Saving content to site directory")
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

        for t, count in saved_by_type.items():
            if count > 0:
                print(f"        - {t}: {count} entries")
        if skipped_count > 0:
            print(f"        - Skipped: {skipped_count} entries")
        print(f"[Clone] ✅ Content saved")

        if not args.no_build:
            print(f"[Clone] 🔨 Building static site")
            builder = SiteBuilder(site_dir)
            stats = builder.build(clean=True)
            print(f"[Clone] ✅ Build completed: {stats['pages_generated']} pages")

            print(f"[Clone] 📄 Generating sitemap.xml and robots.txt")
            from .core import cmd_generate
            gen_args = argparse.Namespace()
            gen_args.generate_cmd = "sitemap"
            gen_args.site = args.name
            gen_ctx = type('obj', (), {'site_dir': site_dir})()
            cmd_generate(gen_args, gen_ctx)

            gen_args.generate_cmd = "robots"
            cmd_generate(gen_args, gen_ctx)
            print(f"[Clone] ✅ sitemap.xml and robots.txt generated")

        duration = (datetime.now() - start_time).total_seconds()

        print(f"\n[Clone] 🎉 Site cloned successfully! Duration: {duration:.1f} seconds")
        print(f"        Site directory: {site_dir}")
        print(f"\nNext steps:")
        print(f"  sitecreat serve --site {args.name}")
        print(f"  sitecreat content list --site {args.name} --type product")
        print(f"  sitecreat deploy --site {args.name} --server production")

    except Exception as e:
        print(f"[Clone] ❌ Clone failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


def cmd_clone_from_local(args, ctx):
    """Create new site by scanning local directory"""
    start_time = datetime.now()
    sites_base = _utils.get_sites_base() if hasattr(_utils, 'get_sites_base') else os.environ.get("SITECREAT_SITES_DIR", "sites")
    local_path = Path(args.path).resolve()
    site_dir = os.path.join(sites_base, args.name)

    print(f"[Clone] Creating site from local directory: {args.name}")
    print(f"        Source: {local_path}")

    try:
        if os.path.exists(site_dir):
            raise FileExistsError(f"Site already exists: {site_dir}")

        os.makedirs(site_dir, exist_ok=True)
        for subdir in ["config", "content/products", "content/blog", "content/solutions",
                       "content/news", "content/pages", "templates", "output",
                       "assets/css", "assets/js", "assets/images", "i18n/en", "design"]:
            os.makedirs(os.path.join(site_dir, subdir), exist_ok=True)

        languages = args.languages.split(",") if args.languages else ["en"]
        config = {
            "site_name": args.name,
            "site_url": f"https://{args.name}.com",
            "lang": languages[0],
            "languages": languages,
            "default_language": languages[0],
            "theme": args.site_type,
            "regions": ["global"],
            "default_region": "global",
            "source_path": str(local_path),
        }
        _utils.save_site_config(site_dir, config)

        design_system = {
            "version": "2.0",
            "site": args.name,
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
            import yaml
            yaml.dump(design_system, f, allow_unicode=True, default_flow_style=False, sort_keys=False)

        print(f"[Clone] ✅ Site directory initialized")

        print(f"[Clone] 📂 Scanning local directory")
        extractor = ContentExtractor()

        html_files = list(local_path.rglob("*.html")) + list(local_path.rglob("*.htm"))
        md_files = list(local_path.rglob("*.md")) + list(local_path.rglob("*.markdown"))

        print(f"[Clone] ✅ Scan completed: {len(html_files)} HTML, {len(md_files)} Markdown")

        print(f"[Clone] 💾 Extracting and saving content")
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

        print(f"[Clone] ✅ Content saved: {saved_count} entries, skipped {skipped_count} entries")

        print(f"[Clone] 📦 Copying static assets")
        assets_dir = os.path.join(site_dir, "assets")
        for ext in ["css", "js", "png", "jpg", "jpeg", "gif", "svg", "ico", "webp"]:
            for asset in local_path.rglob(f"*.{ext}"):
                rel_path = asset.relative_to(local_path)
                dest_path = os.path.join(assets_dir, rel_path)
                os.makedirs(os.path.dirname(dest_path), exist_ok=True)
                try:
                    shutil.copy2(asset, dest_path)
                except Exception:
                    pass
        print(f"[Clone] ✅ Static assets copied")

        if not args.no_build:
            print(f"[Clone] 🔨 Building static site")
            builder = SiteBuilder(site_dir)
            stats = builder.build(clean=True)
            print(f"[Clone] ✅ Build completed: {stats['pages_generated']} pages")

        duration = (datetime.now() - start_time).total_seconds()

        print(f"\n[Clone] 🎉 Site created successfully! Duration: {duration:.1f} seconds")
        print(f"        Site directory: {site_dir}")
        print(f"\nNext steps:")
        print(f"  sitecreat serve --site {args.name}")
        print(f"  sitecreat content list --site {args.name} --type page")
        print(f"  sitecreat deploy --site {args.name} --server production")

    except Exception as e:
        print(f"[Clone] ❌ Creation failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


def cmd_clone_status(args, ctx):
    """View clone task status"""
    sites_base = _utils.get_sites_base() if hasattr(_utils, 'get_sites_base') else os.environ.get("SITECREAT_SITES_DIR", "sites")
    site_dir = os.path.join(sites_base, args.name)

    if not os.path.isdir(site_dir):
        print(f"Error: Site does not exist: {args.name}")
        sys.exit(1)

    crud = ContentCRUD(site_dir)
    stats = {}
    for ct in ["product", "blog", "solution", "news", "page"]:
        try:
            stats[ct] = crud.stats(ct)
        except Exception:
            stats[ct] = {"total": 0}

    output_dir = os.path.join(site_dir, "output")
    has_output = os.path.isdir(output_dir) and len(os.listdir(output_dir)) > 0

    print(f"[Clone Status] {args.name}")
    print(f"              Directory: {site_dir}")
    print(f"              Build output: {'✅ Generated' if has_output else '❌ Not generated'}")
    print(f"\nContent statistics:")
    for ct, st in stats.items():
        print(f"  {ct}: {st.get('total', 0)} entries")
    print(f"  Total: {sum(s.get('total', 0) for s in stats.values())} entries")
