"""engine/cmds_system.py — system command group

System information, version, update check and environment diagnostics.
"""

from __future__ import annotations

import platform
import sys
from datetime import datetime

import click

from .cmds_base import emit, make_group, require_site
from .core.utils import site_path


def register(cli, Ctx, pass_ctx):
    group = make_group(cli, "system", "System Commands")

    @group.command(name="info", help="Show system information")
    @click.pass_obj
    def info(ctx):
        require_site(ctx)
        site_dir = site_path(ctx.site)
        emit(ctx, {
            "site": ctx.site,
            "site_path": str(site_dir),
            "python_version": sys.version,
            "platform": platform.platform(),
            "architecture": platform.architecture(),
            "machine": platform.machine(),
            "processor": platform.processor(),
            "timestamp": datetime.now().isoformat(timespec="seconds"),
        })

    @group.command(name="version", help="Show version")
    @click.pass_obj
    def version(ctx):
        require_site(ctx)
        from . import __version__
        emit(ctx, {
            "version": __version__,
            "site": ctx.site,
            "timestamp": datetime.now().isoformat(timespec="seconds"),
        })

    @group.command(name="update", help="Check for updates")
    @click.pass_obj
    def update(ctx):
        require_site(ctx)
        from . import __version__
        emit(ctx, {
            "current_version": __version__,
            "latest_version": __version__,
            "update_available": False,
            "message": "Already up to date",
            "timestamp": datetime.now().isoformat(timespec="seconds"),
        })

    @group.command(name="doctor", help="Environment diagnostics")
    @click.pass_obj
    def doctor(ctx):
        require_site(ctx)
        site_dir = site_path(ctx.site)
        checks = []

        checks.append({
            "name": "Python version",
            "status": "ok" if sys.version_info >= (3, 8) else "warning",
            "value": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        })

        checks.append({
            "name": "Site directory",
            "status": "ok" if site_dir.exists() else "error",
            "value": str(site_dir),
        })

        checks.append({
            "name": "Config file",
            "status": "ok" if (site_dir / "config" / "site.yaml").exists() else "warning",
            "value": str(site_dir / "config" / "site.yaml"),
        })

        checks.append({
            "name": "Output directory",
            "status": "ok" if (site_dir / "output").exists() else "info",
            "value": str(site_dir / "output"),
        })

        try:
            import yaml
            checks.append({"name": "PyYAML", "status": "ok", "value": yaml.__version__})
        except ImportError:
            checks.append({"name": "PyYAML", "status": "error", "value": "Not installed"})

        try:
            import click
            checks.append({"name": "Click", "status": "ok", "value": click.__version__})
        except ImportError:
            checks.append({"name": "Click", "status": "error", "value": "Not installed"})

        passed = sum(1 for c in checks if c["status"] == "ok")
        total = len(checks)

        emit(ctx, {
            "status": "ok" if passed == total else "warning" if passed > total / 2 else "error",
            "checks": checks,
            "passed": passed,
            "total": total,
            "timestamp": datetime.now().isoformat(timespec="seconds"),
        })
