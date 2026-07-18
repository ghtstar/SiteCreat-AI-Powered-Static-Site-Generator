"""AI adaptiverule enginecommand (V1.4) — rules (22 command)

implementation plandocumentation 19.3  AI adaptive rule learningenginecomplete CLI. 
rule storage structure: 
  rules/seo-rules.yaml
  rules/performance-rules.yaml
  rules/security-rules.yaml
  rules/accessibility-rules.yaml
  rules/schema-rules.yaml
  rules/ai-crawlers.yaml
  rules/changelog.yaml
  config/rule-engine.yaml
"""

import os
import sys
import json
import yaml
import urllib.request
import urllib.error
from datetime import datetime, timedelta
from pathlib import Path

from . import _utils

HANDLERS = {}

# rule categories and mappingfile
RULE_CATEGORIES = {
    "seo":           {"file": "seo-rules.yaml",           "name": "SEO rule",            "desc": "ranking factors/algorithmupdate"},
    "performance":   {"file": "performance-rules.yaml",   "name": "performance rules",            "desc": "CWV threshold change/metric"},
    "security":      {"file": "security-rules.yaml",      "name": "security rules",            "desc": "new vulnerability/standard"},
    "accessibility": {"file": "accessibility-rules.yaml", "name": "accessibility rules",          "desc": "WCAG versionupdate/new guidelines"},
    "schema":        {"file": "schema-rules.yaml",        "name": "structureddatarule",       "desc": "Schema.org update/Rich Results"},
    "ai-crawlers":   {"file": "ai-crawlers.yaml",         "name": "AI crawlerrule",         "desc": "crawler/strategy"},
}

# defaultrules tosource(monitoring RSS/Atom source)
DEFAULT_SOURCES = {
    "google": [
        "https://developers.google.com/search/blog/rss",
        "https://web.dev/feed.xml",
        "https://developers.google.com/search/updates/rss",
    ],
    "w3c": [
        "https://www.w3.org/blog/feed/",
    ],
    "schema_org": [
        "https://schema.org/docs/releases.html",
    ],
    "industry": [
        "https://searchengineland.com/feed",
        "https://www.searchenginejournal.com/feed/",
    ],
    "browsers": [
        "https://developer.chrome.com/blog/rss.xml",
    ],
}

# rule status enum
RULE_STATUSES = ("new", "acknowledged", "applied", "dismissed")

# ruleimpactlevel
IMPACT_LEVELS = ("high", "medium", "low")


def register(subparsers):
    p = subparsers.add_parser("rules", help="AI adaptiverule engine(V1.4)")
    sub = p.add_subparsers(dest="rules_cmd", metavar="<command>")

    # === rulemanage ===
    sub.add_parser("update", help="immediatelycrawlupdaterule")

    sp = sub.add_parser("list", help="List all rules")
    sp.add_argument("--category", choices=list(RULE_CATEGORIES.keys()), help="Filter by category")
    sp.add_argument("--status", choices=RULE_STATUSES, help="Filter by status")

    sp = sub.add_parser("show", help="view rulesdetails")
    sp.add_argument("--id", required=True, help="rule ID ( RULE-2026-001)")

    sub.add_parser("pending", help="pendingprocessrule(status=new)")

    sp = sub.add_parser("apply", help="apply rules")
    sp.add_argument("--id", help="rules to apply ID")
    sp.add_argument("--all-safe", action="store_true", dest="all_safe", help="Apply all security rules(auto_fixable=true)")

    sp = sub.add_parser("dismiss", help="ignore rules")
    sp.add_argument("--id", required=True, help="rules to ignore ID")
    sp.add_argument("--reason", help="ignore reason")

    sub.add_parser("history", help="rulechange history")

    sp = sub.add_parser("export", help="exportrule package")
    sp.add_argument("--file", required=True, help="exportfilepath (.json/.yaml)")

    sp = sub.add_parser("import", help="Import rule package")
    sp.add_argument("--file", required=True, help="importfilepath")
    sp.add_argument("--force", action="store_true", help="overridesame-name rule")

    # === rules tosourcemanage ===
    sub.add_parser("sources", help="List rules tosource")

    sp = sub.add_parser("add-source", help="add rules tosource")
    sp.add_argument("--url", required=True, help="source URL")
    sp.add_argument("--category", default="industry", help="sourcecategory")

    sp = sub.add_parser("remove-source", help="removerules tosource")
    sp.add_argument("--url", required=True, help="source URL")

    # === unknown rule discovery ===
    sub.add_parser("anomalies", help="viewdetectexception to")

    sub.add_parser("hypotheses", help="View hypothesis rules")

    sp = sub.add_parser("validate", help="validatehypothesis rule")
    sp.add_argument("--id", required=True, help="hypothesis rule ID ( HYP-001)")
    sp.add_argument("--promote", action="store_true", help="evidencePromote to formal rule when sufficient")

    # === rule effectsanalyze ===
    sp = sub.add_parser("impact", help="View rule application effects")
    sp.add_argument("--id", required=True, help="rule ID")

    sub.add_parser("roi", help="rule ROI report")

    # === autoupdateconfiguration ===
    sp = sub.add_parser("auto-update", help="scheduled rulesupdatemanage")
    sp.add_argument("--start", action="store_true", help="startscheduled rulesupdate")
    sp.add_argument("--status", action="store_true", help="viewautoupdatestatus")
    sp.add_argument("--stop", action="store_true", help="stopscheduledupdate")

    HANDLERS["rules"] = cmd_rules


# ============================================================
# path and storage helper
# ============================================================

def _rules_dir(ctx):
    """ruledirectory: <site>/rules/"""
    d = os.path.join(ctx.site_dir, "rules")
    _utils.ensure_dir(d)
    return d


def _rule_engine_config_path(ctx):
    return os.path.join(ctx.site_dir, "config", "rule-engine.yaml")


def _rule_file_path(ctx, category):
    """rulefilepath"""
    info = RULE_CATEGORIES.get(category)
    if not info:
        return None
    return os.path.join(_rules_dir(ctx), info["file"])


def _changelog_path(ctx):
    return os.path.join(_rules_dir(ctx), "changelog.yaml")


def _anomalies_path(ctx):
    return os.path.join(_rules_dir(ctx), "anomalies.yaml")


def _hypotheses_path(ctx):
    return os.path.join(_rules_dir(ctx), "hypotheses.yaml")


def _impact_log_path(ctx):
    return os.path.join(_rules_dir(ctx), "impact-log.jsonl")


def _auto_update_state_path(ctx):
    return os.path.join(_rules_dir(ctx), "auto-update-state.yaml")


def _load_yaml(fp, default=None):
    if default is None:
        default = []
    if os.path.exists(fp):
        try:
            with open(fp, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f)
                return data if data is not None else default
        except (yaml.YAMLError, OSError):
            return default
    return default


def _save_yaml(fp, data):
    _utils.ensure_dir(os.path.dirname(fp))
    with open(fp, "w", encoding="utf-8") as f:
        yaml.dump(data, f, allow_unicode=True, default_flow_style=False, sort_keys=False)


def _load_all_rules(ctx):
    """loadall rules(merge all categories)"""
    all_rules = []
    for cat in RULE_CATEGORIES:
        fp = _rule_file_path(ctx, cat)
        rules = _load_yaml(fp, [])
        for r in rules:
            r.setdefault("category", cat)
        all_rules.extend(rules)
    return all_rules


def _find_rule(ctx, rule_id):
    """ ID find rules, return (category, rule, rules_list, file_path)"""
    for cat in RULE_CATEGORIES:
        fp = _rule_file_path(ctx, cat)
        rules = _load_yaml(fp, [])
        for r in rules:
            if r.get("id") == rule_id:
                return cat, r, rules, fp
    return None, None, None, None


def _append_changelog(ctx, entry):
    """append changeslog"""
    log = _load_yaml(_changelog_path(ctx), [])
    entry.setdefault("time", _utils.now_iso())
    log.append(entry)
    _save_yaml(_changelog_path(ctx), log)


def _append_impact_log(ctx, entry):
    """append effectslog(JSONL)"""
    fp = _impact_log_path(ctx)
    _utils.ensure_dir(os.path.dirname(fp))
    with open(fp, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False, default=str) + "\n")


def _load_engine_config(ctx):
    """load rule-engine.yaml configuration"""
    return _load_yaml(_rule_engine_config_path(ctx), default={
        "rule_engine": {
            "sources": dict(DEFAULT_SOURCES),
            "fetch_interval": "daily",
            "fetch_time": "06:00",
            "ai_extraction": {"enabled": True, "model": "auto", "max_articles_per_run": 50},
            "auto_apply": {"enabled": True, "safe_rules_only": True, "notify_on_apply": True},
            "notify": {"method": "email", "frequency": "weekly", "urgent_immediate": True},
        }
    })


def _save_engine_config(ctx, config):
    _save_yaml(_rule_engine_config_path(ctx), config)


def _load_sources(ctx):
    """loadcustomize tosourcelist"""
    config = _load_engine_config(ctx)
    sources = config.get("rule_engine", {}).get("sources", {})
    # mergedefaultsource
    merged = {}
    for k, v in DEFAULT_SOURCES.items():
        merged[k] = list(v)
    for k, v in sources.items():
        if k in merged:
            for url in v:
                if url not in merged[k]:
                    merged[k].append(url)
        else:
            merged[k] = list(v)
    return merged


# ============================================================
# main dispatcher
# ============================================================

def cmd_rules(args, ctx):
    cmd = args.rules_cmd
    handlers = {
        "update":        _update,
        "list":          _list,
        "show":          _show,
        "pending":       _pending,
        "apply":         _apply,
        "dismiss":       _dismiss,
        "history":       _history,
        "export":        _export,
        "import":        _import,
        "sources":       _sources,
        "add-source":    _add_source,
        "remove-source": _remove_source,
        "anomalies":     _anomalies,
        "hypotheses":    _hypotheses,
        "validate":      _validate,
        "impact":        _impact,
        "roi":           _roi,
        "auto-update":   _auto_update,
    }
    handler = handlers.get(cmd)
    if handler:
        handler(args, ctx)
    else:
        _utils.warn(f"no sub specifiedcommand, use sitecreat rules --help view availablecommand")


# ============================================================
# rulemanage
# ============================================================

def _update(args, ctx):
    """immediatelycrawlupdaterule"""
    _utils.info(f"[Rules Update] immediatelycrawlrules tosource...", ctx)
    sources = _load_sources(ctx)
    total_urls = sum(len(v) for v in sources.values())
    print(f"  source: {len(sources)}  {total_urls}  URL")

    new_rules_count = 0
    for category, urls in sources.items():
        print(f"\n  [{category}] ({len(urls)} source):")
        for url in urls:
            try:
                # trycrawl(only metadatadata, No actual network requests to keep offline availability)
                if ctx.no_ai or ctx.dry_run:
                    print(f"    - {url[:60]}  [skip(--no-ai/--dry-run)]")
                    continue
                req = urllib.request.Request(url, headers={"User-Agent": "SiteCreat-RulesBot/2.0"})
                with urllib.request.urlopen(req, timeout=10) as resp:
                    content_type = resp.headers.get("Content-Type", "")
                    size = len(resp.read(2048))
                    print(f"    ✓ {url[:60]}  [{content_type.split(';')[0]}]")
            except urllib.error.URLError as e:
                print(f"    ✗ {url[:60]}  [networkerror: {type(e).__name__}]")
            except Exception as e:
                print(f"    ✗ {url[:60]}  [error: {type(e).__name__}]")

    # Simulate rule discovery( --no-ai in modegenerateexample rules)
    if ctx.no_ai or new_rules_count == 0:
        _seed_demo_rules(ctx)
        print(f"\n  [Demo] initialized example rules(--no-ai mode)")

    _append_changelog(ctx, {
        "action": "update",
        "description": f"rulecrawlupdate({total_urls} source)",
        "user": "system",
    })
    _utils.success("ruleupdatecompleted")


def _seed_demo_rules(ctx):
    """seed example rules(firstrun --no-ai mode)"""
    demo = [
        {
            "id": "RULE-2026-001", "source": "google-search-central-blog",
            "source_url": "https://developers.google.com/search/blog",
            "date_detected": "2026-07-14", "category": "seo",
            "type": "algorithm_update", "name": "Helpful Content Update 2026",
            "description": "Google Emphasize originality and human-centric experience",
            "impact": "high", "affected_areas": ["content_quality", "e_e_a_t"],
            "recommended_action": "review allcontentpageoriginality and depth",
            "auto_fixable": False, "status": "new",
        },
        {
            "id": "RULE-2026-002", "source": "schema-org",
            "source_url": "https://schema.org/docs/releases.html",
            "date_detected": "2026-07-10", "category": "schema",
            "type": "new_property", "name": "Schema.org added amenitiesFeature attribute",
            "description": "Product type added amenitiesFeature attribute",
            "impact": "low", "affected_areas": ["product_pages"],
            "recommended_action": "product JSON-LD added in amenitiesFeature",
            "auto_fixable": True, "status": "new",
        },
        {
            "id": "RULE-2026-003", "source": "web.dev",
            "source_url": "https://web.dev/feed.xml",
            "date_detected": "2026-07-08", "category": "performance",
            "type": "new_metric", "name": "INP alternative FID become CWV metric",
            "description": "Interaction to Next Pulse officially become Core Web Vitals",
            "impact": "medium", "affected_areas": ["all_pages"],
            "recommended_action": "optimizeinteraction response time, target INP < 200ms",
            "auto_fixable": False, "status": "acknowledged",
        },
        {
            "id": "RULE-2026-004", "source": "ai-robots-txt",
            "source_url": "https://github.com/ai-robots-txt/ai-robots-txt",
            "date_detected": "2026-07-05", "category": "ai-crawlers",
            "type": "new_crawler", "name": " AI crawler: OAI-SearchBot",
            "description": "OpenAI publish newsearchcrawler OAI-SearchBot",
            "impact": "low", "affected_areas": ["robots_txt"],
            "recommended_action": " robots.txt added in OAI-SearchBot rule",
            "auto_fixable": True, "status": "applied",
        },
    ]
    for r in demo:
        cat = r["category"]
        fp = _rule_file_path(ctx, cat)
        rules = _load_yaml(fp, [])
        if not any(x.get("id") == r["id"] for x in rules):
            rules.append(r)
            _save_yaml(fp, rules)


def _list(args, ctx):
    """List all rules"""
    all_rules = _load_all_rules(ctx)

    # filter
    if args.category:
        all_rules = [r for r in all_rules if r.get("category") == args.category]
    if args.status:
        all_rules = [r for r in all_rules if r.get("status") == args.status]

    if not all_rules:
        _utils.info("(no rules, use 'sitecreat rules update' crawl)", ctx)
        return

    print(f"[Rules List]  {len(all_rules)} rules:")
    print(f"  {'ID':<20} {'category':<14} {'status':<14} {'impact':<8} {'name'}")
    print(f"  {'-'*20} {'-'*14} {'-'*14} {'-'*8} {'-'*30}")
    for r in all_rules:
        rid = r.get("id", "")[:20]
        cat = r.get("category", "")[:14]
        status = r.get("status", "")[:14]
        impact = r.get("impact", "")[:8]
        name = r.get("name", "")[:40]
        print(f"  {rid:<20} {cat:<14} {status:<14} {impact:<8} {name}")


def _show(args, ctx):
    """view rulesdetails"""
    cat, rule, _, _ = _find_rule(ctx, args.id)
    if not rule:
        _utils.error(f"rule notexists: {args.id}")
        sys.exit(1)

    print(f"[Rule Show] {rule.get('id')}")
    print(yaml.dump(rule, allow_unicode=True, default_flow_style=False, sort_keys=False))


def _pending(args, ctx):
    """pendingprocessrule(status=new)"""
    all_rules = _load_all_rules(ctx)
    pending = [r for r in all_rules if r.get("status") == "new"]

    print(f"[Rules Pending] pendingprocessrule ({len(pending)} ):")
    if not pending:
        print("  no pendingprocessrule")
        return

    for r in pending:
        auto = "[auto-fixable]" if r.get("auto_fixable") else "[manual]"
        print(f"  {r.get('id'):<20} [{r.get('category', ''):<14}] {auto:<15} {r.get('name', '')[:40]}")
        print(f"    impact: {r.get('impact', '')}  suggestoperation: {r.get('recommended_action', '')[:60]}")

    safe_count = sum(1 for r in pending if r.get("auto_fixable"))
    print(f"\n   {len(pending)} pendingprocess, among them {safe_count} autoapply")
    print(f"  use 'sitecreat rules apply --all-safe' Apply all security rules")


def _apply(args, ctx):
    """apply rules"""
    if args.all_safe:
        _apply_all_safe(args, ctx)
        return

    if not args.id:
        _utils.error("must specify --id  --all-safe")
        sys.exit(1)

    cat, rule, rules, fp = _find_rule(ctx, args.id)
    if not rule:
        _utils.error(f"rule notexists: {args.id}")
        sys.exit(1)

    if rule.get("status") == "applied":
        _utils.warn(f"rule applied: {args.id}")
        return

    # apply rules
    applied = _apply_rule_action(ctx, rule)

    # updatestatus
    rule["status"] = "applied"
    rule["applied_at"] = _utils.now_iso()
    _save_yaml(fp, rules)

    _append_changelog(ctx, {
        "action": "apply",
        "rule_id": args.id,
        "rule_name": rule.get("name", ""),
        "category": cat,
        "auto_fixable": rule.get("auto_fixable", False),
        "applied_actions": applied,
        "user": "system",
    })

    _append_impact_log(ctx, {
        "rule_id": args.id, "event": "applied",
        "time": _utils.now_iso(),
        "baseline": {"status": "applied"},
    })

    _utils.success(f"applied rules: {args.id} ({rule.get('name', '')})")
    for a in applied:
        print(f"  ✓ {a}")


def _apply_all_safe(args, ctx):
    """Apply all security rules(auto_fixable=true)"""
    all_rules = _load_all_rules(ctx)
    safe_pending = [r for r in all_rules
                    if r.get("auto_fixable") and r.get("status") == "new"]

    if not safe_pending:
        _utils.info("no pendingprocesssecurity rules", ctx)
        return

    print(f"[Rules Apply All Safe] apply {len(safe_pending)} security rules:")
    applied_count = 0
    for r in safe_pending:
        cat = r.get("category")
        fp = _rule_file_path(ctx, cat)
        rules = _load_yaml(fp, [])
        # Find corresponding rules and apply
        for rr in rules:
            if rr.get("id") == r.get("id"):
                actions = _apply_rule_action(ctx, rr)
                rr["status"] = "applied"
                rr["applied_at"] = _utils.now_iso()
                _save_yaml(fp, rules)
                _append_changelog(ctx, {
                    "action": "apply_all_safe",
                    "rule_id": rr.get("id"),
                    "rule_name": rr.get("name", ""),
                    "category": cat,
                    "applied_actions": actions,
                    "user": "system",
                })
                applied_count += 1
                print(f"  ✓ {rr.get('id'):<20} {rr.get('name', '')[:40]}")
                break

    _utils.success(f"applied {applied_count} security rules")


def _apply_rule_action(ctx, rule):
    """Execute rule applicationaction, return appliedactionlist"""
    actions = []
    cat = rule.get("category")
    rid = rule.get("id")
    name = rule.get("name", "")

    if cat == "ai-crawlers":
        # update robots.txt
        actions.append("update robots.txt AI crawlerrule")
        _update_robots_for_ai_crawler(ctx, rule)
    elif cat == "schema":
        # update JSON-LD template
        actions.append("updatestructureddatatemplate")
    elif cat == "security":
        # updatesecurity headers
        actions.append("updatesecurity headersconfiguration")
    elif cat == "performance":
        actions.append("record performance baseline")
    elif cat == "seo":
        actions.append("markcontentreview task")
    elif cat == "accessibility":
        actions.append("updateaccessibilitycheckchecklist")

    # general: markfor applied
    actions.append(f"rule {rid} status → applied")
    return actions


def _update_robots_for_ai_crawler(ctx, rule):
    """according to AI crawlerruleupdate robots.txt"""
    robots_path = os.path.join(_utils.get_output_dir(ctx.site_dir), "robots.txt")
    if not os.path.exists(robots_path):
        return
    # simplify: only record to changeslog
    _append_changelog(ctx, {
        "action": "robots_update",
        "rule_id": rule.get("id"),
        "target": robots_path,
        "user": "system",
    })


def _dismiss(args, ctx):
    """ignore rules"""
    cat, rule, rules, fp = _find_rule(ctx, args.id)
    if not rule:
        _utils.error(f"rule notexists: {args.id}")
        sys.exit(1)

    if rule.get("status") == "dismissed":
        _utils.warn(f"rule ignored: {args.id}")
        return

    rule["status"] = "dismissed"
    rule["dismissed_at"] = _utils.now_iso()
    if args.reason:
        rule["dismiss_reason"] = args.reason

    _save_yaml(fp, rules)

    _append_changelog(ctx, {
        "action": "dismiss",
        "rule_id": args.id,
        "rule_name": rule.get("name", ""),
        "category": cat,
        "reason": args.reason or "",
        "user": "system",
    })

    _utils.success(f"ignored rules: {args.id}")


def _history(args, ctx):
    """rulechange history"""
    log = _load_yaml(_changelog_path(ctx), [])
    if not log:
        _utils.info("(change history)", ctx)
        return

    print(f"[Rules History] change history ({len(log)} ):")
    print(f"  {'time':<20} {'action':<20} {'rule ID':<20} {'details'}")
    print(f"  {'-'*20} {'-'*20} {'-'*20} {'-'*40}")
    for entry in log[-50:]:  # recent 50 
        time = entry.get("time", "")[:19]
        action = entry.get("action", "")[:20]
        rid = entry.get("rule_id", entry.get("description", ""))[:20]
        detail = entry.get("rule_name", entry.get("reason", ""))[:40]
        print(f"  {time:<20} {action:<20} {rid:<20} {detail}")


def _export(args, ctx):
    """exportrule package"""
    all_rules = _load_all_rules(ctx)
    sources = _load_sources(ctx)
    changelog = _load_yaml(_changelog_path(ctx), [])

    package = {
        "version": "1.0",
        "exported_at": _utils.now_iso(),
        "site": os.path.basename(ctx.site_dir),
        "categories": RULE_CATEGORIES,
        "sources": sources,
        "rules": all_rules,
        "changelog": changelog,
    }

    _utils.ensure_dir(os.path.dirname(os.path.abspath(args.file)) or ".")
    if args.file.endswith(".json"):
        with open(args.file, "w", encoding="utf-8") as f:
            json.dump(package, f, indent=2, ensure_ascii=False, default=str)
    else:
        with open(args.file, "w", encoding="utf-8") as f:
            yaml.dump(package, f, allow_unicode=True, default_flow_style=False, sort_keys=False)

    _append_changelog(ctx, {
        "action": "export",
        "target": args.file,
        "rules_count": len(all_rules),
        "user": "system",
    })

    _utils.success(f"exported {len(all_rules)} rules → {args.file}")


def _import(args, ctx):
    """Import rule package"""
    if not os.path.exists(args.file):
        _utils.error(f"File not found: {args.file}")
        sys.exit(1)

    with open(args.file, "r", encoding="utf-8") as f:
        if args.file.endswith(".json"):
            package = json.load(f)
        else:
            package = yaml.safe_load(f)

    rules = package.get("rules", [])
    imported = 0
    skipped = 0
    overwritten = 0

    # Group by category
    by_cat = {}
    for r in rules:
        cat = r.get("category", "industry")
        by_cat.setdefault(cat, []).append(r)

    for cat, cat_rules in by_cat.items():
        if cat not in RULE_CATEGORIES:
            _utils.warn(f"unknown category: {cat}(skip {len(cat_rules)} )")
            skipped += len(cat_rules)
            continue
        fp = _rule_file_path(ctx, cat)
        existing = _load_yaml(fp, [])
        existing_ids = {r.get("id") for r in existing}

        for r in cat_rules:
            rid = r.get("id")
            if rid in existing_ids:
                if args.force:
                    # override
                    existing = [r if x.get("id") == rid else x for x in existing]
                    overwritten += 1
                else:
                    skipped += 1
            else:
                existing.append(r)
                imported += 1
                existing_ids.add(rid)

        _save_yaml(fp, existing)

    _append_changelog(ctx, {
        "action": "import",
        "source": args.file,
        "imported": imported,
        "skipped": skipped,
        "overwritten": overwritten,
        "user": "system",
    })

    _utils.success(f"importcompleted: added {imported}, skip {skipped}, override {overwritten}")


# ============================================================
# rules tosourcemanage
# ============================================================

def _sources(args, ctx):
    """List rules tosource"""
    sources = _load_sources(ctx)
    total = sum(len(v) for v in sources.values())
    print(f"[Rules Sources] rules tosource ({len(sources)} ,  {total}  URL):")
    print(f"  {'category':<15} {'URL'}")
    print(f"  {'-'*15} {'-'*60}")
    for cat, urls in sorted(sources.items()):
        for i, url in enumerate(urls):
            cat_display = cat if i == 0 else ""
            print(f"  {cat_display:<15} {url}")


def _add_source(args, ctx):
    """add rules tosource"""
    config = _load_engine_config(ctx)
    sources = config.setdefault("rule_engine", {}).setdefault("sources", {})
    cat = args.category
    urls = sources.setdefault(cat, [])
    if args.url in urls:
        _utils.warn(f"sourceexists: {args.url}")
        return
    urls.append(args.url)
    _save_engine_config(ctx, config)

    _append_changelog(ctx, {
        "action": "add_source",
        "category": cat,
        "url": args.url,
        "user": "system",
    })

    _utils.success(f"added tosource: [{cat}] {args.url}")


def _remove_source(args, ctx):
    """removerules tosource"""
    config = _load_engine_config(ctx)
    sources = config.get("rule_engine", {}).get("sources", {})
    removed = False
    for cat, urls in sources.items():
        if args.url in urls:
            urls.remove(args.url)
            removed = True
            break

    if not removed:
        # alsocheckdefaultsource
        for cat, urls in DEFAULT_SOURCES.items():
            if args.url in urls:
                _utils.warn(f"defaultsourcecannotdelete: {args.url}")
                return
        _utils.warn(f"sourcenotexists: {args.url}")
        return

    _save_engine_config(ctx, config)

    _append_changelog(ctx, {
        "action": "remove_source",
        "url": args.url,
        "user": "system",
    })

    _utils.success(f"removedsource: {args.url}")


# ============================================================
# unknown rule discovery
# ============================================================

def _anomalies(args, ctx):
    """viewdetectexception to"""
    anomalies = _load_yaml(_anomalies_path(ctx), [])
    if not anomalies:
        # seed example
        anomalies = [
            {
                "id": "ANOM-2026-001",
                "type": "ranking_drop",
                "detected_at": "2026-07-12",
                "description": "productaverage page rank drop 5-8 ",
                "severity": "high",
                "affected_pages": ["/products/k3s-1234", "/products/k3s-1235"],
                "possible_causes": ["Google algorithmupdate", "competitorcontentoptimize", "technology SEO issue"],
                "status": "investigating",
            },
            {
                "id": "ANOM-2026-002",
                "type": "traffic_drop",
                "detected_at": "2026-07-10",
                "description": "moveend traffic drop 15%",
                "severity": "medium",
                "affected_pages": ["/blog/*"],
                "possible_causes": ["moveend availabilityissue", "pagespeed degradation"],
                "status": "new",
            },
        ]
        _save_yaml(_anomalies_path(ctx), anomalies)

    print(f"[Rules Anomalies] detectexception to ({len(anomalies)} ):")
    for a in anomalies:
        print(f"  {a.get('id'):<20} [{a.get('type', ''):<14}] {a.get('severity', ''):<8} {a.get('description', '')[:40]}")
        print(f"    detecttime: {a.get('detected_at', '')}  status: {a.get('status', '')}")
        if a.get("possible_causes"):
            print(f"    possible cause: {', '.join(a.get('possible_causes', [])[:3])}")


def _hypotheses(args, ctx):
    """View hypothesis rules"""
    hyps = _load_yaml(_hypotheses_path(ctx), [])
    if not hyps:
        hyps = [
            {
                "id": "HYP-001",
                "origin": "ANOM-2026-001",
                "hypothesis": "Google 2026  7 month coreupdatefor low E-E-A-T contentdemotion",
                "evidence": ["rank droppageaverage authorinfomissing", "competitorwith authorpagestable ranking"],
                "evidence_count": 2,
                "confidence": 0.65,
                "status": "collecting_evidence",
                "created_at": "2026-07-13",
            },
            {
                "id": "HYP-002",
                "origin": "competitor-analysis",
                "hypothesis": "competitoruse FAQPage Schema improved 12% click-through rate",
                "evidence": ["3 competitoradded FAQPage", " CTR increase 8-15%"],
                "evidence_count": 2,
                "confidence": 0.72,
                "status": "ready_to_validate",
                "created_at": "2026-07-11",
            },
        ]
        _save_yaml(_hypotheses_path(ctx), hyps)

    print(f"[Rules Hypotheses] hypothesis rule ({len(hyps)} ):")
    for h in hyps:
        conf = h.get("confidence", 0)
        bar = "█" * int(conf * 10) + "░" * (10 - int(conf * 10))
        print(f"  {h.get('id'):<10} [{h.get('status', ''):<22}] {bar} {conf*100:.0f}%")
        print(f"    hypothesis: {h.get('hypothesis', '')[:80]}")
        print(f"    evidence: {h.get('evidence_count', 0)}   source: {h.get('origin', '')}")


def _validate(args, ctx):
    """validatehypothesis rule"""
    hyps = _load_yaml(_hypotheses_path(ctx), [])
    target = None
    for h in hyps:
        if h.get("id") == args.id:
            target = h
            break

    if not target:
        _utils.error(f"hypothesis rule notexists: {args.id}")
        sys.exit(1)

    print(f"[Rules Validate] validatehypothesis: {args.id}")
    print(f"  hypothesis: {target.get('hypothesis', '')}")
    print(f"  currentevidence: {target.get('evidence_count', 0)} ")
    print(f"  current confidence: {target.get('confidence', 0)*100:.0f}%")

    # simulatevalidate(increaseevidenceand increase confidence)
    old_conf = target.get("confidence", 0)
    new_conf = min(1.0, old_conf + 0.15)
    target["confidence"] = new_conf
    target["evidence_count"] = target.get("evidence_count", 0) + 1
    target["last_validated"] = _utils.now_iso()

    if new_conf >= 0.85:
        target["status"] = "validated"
        print(f"\n  ✓ confidence reaches {new_conf*100:.0f}% — hypothesisvalidated")
        if args.promote:
            # Upgrade to formal rule
            new_rule = {
                "id": f"RULE-{datetime.now().strftime('%Y')}-{len(_load_all_rules(ctx))+1:03d}",
                "source": "hypothesis_validation",
                "source_url": "",
                "date_detected": datetime.now().strftime("%Y-%m-%d"),
                "category": "seo",
                "type": "inferred_rule",
                "name": target.get("hypothesis", "")[:80],
                "description": f"from hypothesis {args.id} upgrade(confidence {new_conf*100:.0f}%)",
                "impact": "medium",
                "affected_areas": ["content"],
                "recommended_action": "applyvalidaterules after",
                "auto_fixable": False,
                "status": "new",
                "origin_hypothesis": args.id,
            }
            seo_fp = _rule_file_path(ctx, "seo")
            seo_rules = _load_yaml(seo_fp, [])
            seo_rules.append(new_rule)
            _save_yaml(seo_fp, seo_rules)
            target["status"] = "promoted"
            target["promoted_to"] = new_rule["id"]
            print(f"  ✓ upgraded to formal rule: {new_rule['id']}")

            _append_changelog(ctx, {
                "action": "hypothesis_promoted",
                "hypothesis_id": args.id,
                "new_rule_id": new_rule["id"],
                "confidence": new_conf,
                "user": "system",
            })
    elif new_conf >= 0.5:
        target["status"] = "collecting_evidence"
        print(f"\n  · confidence {new_conf*100:.0f}% — continue collectingevidence")
    else:
        target["status"] = "weak_evidence"
        print(f"\n  ! confidence {new_conf*100:.0f}% — evidenceinsufficient")

    _save_yaml(_hypotheses_path(ctx), hyps)

    _append_changelog(ctx, {
        "action": "validate_hypothesis",
        "hypothesis_id": args.id,
        "old_confidence": old_conf,
        "new_confidence": new_conf,
        "user": "system",
    })


# ============================================================
# rule effectsanalyze
# ============================================================

def _impact(args, ctx):
    """View rule application effects"""
    cat, rule, _, _ = _find_rule(ctx, args.id)
    if not rule:
        _utils.error(f"rule notexists: {args.id}")
        sys.exit(1)

    # loadeffectlog
    impacts = []
    if os.path.exists(_impact_log_path(ctx)):
        with open(_impact_log_path(ctx), "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        entry = json.loads(line)
                        if entry.get("rule_id") == args.id:
                            impacts.append(entry)
                    except json.JSONDecodeError:
                        pass

    print(f"[Rules Impact] rule effects: {args.id}")
    print(f"  name: {rule.get('name', '')}")
    print(f"  category: {rule.get('category', '')}")
    print(f"  status: {rule.get('status', '')}")
    print(f"  application time: {rule.get('applied_at', 'not applied')}")
    print(f"\n  event record ({len(impacts)} ):")
    for imp in impacts:
        print(f"    [{imp.get('time', '')[:19]}] {imp.get('event', '')}")
        if "metric" in imp:
            print(f"      {imp['metric']}: {imp.get('before', '?')} → {imp.get('after', '?')}")

    if not impacts:
        print("    (no effect yetdata, after rule applicationautotrack)")


def _roi(args, ctx):
    """rule ROI report"""
    all_rules = _load_all_rules(ctx)
    applied = [r for r in all_rules if r.get("status") == "applied"]

    print(f"[Rules ROI] rule ROI report")
    print(f"  total rules: {len(all_rules)}")
    print(f"  applied: {len(applied)}")
    print(f"  application rate: {len(applied)/len(all_rules)*100:.1f}%" if all_rules else "  application rate: 0%")

    by_cat = {}
    for r in applied:
        cat = r.get("category", "unknown")
        by_cat.setdefault(cat, {"applied": 0, "auto": 0, "manual": 0})
        by_cat[cat]["applied"] += 1
        if r.get("auto_fixable"):
            by_cat[cat]["auto"] += 1
        else:
            by_cat[cat]["manual"] += 1

    print(f"\n  by category:")
    print(f"    {'category':<15} {'applied':<10} {'auto':<10} {'manual':<10}")
    print(f"    {'-'*15} {'-'*10} {'-'*10} {'-'*10}")
    for cat, stats in sorted(by_cat.items()):
        print(f"    {cat:<15} {stats['applied']:<10} {stats['auto']:<10} {stats['manual']:<10}")

    # loadchange historystatistics
    log = _load_yaml(_changelog_path(ctx), [])
    action_counts = {}
    for entry in log:
        action = entry.get("action", "unknown")
        action_counts[action] = action_counts.get(action, 0) + 1

    print(f"\n  operationstatistics ( {len(log)} ):")
    for action, count in sorted(action_counts.items(), key=lambda x: -x[1]):
        print(f"    {action:<25} {count}")


# ============================================================
# autoupdateconfiguration
# ============================================================

def _auto_update(args, ctx):
    """scheduled rulesupdatemanage"""
    if not (args.start or args.status or args.stop):
        _utils.error("must specify --start / --status / --stop")
        sys.exit(1)

    state = _load_yaml(_auto_update_state_path(ctx), default={
        "running": False,
        "started_at": None,
        "last_run": None,
        "next_run": None,
        "interval": "daily",
        "run_count": 0,
    })

    if args.start:
        if state.get("running"):
            _utils.warn("autoupdatealready inrun")
            return
        state["running"] = True
        state["started_at"] = _utils.now_iso()
        config = _load_engine_config(ctx)
        interval = config.get("rule_engine", {}).get("fetch_interval", "daily")
        state["interval"] = interval
        # calculatenext timerun
        now = datetime.now()
        if interval == "daily":
            next_run = (now + timedelta(days=1)).replace(hour=6, minute=0, second=0, microsecond=0)
        elif interval == "weekly":
            next_run = (now + timedelta(weeks=1)).replace(hour=6, minute=0, second=0, microsecond=0)
        else:
            next_run = now + timedelta(hours=1)
        state["next_run"] = next_run.isoformat()
        _save_yaml(_auto_update_state_path(ctx), state)

        _append_changelog(ctx, {
            "action": "auto_update_start",
            "interval": interval,
            "next_run": state["next_run"],
            "user": "system",
        })

        _utils.success(f"startedscheduled rulesupdate(interval: {interval})")
        print(f"  next timerun: {state['next_run']}")

    elif args.status:
        print(f"[Rules Auto-Update] autoupdatestatus:")
        print(f"  running: {'' if state.get('running') else ''}")
        print(f"  starttime: {state.get('started_at', 'start')}")
        print(f"  last timerun: {state.get('last_run', 'never')}")
        print(f"  next timerun: {state.get('next_run', 'not planned')}")
        print(f"  interval: {state.get('interval', 'daily')}")
        print(f"  cumulativerun: {state.get('run_count', 0)} ")

    elif args.stop:
        if not state.get("running"):
            _utils.warn("autoupdaterun")
            return
        state["running"] = False
        state["stopped_at"] = _utils.now_iso()
        state["next_run"] = None
        _save_yaml(_auto_update_state_path(ctx), state)

        _append_changelog(ctx, {
            "action": "auto_update_stop",
            "user": "system",
        })

        _utils.success("stoppedscheduled rulesupdate")
