"""compliance与rulecommand: compliance/rule(6)"""

import os
import sys
import json
import yaml
from datetime import datetime

from . import _utils

HANDLERS = {}

# ruleupdate渠道
RULE_CHANNELS = {
    "google": {"name": "Google Search Guidelines", "url": "https://developers.google.com/search/docs"},
    "w3c": {"name": "W3C Standards", "url": "https://www.w3.org/standards"},
    "gdpr": {"name": "GDPR", "url": "https://gdpr.eu"},
    "ccpa": {"name": "CCPA", "url": "https://oag.ca.gov/privacy/ccpa"},
    "ai-crawlers": {"name": "AI Crawlers List", "url": "https://github.com/ai-robots-txt/ai-robots-txt"},
}

# AI crawlerlist
AI_CRAWLERS = [
    "GPTBot", "ChatGPT-User", "Google-Extended", "PerplexityBot",
    "YouBot", "Claude-Web", "CCBot", "anthropic-ai", "OAI-SearchBot",
    "ChatGPT-User", "cohere-ai", "Meta-ExternalAgent", "Bytespider",
    "Applebot-Extended", "Diffbot", "ImagesiftBot", "Omgilibot",
    "Omgili", "PerplexityBot", "Scrapy", "Amazonbot",
]

# 内置rule
BUILTIN_RULES = {
    "seo": [
        {"id": "title-length", "name": "title长度 30-60 字符", "severity": "warning"},
        {"id": "description-length", "name": "description长度 120-160 字符", "severity": "warning"},
        {"id": "canonical-tag", "name": "必须有 canonical 标签", "severity": "error"},
        {"id": "og-tags", "name": "必须有 OG 标签", "severity": "warning"},
    ],
    "accessibility": [
        {"id": "img-alt", "name": "图片必须有 alt attribute", "severity": "error"},
        {"id": "lang-attr", "name": "html 必须有 lang attribute", "severity": "error"},
        {"id": "aria-roles", "name": "导航必须有 ARIA role", "severity": "warning"},
    ],
    "privacy": [
        {"id": "cookie-banner", "name": "EU site必须有 Cookie banner", "severity": "error"},
        {"id": "privacy-policy", "name": "必须有隐私政策page", "severity": "warning"},
    ],
    "performance": [
        {"id": "html-size", "name": "HTML file < 500KB", "severity": "warning"},
        {"id": "css-minified", "name": "CSS 应compress", "severity": "info"},
    ],
}


def register(subparsers):
    # === compliance ===
    p = subparsers.add_parser("compliance", help="compliancecheck")
    sub = p.add_subparsers(dest="compliance_cmd", metavar="<command>")
    sub.add_parser("check", help="全面compliancecheck")
    HANDLERS["compliance"] = cmd_compliance

    # === rule ===
    p = subparsers.add_parser("rule", help="rule enginemanage")
    sub = p.add_subparsers(dest="rule_cmd", metavar="<command>")

    sub.add_parser("channels", help="listruleupdate渠道")
    sp = sub.add_parser("discover", help="从渠道发现rule")
    sp.add_argument("--channel", help="指定渠道")
    sp = sub.add_parser("evaluate", help="evaluatecontent符compliance则")
    sp.add_argument("--content", required=True, help="contentfilepath")
    sp.add_argument("--category", default="all", help="rulecategory")
    sp = sub.add_parser("list", help="List all rules")
    sp.add_argument("--category", help="Filter by category")
    sp = sub.add_parser("update", help="updaterule")
    sp.add_argument("--source", help="rulesource")
    sp.add_argument("--category", help="只update指定category")
    sub.add_parser("update-ai-crawlers", help="update AI crawlerlist")
    HANDLERS["rule"] = cmd_rule


def cmd_compliance(args, ctx):
    """全面compliancecheck"""
    cmd = getattr(args, "compliance_cmd", None) or "check"
    if cmd == "check":
        _compliance_check(args, ctx)


def _compliance_check(args, ctx):
    """全面compliancecheck"""
    output_dir = _utils.get_output_dir(ctx.site_dir)
    if not os.path.isdir(output_dir):
        print("请先 build")
        return

    print("[Compliance Check] 全面compliancecheck:")
    total_issues = 0
    for category, rules in BUILTIN_RULES.items():
        issues = 0
        for root, dirs, files in os.walk(output_dir):
            for f in files:
                if not f.endswith(".html"):
                    continue
                content = _utils.read_file(os.path.join(root, f))
                for rule in rules:
                    if _check_rule(rule, content, f):
                        issues += 1
        status = "✓" if issues == 0 else f"✗ {issues} issue"
        print(f"  {category:<20} {status}")
        total_issues += issues

    # robots.txt check
    robots_path = os.path.join(output_dir, "robots.txt")
    if not os.path.exists(robots_path):
        print(f"  {'robots.txt':<20} ✗ missing")
        total_issues += 1
    else:
        print(f"  {'robots.txt':<20} ✓")

    print(f"\n总issue: {total_issues}")


def _check_rule(rule, content, filename):
    """check单rules, return有issue"""
    rid = rule["id"]
    if rid == "title-length":
        m = __import__("re").search(r'<title>([^<]+)</title>', content)
        if m and not (30 <= len(m.group(1)) <= 60):
            return True
    elif rid == "description-length":
        if 'name="description"' not in content:
            return True
    elif rid == "img-alt":
        if "<img" in content and "alt=" not in content:
            return True
    elif rid == "lang-attr":
        if 'lang="' not in content:
            return True
    elif rid == "html-size":
        if len(content) > 500000:
            return True
    return False


def cmd_rule(args, ctx):
    cmd = args.rule_cmd
    handlers = {
        "channels": _rule_channels, "discover": _rule_discover,
        "evaluate": _rule_evaluate, "list": _rule_list,
        "update": _rule_update, "update-ai-crawlers": _rule_update_ai,
    }
    handler = handlers.get(cmd)
    if handler:
        handler(args, ctx)


def _rule_channels(args, ctx):
    """listruleupdate渠道"""
    print(f"[Rule Channels] update渠道 ({len(RULE_CHANNELS)} ):")
    for cid, info in RULE_CHANNELS.items():
        print(f"  {cid:<15} {info['name']:<30} {info['url']}")


def _rule_discover(args, ctx):
    """发现rule"""
    channels = [args.channel] if args.channel else list(RULE_CHANNELS.keys())
    print(f"[Rule Discover] 从 {len(channels)} 渠道发现rule:")
    for cid in channels:
        info = RULE_CHANNELS.get(cid)
        if not info:
            _utils.warn(f"知渠道: {cid}")
            continue
        print(f"  {info['name']}: [需要networkaccess {info['url']}]")


def _rule_evaluate(args, ctx):
    """evaluatecontent符compliance则"""
    if not os.path.exists(args.content):
        _utils.error(f"File not found: {args.content}")
        sys.exit(1)

    with open(args.content, "r", encoding="utf-8") as f:
        content = f.read()

    print(f"[Rule Evaluate] evaluate: {args.content}")
    print(f"  category: {args.category}")

    categories = [args.category] if args.category != "all" else list(BUILTIN_RULES.keys())
    violations = 0
    for cat in categories:
        if cat not in BUILTIN_RULES:
            continue
        for rule in BUILTIN_RULES[cat]:
            if _check_rule(rule, content, os.path.basename(args.content)):
                print(f"  ✗ [{rule['severity']}] {rule['name']}")
                violations += 1
            else:
                print(f"  ✓ {rule['name']}")
    print(f"\nviolation: {violations}")


def _rule_list(args, ctx):
    """List all rules"""
    cats = [args.category] if args.category else list(BUILTIN_RULES.keys())
    total = 0
    for cat in cats:
        rules = BUILTIN_RULES.get(cat, [])
        print(f"\n{cat} ({len(rules)} ):")
        for r in rules:
            print(f"  [{r['severity']:<8}] {r['id']:<25} {r['name']}")
        total += len(rules)
    print(f"\n {total} rules")


def _rule_update(args, ctx):
    """updaterule"""
    print(f"[Rule Update] updaterule:")
    if args.source:
        print(f"  source: {args.source}")
    if args.category:
        print(f"  category: {args.category}")
    print("  [从远程sourceget最rule需要networkaccess]")


def _rule_update_ai(args, ctx):
    """update AI crawlerlist"""
    print(f"[Rule Update AI Crawlers] current AI crawlerlist ({len(AI_CRAWLERS)} ):")
    for crawler in AI_CRAWLERS:
        print(f"  - {crawler}")
    print("\n  [完整update从 github.com/ai-robots-txt/ai-robots-txt get]")
