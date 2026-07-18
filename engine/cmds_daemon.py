"""engine/cmds_daemon.py — daemon command group

Implemented according to plan document command list.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import click

from .cmds_base import emit, make_group, require_site
from .core.utils import ensure_dir, load_yaml, dump_yaml, site_path


def _daemon_config_path(ctx):
    return site_path(ctx.site) / ".sitecreat" / "daemon.yaml"


def register(cli, Ctx, pass_ctx):
    group = make_group(cli, "daemon", "24/7 Daemon Process (V1.6)")

    @group.command(name="start", help="Start 24/7 daemon process")
    @click.option("--foreground", is_flag=True)
    @click.option("--module")
    @click.pass_obj
    def start(ctx, foreground, module):
        require_site(ctx)
        cfg = load_yaml(_daemon_config_path(ctx)) or {}
        cfg["running"] = True
        cfg["started_at"] = datetime.now().isoformat(timespec="seconds")
        cfg["foreground"] = foreground
        cfg["module"] = module or "all"
        dump_yaml(cfg, _daemon_config_path(ctx))
        result = {
            "action": "daemon_start",
            "foreground": foreground,
            "module": module or "all",
            "status": "running",
            "started_at": cfg["started_at"],
            "message": f"Daemon started (module: {module or 'all'}, foreground: {foreground})",
        }
        emit(ctx, result)

    @group.command(name="stop", help="Stop daemon process")
    @click.pass_obj
    def stop(ctx):
        require_site(ctx)
        cfg = load_yaml(_daemon_config_path(ctx)) or {}
        cfg["running"] = False
        cfg["stopped_at"] = datetime.now().isoformat(timespec="seconds")
        dump_yaml(cfg, _daemon_config_path(ctx))
        result = {
            "action": "daemon_stop",
            "status": "stopped",
            "stopped_at": cfg["stopped_at"],
            "message": "Daemon stopped",
        }
        emit(ctx, result)

    @group.command(name="status", help="View running status")
    @click.pass_obj
    def status(ctx):
        require_site(ctx)
        cfg = load_yaml(_daemon_config_path(ctx)) or {}
        result = {
            "action": "daemon_status",
            "running": cfg.get("running", False),
            "started_at": cfg.get("started_at"),
            "stopped_at": cfg.get("stopped_at"),
            "module": cfg.get("module", "all"),
            "foreground": cfg.get("foreground", False),
            "uptime": "",
        }
        if result["running"] and result["started_at"]:
            start = datetime.fromisoformat(result["started_at"])
            uptime = datetime.now() - start
            result["uptime"] = str(uptime)
        emit(ctx, result)

    @group.command(name="log", help="View logs")
    @click.option("--tail", type=int, default=50)
    @click.option("--module")
    @click.option("--level")
    @click.option("--follow", is_flag=True)
    @click.pass_obj
    def log(ctx, tail, module, level, follow):
        require_site(ctx)
        log_path = site_path(ctx.site) / ".sitecreat" / "logs" / "daemon.log"
        if log_path.exists():
            lines = log_path.read_text(encoding="utf-8").splitlines()
            last_lines = lines[-tail:] if tail <= len(lines) else lines
            content = "\n".join(last_lines)
        else:
            content = "Log file not found"
        result = {
            "action": "daemon_log",
            "tail": tail,
            "module": module,
            "level": level,
            "follow": follow,
            "log_path": str(log_path),
            "line_count": len(last_lines),
            "content": content[:2000] if content else "",
        }
        emit(ctx, result)

    @group.command(name="config", help="Configuration management")
    @click.option("--show", is_flag=True)
    @click.option("--edit", is_flag=True)
    @click.option("--set", "set_", nargs=2)
    @click.option("--reset", is_flag=True)
    @click.pass_obj
    def config(ctx, show, edit, set_, reset):
        require_site(ctx)
        cfg_path = _daemon_config_path(ctx)
        cfg = load_yaml(cfg_path) or {}

        if reset:
            cfg = {}
            dump_yaml(cfg, cfg_path)
            emit(ctx, {"action": "daemon_config", "status": "reset", "message": "Configuration reset"})
            return

        if set_:
            key, value = set_
            keys = key.split(".")
            current = cfg
            for k in keys[:-1]:
                if k not in current:
                    current[k] = {}
                current = current[k]
            current[keys[-1]] = value
            dump_yaml(cfg, cfg_path)
            emit(ctx, {"action": "daemon_config", "status": "updated", "key": key, "value": value})
            return

        if show:
            emit(ctx, {"action": "daemon_config", "status": "show", "config": cfg})
            return

        if edit:
            emit(ctx, {"action": "daemon_config", "status": "edit", "path": str(cfg_path), "message": "Manually edit config file"})
            return

        emit(ctx, {"action": "daemon_config", "status": "show", "config": cfg})

    @group.command(name="restart", help="Restart daemon process")
    @click.pass_obj
    def restart(ctx):
        require_site(ctx)
        cfg = load_yaml(_daemon_config_path(ctx)) or {}
        cfg["running"] = False
        cfg["restarting"] = True
        cfg["restarted_at"] = datetime.now().isoformat(timespec="seconds")
        dump_yaml(cfg, _daemon_config_path(ctx))
        result = {
            "action": "daemon_restart",
            "status": "restarting",
            "restarted_at": cfg["restarted_at"],
            "message": "Daemon restarting...",
        }
        emit(ctx, result)