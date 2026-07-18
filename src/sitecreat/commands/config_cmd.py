"""Config management commands — config (5 commands)

Docs 5.15 spec:
  config show          Show config
  config set <key> <value>  Set config item
  config get <key>     Get config item
  config credentials   View credential status
  config explain       View linkage rules
"""

import os
import sys
import json
from typing import Any

from . import _utils

HANDLERS = {}


def register(subparsers):
    p = subparsers.add_parser("config", help="Config management")
    sub = p.add_subparsers(dest="config_cmd", metavar="<subcommand>")

    sp = sub.add_parser("show", help="Show config")
    sp.add_argument("--format", default="yaml", choices=["yaml", "json", "table"])

    sp = sub.add_parser("set", help="Set config item")
    sp.add_argument("key", help="Config path (e.g., site_url / seo.og_type)")
    sp.add_argument("value", help="Config value")

    sp = sub.add_parser("get", help="Get config item")
    sp.add_argument("key", help="Config path")

    sub.add_parser("credentials", help="View credential status")
    sub.add_parser("explain", help="View config linkage rules")

    HANDLERS["config"] = cmd_config


# ============================================================
# Linkage rules definition (relationships between keys)
# ============================================================
_LINKAGE_RULES = [
    {
        "key": "site_url",
        "affects": ["seo.canonical_base", "sitemap.base_url", "og.site_url", "robots.sitemap_url"],
        "description": "When site URL changes, auto-update URL prefixes in canonical/sitemap/OG/robots",
    },
    {
        "key": "site_name",
        "affects": ["og.site_name", "schema.organization.name", "footer.copyright_name"],
        "description": "When site name changes, sync update OG/Schema/Footer display",
    },
    {
        "key": "lang",
        "affects": ["html.lang_attr", "i18n.default_locale", "schema.inLanguage"],
        "description": "When default language changes, update html lang / i18n default locale / Schema inLanguage",
    },
    {
        "key": "theme",
        "affects": ["css.variables", "color.palette", "layout.preset"],
        "description": "When theme changes, regenerate CSS variables and color system",
    },
    {
        "key": "languages",
        "affects": ["i18n.locales", "hreflang.tags", "sitemap.entries_per_page"],
        "description": "When supported languages change, regenerate hreflang tags and multi-language sitemap",
    },
    {
        "key": "deploy.method",
        "affects": ["deploy.script", "ci.deploy_step"],
        "description": "When deployment method changes, update deployment scripts and CI steps",
    },
    {
        "key": "seo.og_type",
        "affects": ["meta.og_type", "schema.@type"],
        "description": "When OG type changes, sync Schema @type",
    },
    {
        "key": "analytics.ga4_id",
        "affects": ["head.analytics_script", "privacy.tracking_consent"],
        "description": "When GA4 ID is set, auto-inject analytics script and privacy consent banner",
    },
    {
        "key": "ai.provider",
        "affects": ["ai.model", "ai.api_key_env", "hybrid.cost_limit"],
        "description": "When AI provider changes, update default model, API Key env var and cost limit",
    },
]


def cmd_config(args, ctx):
    cmd = args.config_cmd
    if cmd == "show":
        _show(args, ctx)
    elif cmd == "set":
        _set(args, ctx)
    elif cmd == "get":
        _get(args, ctx)
    elif cmd == "credentials":
        _credentials(args, ctx)
    elif cmd == "explain":
        _explain(args, ctx)


def _load_config(ctx) -> dict:
    if not ctx.site_dir:
        return {}
    return _utils.load_site_config(ctx.site_dir)


def _save_config(ctx, config: dict):
    if not ctx.site_dir:
        _utils.error("--site parameter required to modify config")
        sys.exit(1)
    import yaml
    config_path = os.path.join(ctx.site_dir, "config", "site.yaml")
    os.makedirs(os.path.dirname(config_path), exist_ok=True)
    with open(config_path, "w", encoding="utf-8") as f:
        yaml.dump(config, f, allow_unicode=True, default_flow_style=False, sort_keys=False)


def _get_nested(d: dict, key: str, default: Any = None) -> Any:
    """Get nested value by dot-separated path"""
    parts = key.split(".")
    cur = d
    for p in parts:
        if isinstance(cur, dict) and p in cur:
            cur = cur[p]
        else:
            return default
    return cur


def _set_nested(d: dict, key: str, value: Any):
    """Set nested value by dot-separated path (auto-create intermediate dicts)"""
    parts = key.split(".")
    cur = d
    for p in parts[:-1]:
        if p not in cur or not isinstance(cur[p], dict):
            cur[p] = {}
        cur = cur[p]
    # Type inference
    if value.lower() in ("true", "yes", "on"):
        value = True
    elif value.lower() in ("false", "no", "off"):
        value = False
    elif value.lower() in ("null", "none", "~"):
        value = None
    else:
        try:
            if "." in value:
                value = float(value)
            else:
                value = int(value)
        except (ValueError, TypeError):
            pass
    cur[parts[-1]] = value


def _show(args, ctx):
    config = _load_config(ctx)
    print(f"[Config Show] Site config ({ctx.site or 'global'}):")
    print(f"  Config file: {os.path.join(ctx.site_dir, 'config/site.yaml') if ctx.site_dir else '(none)'}")
    print()
    if args.format == "json":
        print(json.dumps(config, indent=2, ensure_ascii=False, default=str))
    elif args.format == "table":
        _print_table(config, indent=0)
    else:
        import yaml
        print(yaml.dump(config, allow_unicode=True, default_flow_style=False, sort_keys=False))


def _print_table(d: dict, indent: int = 0, prefix: str = ""):
    """Recursively print config as table"""
    pad = "  " * indent
    for k, v in d.items():
        full_key = f"{prefix}.{k}" if prefix else k
        if isinstance(v, dict):
            print(f"{pad}{k}:")
            _print_table(v, indent + 1, full_key)
        elif isinstance(v, list):
            print(f"{pad}{k}: [{', '.join(str(x) for x in v)}]")
        else:
            print(f"{pad}{k:<25} = {v}")


def _set(args, ctx):
    config = _load_config(ctx)
    old_value = _get_nested(config, args.key)
    _set_nested(config, args.key, args.value)
    _save_config(ctx, config)

    _utils.success(f"Set: {args.key} = {args.value}")
    if old_value is not None:
        print(f"  Old value: {old_value}")

    # Check linkage rules
    affected = []
    for rule in _LINKAGE_RULES:
        if rule["key"] == args.key or args.key.startswith(rule["key"] + "."):
            affected.extend(rule["affects"])
    if affected:
        print(f"\n  ⚠ Affected config items ({len(affected)}):")
        for a in affected:
            print(f"    - {a}")
        print(f"\n  Suggested: run 'sitecreat build' to regenerate affected outputs")


def _get(args, ctx):
    config = _load_config(ctx)
    value = _get_nested(config, args.key)
    if value is None:
        print(f"[Config Get] {args.key} = (not set)")
        sys.exit(1)
    else:
        if isinstance(value, (dict, list)):
            print(json.dumps(value, indent=2, ensure_ascii=False, default=str))
        else:
            print(value)


def _credentials(args, ctx):
    """View credential status"""
    print("[Config Credentials] Credential status:")
    cred_keys = [
        ("OPENAI_API_KEY", "OpenAI", "env"),
        ("ANTHROPIC_API_KEY", "Anthropic Claude", "env"),
        ("GOOGLE_API_KEY", "Google Gemini", "env"),
        ("DEEPSEEK_API_KEY", "DeepSeek", "env"),
        ("GOOGLE_APPLICATION_CREDENTIALS", "Google Service Account", "env"),
        ("GSC_PROPERTY_ID", "Google Search Console", "env"),
        ("GA4_ID", "Google Analytics 4", "env"),
        ("GITHUB_TOKEN", "GitHub", "env"),
        ("GITLAB_TOKEN", "GitLab", "env"),
        ("SLACK_WEBHOOK", "Slack", "env"),
        ("SMTP_HOST", "SMTP", "env"),
        ("CDN_API_KEY", "CDN", "env"),
    ]
    found = 0
    for env_key, name, source in cred_keys:
        val = os.environ.get(env_key, "")
        if val:
            # Show only first and last 4 chars for security
            masked = val[:4] + "*" * (len(val) - 8) + val[-4:] if len(val) > 8 else "*" * len(val)
            print(f"  ✓ {name:<25} ({env_key}) = {masked}")
            found += 1
        else:
            print(f"  ✗ {name:<25} ({env_key}) = (not configured)")

    # Check credentials in config files
    if ctx.site_dir:
        config = _load_config(ctx)
        if config.get("ai", {}).get("api_key"):
            print(f"  ✓ AI API Key (config file) = (set)")
            found += 1
        if config.get("google_search_console", {}).get("service_account_json"):
            print(f"  ✓ GSC Service Account (config file) = (set)")
            found += 1

    print(f"\n  Total: {found} credentials configured")


def _explain(args, ctx):
    """View config linkage rules"""
    print("[Config Explain] Config linkage rules:")
    print("=" * 70)
    print(f"{'Config Item':<30} {'Affects':<10} Description")
    print("=" * 70)
    for rule in _LINKAGE_RULES:
        print(f"\n  {rule['key']}")
        print(f"    Affected items ({len(rule['affects'])}):")
        for a in rule["affects"]:
            print(f"      - {a}")
        print(f"    Rule: {rule['description']}")
    print("=" * 70)
    print(f"\n  Total: {len(_LINKAGE_RULES)} linkage rules")
    print(f"  When modifying these config items, related outputs auto-sync")
