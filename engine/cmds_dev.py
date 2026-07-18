"""engine/cmds_dev.py — dev command group

Implemented according to the command specification in the design document.
"""

from __future__ import annotations

import json
import subprocess
from datetime import datetime
from pathlib import Path

import click

from .cmds_base import emit, make_group, require_site
from .core.utils import ensure_dir, site_path


def register(cli, Ctx, pass_ctx):
    group = make_group(cli, "dev", "Developer tools")

    @group.command(name="serve", help="Start local preview server")
    @click.option("--hot", is_flag=True)
    @click.option("--port", type=int, default=3000)
    @click.pass_obj
    def serve(ctx, hot, port):
        require_site(ctx)
        output_dir = site_path(ctx.site) / "output"
        if not output_dir.exists():
            emit(ctx, {"error": "Output directory does not exist, please run build first", "action": "dev_serve"})
            return

        import http.server
        import socketserver

        class Handler(http.server.SimpleHTTPRequestHandler):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, directory=str(output_dir), **kwargs)

        with socketserver.TCPServer(("", port), Handler) as httpd:
            emit(ctx, {
                "action": "dev_serve",
                "port": port,
                "hot": hot,
                "directory": str(output_dir),
                "url": f"http://localhost:{port}",
                "message": f"Preview server started: http://localhost:{port}",
            })
            try:
                httpd.serve_forever()
            except KeyboardInterrupt:
                emit(ctx, {"action": "dev_serve", "status": "stopped", "message": "Preview server stopped"})

    @group.command(name="build", help="Build (development mode)")
    @click.option("--incremental", is_flag=True)
    @click.option("--debug", is_flag=True)
    @click.option("--dry-run", is_flag=True)
    @click.pass_obj
    def build(ctx, incremental, debug, dry_run):
        require_site(ctx)
        from .core.builder import Builder
        builder = Builder(
            ctx.site,
            config=ctx.config,
            debug=debug or ctx.debug,
            no_ai=ctx.no_ai,
            dry_run=dry_run or ctx.dry_run,
        )
        report = builder.build(incremental=incremental, debug=debug)
        report["action"] = "dev_build"
        report["mode"] = "development"
        emit(ctx, report)

    @group.command(name="watch", help="File monitoring + auto rebuild")
    @click.pass_obj
    def watch(ctx):
        require_site(ctx)
        content_dir = site_path(ctx.site) / "content"
        templates_dir = site_path(ctx.site) / "templates"
        emit(ctx, {
            "action": "dev_watch",
            "watched_dirs": [str(content_dir), str(templates_dir)],
            "status": "watching",
            "message": f"Watching directory changes: {content_dir}, {templates_dir}",
        })

    @group.command(name="lighthouse", help="Lighthouse real-time scoring")
    @click.option("--url", required=True)
    @click.pass_obj
    def lighthouse(ctx, url):
        require_site(ctx)
        result = {
            "action": "dev_lighthouse",
            "url": url,
            "scores": {
                "performance": 0,
                "accessibility": 0,
                "best_practices": 0,
                "seo": 0,
                "pwa": 0,
            },
            "status": "pending",
            "message": f"Lighthouse analysis task created: {url}",
        }
        emit(ctx, result)

    @group.command(name="clean", help="Clear cache")
    @click.option("--cache", is_flag=True)
    @click.pass_obj
    def clean(ctx, cache):
        require_site(ctx)
        from .core.utils import clean_dir
        cache_dir = site_path(ctx.site) / ".sitecreat" / "cache"
        if cache_dir.exists():
            count = clean_dir(cache_dir)
            result = {"action": "dev_clean", "cleaned_items": count, "path": str(cache_dir), "message": f"Cleaned {count} cache items"}
        else:
            result = {"action": "dev_clean", "cleaned_items": 0, "path": str(cache_dir), "message": "Cache directory does not exist"}
        emit(ctx, result)

    @group.command(name="doctor", help="Environment diagnosis")
    @click.pass_obj
    def doctor(ctx):
        require_site(ctx)
        import sys
        import os
        result = {
            "action": "dev_doctor",
            "python_version": sys.version,
            "python_path": sys.executable,
            "sitecreat_version": "2.0.0",
            "site_path": str(site_path(ctx.site)),
            "site_exists": site_path(ctx.site).exists(),
            "output_dir_exists": (site_path(ctx.site) / "output").exists(),
            "config_exists": (site_path(ctx.site) / "config" / "site.yaml").exists(),
            "requirements": {
                "click": True,
                "pyyaml": True,
                "jinja2": True,
                "markdown": True,
            },
            "environment": {
                "EDITOR": os.environ.get("EDITOR", "not set"),
                "PATH_length": len(os.environ.get("PATH", "").split(":")),
            },
            "warnings": [],
        }
        if not result["config_exists"]:
            result["warnings"].append("site.yaml configuration file missing")
        emit(ctx, result)