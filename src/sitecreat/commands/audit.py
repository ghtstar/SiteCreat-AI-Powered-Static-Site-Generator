"""Operation audit and change log commands (V1.4) — audit (4 command)"""

import os
import sys
import json
from datetime import datetime, timedelta

from . import _utils

HANDLERS = {}


def register(subparsers):
    p = subparsers.add_parser("audit", help="Operation audit and change log")
    sub = p.add_subparsers(dest="audit_cmd", metavar="<command>")

    sp = sub.add_parser("list", help="Audit log list")
    sp.add_argument("--user", help="Filter by user")
    sp.add_argument("--action", help="Filter by action")
    sp.add_argument("--date", help="Filter by date (YYYY-MM-DD)")

    sp = sub.add_parser("export", help="Export audit logs")
    sp.add_argument("--format", default="json", choices=["json", "csv", "yaml"])
    sp.add_argument("--from", dest="from_date", help="Start date")
    sp.add_argument("--to", dest="to_date", help="End date")

    sub.add_parser("stats", help="Audit statistics")

    sp = sub.add_parser("search", help="Full-text search audit logs")
    sp.add_argument("keyword", help="Search keywords")

    HANDLERS["audit"] = cmd_audit


def _get_log_path(ctx):
    if not ctx.site_dir:
        return os.path.join(os.path.expanduser("~/.sitecreat"), "audit-log.jsonl")
    return os.path.join(ctx.site_dir, "logs", "audit-log.jsonl")


def _load_logs(ctx):
    fp = _get_log_path(ctx)
    logs = []
    if os.path.exists(fp):
        with open(fp, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        logs.append(json.loads(line))
                    except json.JSONDecodeError:
                        pass
    return logs


def _append_log(ctx, entry):
    fp = _get_log_path(ctx)
    os.makedirs(os.path.dirname(fp), exist_ok=True)
    with open(fp, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False, default=str) + "\n")


def cmd_audit(args, ctx):
    cmd = args.audit_cmd
    if cmd == "list":
        _list(args, ctx)
    elif cmd == "export":
        _export(args, ctx)
    elif cmd == "stats":
        _stats(args, ctx)
    elif cmd == "search":
        _search(args, ctx)


def _list(args, ctx):
    logs = _load_logs(ctx)

    # filter
    if args.user:
        logs = [l for l in logs if l.get("user") == args.user]
    if args.action:
        logs = [l for l in logs if args.action in l.get("action", "")]
    if args.date:
        logs = [l for l in logs if l.get("time", "").startswith(args.date)]

    print(f"[Audit List] audit logs ({len(logs)} ):")
    for log in logs[-30:]:  # show recent 30 
        print(f"  [{log.get('time','')[:19]}] {log.get('user','system'):<10} {log.get('action',''):<20} {log.get('target','')}")
    if len(logs) > 30:
        print(f"  ... show recent 30 ( {len(logs)} )")


def _export(args, ctx):
    logs = _load_logs(ctx)

    # 日期范围filter
    if args.from_date:
        logs = [l for l in logs if l.get("time", "") >= args.from_date]
    if args.to_date:
        logs = [l for l in logs if l.get("time", "") <= args.to_date]

    export_dir = os.path.join(ctx.site_dir, "data", "audit") if ctx.site_dir else "audit-exports"
    os.makedirs(export_dir, exist_ok=True)
    filename = f"audit-export-{datetime.now().strftime('%Y%m%d%H%M%S')}.{args.format}"
    filepath = os.path.join(export_dir, filename)

    if args.format == "json":
        _utils.write_file(filepath, json.dumps(logs, indent=2, ensure_ascii=False, default=str))
    elif args.format == "yaml":
        import yaml
        _utils.write_file(filepath, yaml.dump(logs, allow_unicode=True, default_flow_style=False))
    elif args.format == "csv":
        import csv
        with open(filepath, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["time", "user", "action", "target", "details"])
            for log in logs:
                w.writerow([
                    log.get("time", ""), log.get("user", ""),
                    log.get("action", ""), log.get("target", ""),
                    json.dumps(log.get("details", {}), ensure_ascii=False),
                ])

    _utils.success(f"export {len(logs)} audit logs → {filepath}")


def _stats(args, ctx):
    logs = _load_logs(ctx)
    print(f"[Audit Stats] Audit statistics:")
    print(f"  总: {len(logs)}")

    # userstatistics
    by_user = {}
    for log in logs:
        u = log.get("user", "system")
        by_user[u] = by_user.get(u, 0) + 1
    print("\n  user:")
    for u, c in sorted(by_user.items(), key=lambda x: -x[1]):
        print(f"    {u:<15} {c}")

    # operationstatistics
    by_action = {}
    for log in logs:
        a = log.get("action", "unknown")
        by_action[a] = by_action.get(a, 0) + 1
    print("\n  operation:")
    for a, c in sorted(by_action.items(), key=lambda x: -x[1]):
        print(f"    {a:<20} {c}")

    # 日期statistics
    by_date = {}
    for log in logs:
        d = log.get("time", "")[:10]
        if d:
            by_date[d] = by_date.get(d, 0) + 1
    print("\n  日期:")
    for d, c in sorted(by_date.items())[-7:]:  # recent 7 天
        print(f"    {d}  {c}")


def _search(args, ctx):
    logs = _load_logs(ctx)
    keyword = args.keyword.lower()
    matches = []
    for log in logs:
        # all字段search
        log_str = json.dumps(log, ensure_ascii=False, default=str).lower()
        if keyword in log_str:
            matches.append(log)

    print(f"[Audit Search] keywords '{args.keyword}' matching {len(matches)} :")
    for log in matches[:30]:
        print(f"  [{log.get('time','')[:19]}] {log.get('user','system'):<10} {log.get('action',''):<20} {log.get('target','')}")
    if len(matches) > 30:
        print(f"  ... 显示前 30 ( {len(matches)} )")
