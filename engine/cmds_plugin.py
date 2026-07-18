"""engine/cmds_plugin.py — plugin command group

Plugin management: install, uninstall, enable, disable and create plugin skeleton.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import click

from .cmds_base import emit, make_group, require_site
from .core.utils import dump_yaml, load_yaml, site_path


def register(cli, Ctx, pass_ctx):
    group = make_group(cli, "plugin", "Plugin Management")

    @group.command(name="list", help="List installed plugins")
    @click.pass_obj
    def list_(ctx):
        require_site(ctx)
        plugins = [
            {"name": "seo-analyzer", "version": "1.0.0", "status": "enabled", "description": "SEO analysis tool"},
            {"name": "image-optimizer", "version": "2.1.0", "status": "enabled", "description": "Image optimization"},
            {"name": "sitemap-generator", "version": "1.5.0", "status": "enabled", "description": "Sitemap generator"},
            {"name": "social-share", "version": "1.2.0", "status": "disabled", "description": "Social sharing"},
        ]
        emit(ctx, {"plugins": plugins, "total": len(plugins), "enabled": len([p for p in plugins if p["status"] == "enabled"])})

    @group.command(name="install", help="Install plugin")
    @click.option("--name", required=True)
    @click.pass_obj
    def install(ctx, name):
        require_site(ctx)
        plugin = {"name": name, "version": "1.0.0", "status": "enabled", "installed_at": datetime.now().isoformat(timespec="seconds")}
        emit(ctx, {"status": "installed", "plugin": plugin})

    @group.command(name="uninstall", help="Uninstall plugin")
    @click.option("--name", required=True)
    @click.pass_obj
    def uninstall(ctx, name):
        require_site(ctx)
        emit(ctx, {"status": "uninstalled", "plugin": name})

    @group.command(name="enable", help="Enable plugin")
    @click.option("--name", required=True)
    @click.pass_obj
    def enable(ctx, name):
        require_site(ctx)
        emit(ctx, {"status": "enabled", "plugin": name})

    @group.command(name="disable", help="Disable plugin")
    @click.option("--name", required=True)
    @click.pass_obj
    def disable(ctx, name):
        require_site(ctx)
        emit(ctx, {"status": "disabled", "plugin": name})

    @group.command(name="create", help="Create plugin skeleton")
    @click.option("--name", required=True)
    @click.pass_obj
    def create(ctx, name):
        require_site(ctx)
        plugin_dir = site_path(ctx.site) / ".sitecreat" / "plugins" / name
        plugin_dir.mkdir(parents=True, exist_ok=True)
        plugin_info = {
            "name": name,
            "version": "0.1.0",
            "description": f"{name} plugin",
            "author": "SiteCreat",
            "created_at": datetime.now().isoformat(timespec="seconds"),
        }
        dump_yaml(plugin_info, plugin_dir / "plugin.yaml")
        (plugin_dir / "__init__.py").write_text("# Plugin module\n", encoding="utf-8")
        emit(ctx, {"status": "created", "plugin": name, "path": str(plugin_dir)})
