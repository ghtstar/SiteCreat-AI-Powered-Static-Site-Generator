"""engine/cmds_config.py — config command group

Configuration management, credentials management, and configuration explanation.
"""

from __future__ import annotations

from datetime import datetime

import click
import yaml

from .cmds_base import emit, make_group, require_site
from .core.utils import dump_yaml, load_yaml, site_path


def _config_path(ctx) -> str:
    return site_path(ctx.site) / "config" / "site.yaml"


def register(cli, Ctx, pass_ctx):
    group = make_group(cli, "config", "Configuration management")

    @group.command(name="show", help="Show configuration")
    @click.pass_obj
    def show(ctx):
        require_site(ctx)
        cfg = load_yaml(_config_path(ctx)) or {}
        emit(ctx, {"config": cfg, "path": str(_config_path(ctx))})

    @group.command(name="set", help="Set configuration")
    @click.option("--key", required=True)
    @click.option("--value", required=True)
    @click.pass_obj
    def set_(ctx, key, value):
        require_site(ctx)
        cfg = load_yaml(_config_path(ctx)) or {}
        keys = key.split(".")
        current = cfg
        for k in keys[:-1]:
            if k not in current:
                current[k] = {}
            current = current[k]
        current[keys[-1]] = value
        dump_yaml(cfg, _config_path(ctx))
        emit(ctx, {"action": "set", "key": key, "value": value, "path": str(_config_path(ctx))})

    @group.command(name="get", help="Get configuration")
    @click.option("--key", required=True)
    @click.pass_obj
    def get(ctx, key):
        require_site(ctx)
        cfg = load_yaml(_config_path(ctx)) or {}
        keys = key.split(".")
        current = cfg
        for k in keys:
            if k not in current:
                emit(ctx, {"key": key, "value": None, "error": "Config item not found"})
                return
            current = current[k]
        emit(ctx, {"key": key, "value": current})

    @group.command(name="credentials", help="Manage credentials")
    @click.pass_obj
    def credentials(ctx):
        require_site(ctx)
        cfg = load_yaml(_config_path(ctx)) or {}
        creds = cfg.get("credentials", {})
        emit(ctx, {
            "credentials": {k: "***" for k in creds.keys()} if creds else {},
            "has_credentials": bool(creds),
            "timestamp": datetime.now().isoformat(timespec="seconds"),
        })

    @group.command(name="explain", help="Explain configuration items")
    @click.pass_obj
    def explain(ctx):
        require_site(ctx)
        explanations = {
            "site.name": "Site name",
            "site.domain": "Site domain",
            "site.title": "Site title",
            "site.description": "Site description",
            "site.type": "Site type (e.g., industrial-b2b)",
            "site.languages": "Enabled languages list",
            "site.default_language": "Default language",
            "build.output_dir": "Build output directory",
            "build.minify": "Whether to minify output",
            "build.incremental": "Whether to enable incremental build",
            "template.id": "Template ID",
        }
        emit(ctx, {"explanations": explanations})
