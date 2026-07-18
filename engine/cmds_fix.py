"""engine/cmds_fix.py — fix command group

Implemented according to the command specification in the design document.
"""

from __future__ import annotations

import shutil
from datetime import datetime
from pathlib import Path

import click

from .cmds_base import emit, require_site
from .core.utils import site_path


def register(cli, Ctx, pass_ctx):
    @cli.command(name="fix", help="Fix local website source directory")
    @click.option("--dir", "dir_", required=True)
    @click.option("--scope", default='all')
    @click.option("--backup", is_flag=True)
    @click.option("--dry-run", is_flag=True)
    @click.pass_obj
    def fix(ctx, dir_, scope, backup, dry_run):
        require_site(ctx)
        target_dir = Path(dir_)
        if not target_dir.exists():
            emit(ctx, {"error": f"Directory does not exist: {dir_}", "action": "fix"})
            return

        if backup and not dry_run:
            backup_dir = target_dir.parent / f"{target_dir.name}_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            shutil.copytree(target_dir, backup_dir)
            emit(ctx, {"action": "fix", "backup_created": str(backup_dir)})

        issues = []
        fixed = []

        if scope in ("all", "structure"):
            required_dirs = ["content/pages", "content/blog", "content/products", "templates", "assets", "output"]
            for d in required_dirs:
                req_dir = target_dir / d
                if not req_dir.exists():
                    issues.append(f"Missing directory: {d}")
                    if not dry_run:
                        req_dir.mkdir(parents=True, exist_ok=True)
                        fixed.append(f"Created directory: {d}")

        if scope in ("all", "config"):
            config_dir = target_dir / "config"
            if not config_dir.exists():
                issues.append("Missing config directory")
                if not dry_run:
                    config_dir.mkdir(parents=True, exist_ok=True)
                    fixed.append("Created config directory")

        if scope in ("all", "security"):
            for f in target_dir.rglob(".env*"):
                if f.suffix not in (".example", ".sample"):
                    issues.append(f"Sensitive file may be exposed: {f}")

        result = {
            "action": "fix",
            "dir": dir_,
            "scope": scope,
            "dry_run": dry_run,
            "backup": backup,
            "issues_found": len(issues),
            "issues_fixed": len(fixed),
            "issues": issues,
            "fixed": fixed,
            "message": f"Fix completed: Found {len(issues)} issues, fixed {len(fixed)}" if not dry_run else f"Dry run mode: Found {len(issues)} issues",
        }
        emit(ctx, result)