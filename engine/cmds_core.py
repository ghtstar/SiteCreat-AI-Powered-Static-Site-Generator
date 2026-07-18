"""engine/cmds_core.py — 核心command组

实现: init, build, serve, deploy, clean, help
"""

from __future__ import annotations

import click
import yaml

from .cmds_base import emit, make_group, opt, placeholder, require_site
from .core.utils import ensure_dir, success, info, error, site_path, clean_dir, project_root


def register(cli, Ctx, pass_ctx):
    # ============================================================
    # init — 初始化site
    # ============================================================
    @cli.command(help="初始化site")
    @click.option("--name", default=None, help="site name(defaultuse --site 参)")
    @click.option(
        "--type",
        "site_type",
        type=click.Choice(["industrial-b2b", "ecommerce", "blog", "saas"]),
        default="industrial-b2b",
        help="sitetype",
    )
    @click.option("--languages", default="en", help="languagelist(逗号隔)")
    @click.option("--from-url", "from_url", default=None, help="从现有网站URLcreate")
    @click.option("--template", default=None, help="templateID")
    @click.pass_obj
    def init(ctx, name, site_type, languages, from_url, template):
        site_name = name or ctx.site
        if not site_name:
            error("请use --site  --name 指定site name")
            raise click.exceptions.Exit(1)
        site_dir = site_path(site_name)
        if site_dir.exists():
            error(f"siteexists: {site_dir}")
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

        success(f"site初始化: {site_dir}")
        info(f"  type: {site_type}")
        info(f"  language: {languages}")

    # ============================================================
    # build — build网站
    # ============================================================
    @cli.command(help="build网站")
    @click.option("--incremental", is_flag=True, help="增量build(仅变更部)")
    @click.option("--force", is_flag=True, help="强制全量重建")
    @click.option("--from-migration", "from_migration", is_flag=True, help="based on迁移contentbuild")
    @click.option("--lang", default=None, help="指定language代码")
    @click.option("--page", default=None, help="仅build指定page slug")
    @click.option("--out", "out", default=None, help="自定义输出directory")
    @click.option("--template", default=None, help="templateID")
    @click.option("--dry-run", is_flag=True, help="dryrun(previewoperation, not实际执行)")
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
    # serve — localpreview
    # ============================================================
    @cli.command(help="startlocalpreviewserver")
    @click.option("--hot", is_flag=True, help="热重载mode")
    @click.option("--port", default=3000, type=int, help="preview端口")
    @click.pass_obj
    def serve(ctx, hot, port):
        require_site(ctx)
        output_dir = site_path(ctx.site) / "output"
        if not output_dir.exists():
            error(f"输出directorynotexists: {output_dir}, 请先run build")
            raise click.exceptions.Exit(1)
        info(f"🌐 previewserver: http://localhost:{port}")
        info(f"  directory: {output_dir}")
        info(f"  热重载: {hot}")
        try:
            import http.server
            import socketserver

            class Handler(http.server.SimpleHTTPRequestHandler):
                def __init__(self, *args, **kwargs):
                    super().__init__(*args, directory=str(output_dir), **kwargs)

            with socketserver.TCPServer(("", port), Handler) as httpd:
                httpd.serve_forever()
        except KeyboardInterrupt:
            info("previewserverstopped")
        except OSError as e:
            error(f"法startserver: {e}")

    # ============================================================
    # clean — cleanbuild artifact和cache
    # ============================================================
    @cli.command(help="cleanbuild artifact和cache")
    @click.option(
        "--target",
        type=click.Choice(["output", "cache", "pycache", "all"]),
        default="output",
    )
    @click.option("--site", "site_name", default=None, help="指定site")
    @click.pass_obj
    def clean(ctx, target, site_name):
        site = site_name or ctx.site
        if site:
            sdir = site_path(site)
            if not sdir.exists():
                error(f"sitenotexists: {sdir}")
                raise click.exceptions.Exit(1)
            targets = []
            if target in ("output", "all"):
                targets.append(sdir / "output")
            if target in ("cache", "all"):
                targets.append(sdir / ".sitecreat" / "cache")
            for t in targets:
                if t.exists():
                    count = clean_dir(t)
                    success(f"clean {t}: {count} 项")
                else:
                    info(f"skip(notexists): {t}")
        else:
            if target in ("pycache", "all"):
                import shutil
                for p in project_root().rglob("__pycache__"):
                    shutil.rmtree(p, ignore_errors=True)
                success("cleanedall __pycache__")
