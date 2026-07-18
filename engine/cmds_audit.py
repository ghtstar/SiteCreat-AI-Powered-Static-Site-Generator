"""engine/cmds_audit.py — audit command group

Plan V1.0 §3: Operation Audit and Change Log
Actual integration: audit log file from cms/auth.py + site-level audit.log
"""

from __future__ import annotations

import json
from collections import Counter
from datetime import datetime
from pathlib import Path

import click

from .cmds_base import emit, make_group, require_site
from .core.utils import dump_yaml, ensure_dir, site_path


# ----------------------------------------
# Path Helpers
# ----------------------------------------

def _audit_dir(ctx) -> Path:
    d = site_path(ctx.site) / "audit"
    ensure_dir(d)
    return d


def _audit_file(ctx) -> Path:
    """CMS audit log (cms_audit.log)"""
    return site_path(ctx.site) / "cms_audit.log"


def _system_audit_file(ctx) -> Path:
    """System-level audit log (audit/system.log)"""
    return _audit_dir(ctx) / "system.log"


def _load_logs(ctx) -> list[dict]:
    """Load all audit log entries"""
    logs = []
    # CMS audit log
    for log_path in (_audit_file(ctx), _system_audit_file(ctx)):
        if not log_path.exists():
            continue
        with open(log_path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    entry = json.loads(line)
                    entry["_source"] = log_path.name
                    logs.append(entry)
                except json.JSONDecodeError:
                    continue
    return logs


def _append_system_log(ctx, entry: dict) -> None:
    """Write system audit log"""
    log_path = _system_audit_file(ctx)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def register(cli, Ctx, pass_ctx):
    group = make_group(cli, "audit", "Operation Audit and Change Log")

    # ----------------------------------------
    # list - Audit log list
    # ----------------------------------------
    @group.command(name="list", help="List audit logs")
    @click.option("--user")
    @click.option("--action")
    @click.option("--date")
    @click.option("--limit", default=100, type=int)
    @click.pass_obj
    def list_(ctx, user, action, date, limit):
        require_site(ctx)
        logs = _load_logs(ctx)
        # Filter
        if user:
            logs = [l for l in logs if l.get("username") == user or user in str(l.get("username", ""))]
        if action:
            logs = [l for l in logs if action in str(l.get("action", ""))]
        if date:
            logs = [l for l in logs if date in str(l.get("timestamp", ""))]
        # Sort: newest first
        logs = sorted(logs, key=lambda x: x.get("timestamp", ""), reverse=True)
        emit(ctx, {
            "total": len(logs),
            "returned": min(limit, len(logs)),
            "filters": {"user": user, "action": action, "date": date},
            "logs": logs[:limit],
        })

    # ----------------------------------------
    # export - Export audit logs
    # ----------------------------------------
    @group.command(name="export", help="Export audit logs")
    @click.option("--format", "format_", required=True, type=click.Choice(["json", "yaml", "csv"]))
    @click.option("--from", "from_")
    @click.option("--to")
    @click.pass_obj
    def export(ctx, format_, from_, to):
        require_site(ctx)
        logs = _load_logs(ctx)
        # Date range filter
        if from_:
            logs = [l for l in logs if l.get("timestamp", "") >= from_]
        if to:
            logs = [l for l in logs if l.get("timestamp", "") <= to]
        export_dir = _audit_dir(ctx) / "exports"
        ensure_dir(export_dir)
        timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        if format_ == "json":
            out = export_dir / f"audit-{timestamp}.json"
            out.write_text(json.dumps(logs, ensure_ascii=False, indent=2), encoding="utf-8")
        elif format_ == "yaml":
            out = export_dir / f"audit-{timestamp}.yaml"
            dump_yaml(logs, out)
        elif format_ == "csv":
            out = export_dir / f"audit-{timestamp}.csv"
            if logs:
                import csv
                with open(out, "w", encoding="utf-8", newline="") as f:
                    writer = csv.DictWriter(f, fieldnames=["timestamp", "action", "username", "message", "ip", "_source"])
                    writer.writeheader()
                # Reopen to append data (DictWriter handles special characters)
                with open(out, "a", encoding="utf-8", newline="") as f:
                    writer = csv.DictWriter(f, fieldnames=["timestamp", "action", "username", "message", "ip", "_source"])
                    for log in logs:
                        writer.writerow({k: log.get(k, "") for k in ["timestamp", "action", "username", "message", "ip", "_source"]})
            else:
                out.write_text("timestamp,action,username,message,ip,_source\n", encoding="utf-8")
        emit(ctx, {
            "status": "exported",
            "format": format_,
            "total_logs": len(logs),
            "path": str(out),
            "from": from_,
            "to": to,
        })

    # ----------------------------------------
    # stats - Audit statistics
    # ----------------------------------------
    @group.command(name="stats", help="Audit statistics")
    @click.pass_obj
    def stats(ctx):
        require_site(ctx)
        logs = _load_logs(ctx)
        # Stats by action
        action_counter = Counter(l.get("action", "unknown") for l in logs)
        # Stats by user
        user_counter = Counter(l.get("username", "unknown") for l in logs)
        # Stats by date
        date_counter = Counter(l.get("timestamp", "")[:10] for l in logs)
        # Stats by IP
        ip_counter = Counter(l.get("ip", "unknown") for l in logs)
        # Failed actions
        failed = [l for l in logs if "failed" in l.get("action", "") or "denied" in l.get("action", "")]
        # Stats by source
        source_counter = Counter(l.get("_source", "unknown") for l in logs)
        emit(ctx, {
            "total_logs": len(logs),
            "by_action": dict(action_counter.most_common(20)),
            "by_user": dict(user_counter.most_common(20)),
            "by_date": dict(sorted(date_counter.items())[-30:]),  # Last 30 days
            "by_ip": dict(ip_counter.most_common(20)),
            "by_source": dict(source_counter),
            "failed_count": len(failed),
            "failed_actions": failed[:10],
            "first_log": logs[0].get("timestamp") if logs else None,
            "last_log": logs[-1].get("timestamp") if logs else None,
        })

    # ----------------------------------------
    # search - Full-text search audit logs
    # ----------------------------------------
    @group.command(name="search", help="Full-text search audit logs")
    @click.argument("keyword")
    @click.option("--limit", default=50, type=int)
    @click.pass_obj
    def search(ctx, keyword, limit):
        require_site(ctx)
        logs = _load_logs(ctx)
        kw_lower = keyword.lower()
        results = []
        for log in logs:
            # Search in all fields
            text = json.dumps(log, ensure_ascii=False).lower()
            if kw_lower in text:
                results.append(log)
        results = sorted(results, key=lambda x: x.get("timestamp", ""), reverse=True)
        # Record the search operation itself
        _append_system_log(ctx, {
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "action": "audit.search",
            "username": "cli",
            "message": f"Search keyword: {keyword}",
            "ip": "local",
        })
        emit(ctx, {
            "keyword": keyword,
            "total_matches": len(results),
            "returned": min(limit, len(results)),
            "results": results[:limit],
        })
