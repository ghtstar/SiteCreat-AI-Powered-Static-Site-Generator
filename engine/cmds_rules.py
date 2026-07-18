"""engine/cmds_rules.py — rules command group (AI Adaptive Rule Engine V1.4)

Plan V1.4 §15: Adaptive Rule Engine
Local YAML storage for rules/sources/history, integrated with RuleEngine
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime
from pathlib import Path

import click
import yaml

from .cmds_base import emit, make_group, require_site
from .core.utils import dump_yaml, load_yaml, site_path
from .rule.rule_engine import RuleEngine


def _rules_dir(ctx) -> Path:
    d = site_path(ctx.site) / ".sitecreat" / "rules"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _rules_path(ctx) -> Path:
    return _rules_dir(ctx) / "rules.yaml"


def _sources_path(ctx) -> Path:
    return _rules_dir(ctx) / "sources.yaml"


def _history_path(ctx) -> Path:
    return _rules_dir(ctx) / "history.yaml"


def _auto_update_path(ctx) -> Path:
    return _rules_dir(ctx) / "auto_update.yaml"


def _load_rules(ctx) -> list:
    return load_yaml(_rules_path(ctx)) or []


def _save_rules(ctx, rules: list) -> None:
    dump_yaml(rules, _rules_path(ctx))


def _append_history(ctx, event: dict) -> None:
    hist = load_yaml(_history_path(ctx)) or []
    event.setdefault("timestamp", datetime.now().isoformat(timespec="seconds"))
    hist.append(event)
    dump_yaml(hist, _history_path(ctx))


def register(cli, Ctx, pass_ctx):
    group = make_group(cli, "rules", "AI Adaptive Rule Engine (V1.4)")

    @group.command(name="update", help="Fetch and update rules immediately")
    @click.pass_obj
    def update(ctx):
        require_site(ctx)
        # Load built-in rules from data/rules/
        builtin_dir = Path("data/rules")
        loaded = 0
        if builtin_dir.exists():
            existing = _load_rules(ctx)
            existing_ids = {r.get("name") for r in existing}
            for f in builtin_dir.glob("*.yaml"):
                try:
                    content = load_yaml(f) or {}
                    rules_in_file = content.get("rules", []) if isinstance(content, dict) else content
                    for r in rules_in_file:
                        if r.get("name") not in existing_ids:
                            r.setdefault("id", f"rule-{uuid.uuid4().hex[:8]}")
                            r.setdefault("status", "active")
                            r.setdefault("source", str(f))
                            r.setdefault("added_at", datetime.now().isoformat(timespec="seconds"))
                            existing.append(r)
                            existing_ids.add(r.get("name"))
                            loaded += 1
                    _save_rules(ctx, existing)
                except Exception:
                    pass
        _append_history(ctx, {"event": "update", "loaded": loaded})
        emit(ctx, {"status": "updated", "new_rules_loaded": loaded, "total": len(_load_rules(ctx))})

    @group.command(name="list", help="List all rules")
    @click.option("--category")
    @click.option("--status")
    @click.pass_obj
    def list_(ctx, category, status):
        require_site(ctx)
        rules = _load_rules(ctx)
        if category:
            rules = [r for r in rules if r.get("category") == category or r.get("condition", {}).get("category") == category]
        if status:
            rules = [r for r in rules if r.get("status") == status]
        emit(ctx, {"rules": rules, "total": len(rules)})

    @group.command(name="show", help="Show rule details")
    @click.option("--id", "id_", required=True)
    @click.pass_obj
    def show(ctx, id_):
        require_site(ctx)
        rules = _load_rules(ctx)
        rule = next((r for r in rules if r.get("id") == id_ or r.get("name") == id_), None)
        if not rule:
            emit(ctx, {"error": "Rule does not exist"})
            return
        emit(ctx, rule)

    @group.command(name="pending", help="Pending rules")
    @click.pass_obj
    def pending(ctx):
        require_site(ctx)
        rules = _load_rules(ctx)
        pending_rules = [r for r in rules if r.get("status") == "pending"]
        emit(ctx, {"pending": pending_rules, "total": len(pending_rules)})

    @group.command(name="apply", help="Apply rules")
    @click.option("--id", "id_")
    @click.option("--all-safe", is_flag=True)
    @click.pass_obj
    def apply(ctx, id_, all_safe):
        require_site(ctx)
        rules = _load_rules(ctx)
        engine = RuleEngine()
        # Load rules into engine
        for r in rules:
            try:
                engine.add_rule(r.get("name", ""), r.get("condition", {}), r.get("action", {}), r.get("priority", 0))
            except Exception:
                pass
        applied = []
        if id_:
            rule = next((r for r in rules if r.get("id") == id_ or r.get("name") == id_), None)
            if not rule:
                emit(ctx, {"error": "Rule does not exist"})
                return
            rule["status"] = "applied"
            rule["applied_at"] = datetime.now().isoformat(timespec="seconds")
            applied.append(rule.get("id"))
        elif all_safe:
            for r in rules:
                if r.get("status") in ("active", "pending") and r.get("priority", 0) < 50:
                    r["status"] = "applied"
                    r["applied_at"] = datetime.now().isoformat(timespec="seconds")
                    applied.append(r.get("id"))
        _save_rules(ctx, rules)
        _append_history(ctx, {"event": "apply", "ids": applied})
        emit(ctx, {"status": "applied", "applied": applied, "count": len(applied)})

    @group.command(name="dismiss", help="Dismiss rule")
    @click.option("--id", "id_", required=True)
    @click.option("--reason")
    @click.pass_obj
    def dismiss(ctx, id_, reason):
        require_site(ctx)
        rules = _load_rules(ctx)
        rule = next((r for r in rules if r.get("id") == id_ or r.get("name") == id_), None)
        if not rule:
            emit(ctx, {"error": "Rule does not exist"})
            return
        rule["status"] = "dismissed"
        rule["dismissed_at"] = datetime.now().isoformat(timespec="seconds")
        rule["dismiss_reason"] = reason or ""
        _save_rules(ctx, rules)
        _append_history(ctx, {"event": "dismiss", "id": id_, "reason": reason})
        emit(ctx, {"status": "dismissed", "id": id_, "reason": reason})

    @group.command(name="history", help="Rule change history")
    @click.pass_obj
    def history(ctx):
        require_site(ctx)
        hist = load_yaml(_history_path(ctx)) or []
        # Reverse order
        hist = sorted(hist, key=lambda x: x.get("timestamp", ""), reverse=True)
        emit(ctx, {"history": hist, "total": len(hist)})

    @group.command(name="export", help="Export rule package")
    @click.option("--file", "file_", required=True)
    @click.pass_obj
    def export(ctx, file_):
        require_site(ctx)
        rules = _load_rules(ctx)
        sources = load_yaml(_sources_path(ctx)) or []
        history = load_yaml(_history_path(ctx)) or []
        package = {
            "site": ctx.site,
            "exported_at": datetime.now().isoformat(timespec="seconds"),
            "rules": rules,
            "sources": sources,
            "history": history,
        }
        out = Path(file_)
        if out.suffix.lower() == ".json":
            out.write_text(json.dumps(package, indent=2, ensure_ascii=False), encoding="utf-8")
        else:
            out.write_text(yaml.dump(package, allow_unicode=True, default_flow_style=False), encoding="utf-8")
        emit(ctx, {"status": "exported", "file": str(out), "rules": len(rules), "sources": len(sources)})

    @group.command(name="import", help="Import rule package")
    @click.option("--file", "file_", required=True)
    @click.option("--force", is_flag=True, help="Overwrite existing rules")
    @click.pass_obj
    def import_(ctx, file_, force):
        require_site(ctx)
        f = Path(file_)
        if not f.exists():
            emit(ctx, {"error": f"File does not exist: {file_}"})
            return
        try:
            if f.suffix.lower() == ".json":
                package = json.loads(f.read_text(encoding="utf-8"))
            else:
                package = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
        except Exception as e:
            emit(ctx, {"error": f"Parsing failed: {e}"})
            return
        new_rules = package.get("rules", [])
        if force:
            _save_rules(ctx, new_rules)
            imported = len(new_rules)
        else:
            existing = _load_rules(ctx)
            existing_names = {r.get("name") for r in existing}
            added = 0
            for r in new_rules:
                if r.get("name") not in existing_names:
                    r.setdefault("id", f"rule-{uuid.uuid4().hex[:8]}")
                    existing.append(r)
                    existing_names.add(r.get("name"))
                    added += 1
            _save_rules(ctx, existing)
            imported = added
        if package.get("sources"):
            dump_yaml(package["sources"], _sources_path(ctx))
        _append_history(ctx, {"event": "import", "file": file_, "imported": imported, "force": force})
        emit(ctx, {"status": "imported", "imported": imported, "force": force})

    @group.command(name="sources", help="List rule sources")
    @click.pass_obj
    def sources(ctx):
        require_site(ctx)
        src = load_yaml(_sources_path(ctx)) or []
        # Also include built-in from data/rules/
        builtin_dir = Path("data/rules")
        builtin = []
        if builtin_dir.exists():
            for f in builtin_dir.glob("*.yaml"):
                builtin.append({"name": f.stem, "type": "builtin", "path": str(f)})
        emit(ctx, {"custom_sources": src, "builtin_sources": builtin, "total": len(src) + len(builtin)})

    @group.command(name="add-source", help="Add rule source")
    @click.option("--url", required=True)
    @click.option("--name", help="sourcename")
    @click.pass_obj
    def add_source(ctx, url, name):
        require_site(ctx)
        src = load_yaml(_sources_path(ctx)) or []
        src.append({
            "name": name or url.split("/")[-1] or url,
            "url": url,
            "added_at": datetime.now().isoformat(timespec="seconds"),
            "last_fetch": None,
        })
        dump_yaml(src, _sources_path(ctx))
        _append_history(ctx, {"event": "add_source", "url": url})
        emit(ctx, {"status": "added", "url": url, "total_sources": len(src)})

    @group.command(name="anomalies", help="Anomaly detection")
    @click.pass_obj
    def anomalies(ctx):
        require_site(ctx)
        rules = _load_rules(ctx)
        # Detect anomalies: duplicate rules, unapplied high-priority rules, etc.
        anomalies_list = []
        seen_names = {}
        for r in rules:
            # Duplicate detection
            name = r.get("name")
            if name in seen_names:
                anomalies_list.append({"type": "duplicate_name", "rule": name, "severity": "medium"})
            seen_names[name] = True
            # High priority not applied
            if r.get("priority", 0) >= 80 and r.get("status") != "applied":
                anomalies_list.append({
                    "type": "high_priority_not_applied",
                    "rule": r.get("id"),
                    "name": name,
                    "priority": r.get("priority"),
                    "severity": "high",
                })
            # Missing condition
            if not r.get("condition"):
                anomalies_list.append({"type": "missing_condition", "rule": r.get("id"), "severity": "high"})
        emit(ctx, {"anomalies": anomalies_list, "total": len(anomalies_list)})

    @group.command(name="auto-update", help="Scheduled rule update management")
    @click.option("--start", is_flag=True)
    @click.option("--status", "show_status", is_flag=True)
    @click.option("--stop", is_flag=True)
    @click.option("--interval", default="24h", help="Update interval")
    @click.pass_obj
    def auto_update(ctx, start, show_status, stop, interval):
        require_site(ctx)
        cfg_path = _auto_update_path(ctx)
        cfg = load_yaml(cfg_path) or {"enabled": False, "interval": "24h"}
        if start:
            cfg["enabled"] = True
            cfg["interval"] = interval
            cfg["started_at"] = datetime.now().isoformat(timespec="seconds")
            dump_yaml(cfg, cfg_path)
            emit(ctx, {"status": "started", "interval": interval, "next_run": "Triggered by daemon later"})
        elif stop:
            cfg["enabled"] = False
            cfg["stopped_at"] = datetime.now().isoformat(timespec="seconds")
            dump_yaml(cfg, cfg_path)
            emit(ctx, {"status": "stopped"})
        elif show_status:
            emit(ctx, {"config": cfg})
        else:
            emit(ctx, {"config": cfg, "usage": "Use --start/--stop/--status"})
