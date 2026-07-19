"""engine/cmds_core.py — Core command group

Implements: init, build, serve, deploy, clean, help
"""

from __future__ import annotations

import click
import yaml

from .cmds_base import emit, make_group, opt, placeholder, require_site
from .core.utils import ensure_dir, success, info, error, site_path, clean_dir, project_root


def register(cli, Ctx, pass_ctx):
    # ============================================================
    # init — Initialize site
    # ============================================================
    @cli.command(help="""
Initialize site

\b
Execution Flow:
  Step 1: Create site directory structure (sites/<name>/config, content, templates, assets, output, etc.)
  Step 2: Generate site configuration (config/site.yaml) with basic settings
  Step 3: Create default templates based on site type
  Step 4: Initialize i18n directories for specified languages

\b
Required Options:
  --name       (required) - Site name to create (e.g., www.moduleslink.com)

\b
Optional Options:
  --type                  - Site type: industrial-b2b / ecommerce / blog / saas (default: industrial-b2b)
  --languages             - Comma-separated languages (e.g., en,zh,de) (default: en)
  --from-url              - Create from existing website URL (alternative to clone)
  --template              - Template ID to use (optional)

Example:
  sitecreat init --name www.moduleslink.com --type industrial-b2b --languages en,zh

\b
Next Steps After Init:
  sitecreat --site www.moduleslink.com build    # Build static site
  sitecreat --site www.moduleslink.com serve    # Preview locally
  sitecreat --site www.moduleslink.com seo optimize  # Add SEO
""")
    @click.option("--name", default=None, help="Site name (defaults to --site parameter)")
    @click.option(
        "--type",
        "site_type",
        type=click.Choice(["industrial-b2b", "ecommerce", "blog", "saas"]),
        default="industrial-b2b",
        help="Site type",
    )
    @click.option("--languages", default="en", help="Language list (comma-separated)")
    @click.option("--from-url", "from_url", default=None, help="Create from existing website URL")
    @click.option("--template", default=None, help="Template ID")
    @click.pass_obj
    def init(ctx, name, site_type, languages, from_url, template):
        site_name = name or ctx.site
        if not site_name:
            error("Please specify site name using --site or --name")
            raise click.exceptions.Exit(1)
        site_dir = site_path(site_name)
        if site_dir.exists():
            error(f"Site already exists: {site_dir}")
            raise click.exceptions.Exit(1)
        ensure_dir(site_dir / "config")
        ensure_dir(site_dir / "content" / "pages")
        ensure_dir(site_dir / "content" / "products")
        ensure_dir(site_dir / "content" / "blog")
        ensure_dir(site_dir / "content" / "solutions")
        ensure_dir(site_dir / "content" / "news")
        ensure_dir(site_dir / "templates")
        ensure_dir(site_dir / "assets")
        ensure_dir(site_dir / "output")
        ensure_dir(site_dir / ".sitecreat" / "cache")

        site_cfg = {
            "site": {
                "name": name,
                "domain": "",
                "title": name,
                "description": "",
                "type": site_type,
                "languages": languages.split(","),
                "default_language": languages.split(",")[0],
            },
            "build": {"output_dir": "output/", "minify": True, "incremental": False},
            "template": {"id": template or "default"},
        }
        if from_url:
            site_cfg["site"]["source_url"] = from_url

        with open(site_dir / "config" / "site.yaml", "w", encoding="utf-8") as f:
            yaml.dump(site_cfg, f, allow_unicode=True, default_flow_style=False, sort_keys=False)

        success(f"Site initialized: {site_dir}")
        info(f"  type: {site_type}")
        info(f"  language: {languages}")

    # ============================================================
    # build — Build website
    # ============================================================
    @cli.command(help="""
Build website

\b
Execution Flow:
  Step 1: Load site configuration (config/site.yaml)
  Step 2: Parse content files (Markdown/HTML in content/)
  Step 3: Apply templates (templates/local/ or builtin)
  Step 4: Generate static HTML files (output/)
  Step 5: Create sitemap and other SEO files

\b
Required:
  --site <name> - Must specify existing site name

\b
Optional Options:
  --incremental        - Build only changed content (faster)
  --force              - Force full rebuild (ignores cache)
  --lang <code>        - Build only specified language (e.g., zh)
  --page <slug>        - Build only specified page
  --out <dir>          - Custom output directory
  --template <id>      - Use specific template ID
  --dry-run            - Preview build without actual execution

Example:
  sitecreat --site www.moduleslink.com build
  sitecreat --site www.moduleslink.com build --incremental
  sitecreat --site www.moduleslink.com build --lang zh

Note: Run 'sitecreat init' or 'sitecreat clone' first to create a site
""")
    @click.option("--incremental", is_flag=True, help="Incremental build (only changed parts)")
    @click.option("--force", is_flag=True, help="Force full rebuild")
    @click.option("--from-migration", "from_migration", is_flag=True, help="Build based on migrated content")
    @click.option("--lang", default=None, help="Specify language code")
    @click.option("--page", default=None, help="Build only specified page slug")
    @click.option("--out", "out", default=None, help="Custom output directory")
    @click.option("--template", default=None, help="Template ID")
    @click.option("--dry-run", is_flag=True, help="Dry run (preview operation, no actual execution)")
    @click.pass_obj
    def build(ctx, incremental, force, from_migration, lang, page, out, template, dry_run):
        require_site(ctx)
        from .core.builder import Builder
        builder = Builder(
            ctx.site,
            config=ctx.config,
            debug=ctx.debug,
            no_ai=ctx.no_ai,
            dry_run=dry_run or ctx.dry_run,
        )
        report = builder.build(
            incremental=incremental,
            force=force,
            from_migration=from_migration,
            lang=lang,
            page=page,
        )
        emit(ctx, report)

    # ============================================================
    # serve — Local preview
    # ============================================================
    @cli.command(help="""
Start local preview server

\b
Execution Flow:
  Step 1: Check output directory exists (run build first if missing)
  Step 2: Start HTTP server on specified port
  Step 3: Serve static files from output/ directory

\b
Required:
  --site <name> - Must specify existing site name
  Site must be built first (run 'sitecreat --site <name> build')

\b
Optional Options:
  --hot          - Hot reload mode (auto-refresh browser on changes)
  --port <num>   - Preview port (default: 3000)

Example:
  sitecreat --site www.moduleslink.com serve
  sitecreat --site www.moduleslink.com serve --port 8080

Preview URL: http://localhost:3000

Note: Press Ctrl+C to stop the server
""")
    @click.option("--hot", is_flag=True, help="Hot reload mode")
    @click.option("--port", default=3000, type=int, help="Preview port")
    @click.pass_obj
    def serve(ctx, hot, port):
        require_site(ctx)
        output_dir = site_path(ctx.site) / "output"
        if not output_dir.exists():
            error(f"Output directory not found: {output_dir}, please run build first")
            raise click.exceptions.Exit(1)
        info(f"🌐 Preview server: http://localhost:{port}")
        info(f"  directory: {output_dir}")
        info(f"  hot reload: {hot}")
        try:
            import http.server
            import socketserver

            class Handler(http.server.SimpleHTTPRequestHandler):
                def __init__(self, *args, **kwargs):
                    super().__init__(*args, directory=str(output_dir), **kwargs)

            with socketserver.TCPServer(("", port), Handler) as httpd:
                httpd.serve_forever()
        except KeyboardInterrupt:
            info("Preview server stopped")
        except OSError as e:
            error(f"Failed to start server: {e}")

    # ============================================================
    # clean — Clean build artifacts and cache
    # ============================================================
    @cli.command(help="Clean build artifacts and cache")
    @click.option(
        "--target",
        type=click.Choice(["output", "cache", "pycache", "all"]),
        default="output",
    )
    @click.option("--site", "site_name", default=None, help="Specify site")
    @click.pass_obj
    def clean(ctx, target, site_name):
        site = site_name or ctx.site
        if site:
            sdir = site_path(site)
            if not sdir.exists():
                error(f"Site not found: {sdir}")
                raise click.exceptions.Exit(1)
            targets = []
            if target in ("output", "all"):
                targets.append(sdir / "output")
            if target in ("cache", "all"):
                targets.append(sdir / ".sitecreat" / "cache")
            for t in targets:
                if t.exists():
                    count = clean_dir(t)
                    success(f"Cleaned {t}: {count} items")
                else:
                    info(f"Skip (not found): {t}")
        else:
            if target in ("pycache", "all"):
                import shutil
                for p in project_root().rglob("__pycache__"):
                    shutil.rmtree(p, ignore_errors=True)
                success("Cleaned all __pycache__")
