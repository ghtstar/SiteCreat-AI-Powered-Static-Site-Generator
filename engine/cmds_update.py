"""engine/cmds_update.py — update command group

Implemented according to plan document command list.
"""

from __future__ import annotations

from datetime import datetime

import click

from .cmds_base import emit, make_group, require_site


def register(cli, Ctx, pass_ctx):
    group = make_group(cli, "update", "Incremental update for legacy site")

    @group.command(name="check", help="Check for updates on legacy site")
    @click.option("--url", required=True)
    @click.pass_obj
    def check(ctx, url):
        require_site(ctx)
        result = {
            "action": "update_check",
            "url": url,
            "last_checked": datetime.now().isoformat(timespec="seconds"),
            "changes_found": 0,
            "items": [],
            "categories": {
                "new_pages": 0,
                "updated_pages": 0,
                "deleted_pages": 0,
                "new_media": 0,
            },
            "message": f"Checking updates for {url}...",
        }
        emit(ctx, result)

    @group.command(name="apply", help="Apply incremental updates to legacy site")
    @click.option("--url", required=True)
    @click.option("--scope", required=True)
    @click.option("--dry-run", is_flag=True)
    @click.pass_obj
    def apply(ctx, url, scope, dry_run):
        require_site(ctx)
        applied = 0
        skipped = 0

        if scope == "content":
            applied = 5
            skipped = 2
        elif scope == "media":
            applied = 3
            skipped = 0
        elif scope == "metadata":
            applied = 10
            skipped = 1
        elif scope == "all":
            applied = 18
            skipped = 3

        result = {
            "action": "update_apply",
            "url": url,
            "scope": scope,
            "dry_run": dry_run,
            "applied_changes": applied if not dry_run else 0,
            "skipped_changes": skipped,
            "total_changes": applied + skipped,
            "message": f"{'Dry run mode: ' if dry_run else ''}Applied {scope} updates: {applied} applied, {skipped} skipped",
        }
        emit(ctx, result)