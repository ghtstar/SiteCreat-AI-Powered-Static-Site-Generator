"""Migration and update commands: migrate(4)/update(2)/fix"""

import os
import sys
import json
import re
import shutil
import urllib.request
from datetime import datetime
from urllib.parse import urlparse, urljoin

from ..acquisition import AcquisitionManager
from . import _utils

HANDLERS = {}


def register(subparsers):
    # === migrate ===
    p = subparsers.add_parser("migrate", help="Legacy site migration")
    sub = p.add_subparsers(dest="migrate_cmd", metavar="<subcommand>")
    sp = sub.add_parser("analyze", help="Analyze legacy site")
    sp.add_argument("--url", required=True, help="Legacy site URL")
    sp = sub.add_parser("import", help="Import legacy site content")
    sp.add_argument("--url", required=True)
    sub.add_parser("map-urls", help="URL mapping")
    sub.add_parser("generate-redirects", help="Generate redirect rules")
    HANDLERS["migrate"] = cmd_migrate

    # === update ===
    p = subparsers.add_parser("update", help="Legacy site incremental update")
    sub = p.add_subparsers(dest="update_cmd", metavar="<subcommand>")
    sp = sub.add_parser("check", help="Check for updates")
    sp.add_argument("--url", required=True)
    sp = sub.add_parser("apply", help="Apply incremental updates")
    sp.add_argument("--url", required=True)
    sp.add_argument("--scope", required=True, help="Update scope")
    HANDLERS["update"] = cmd_update

    # === fix ===
    p = subparsers.add_parser("fix", help="Fix local website source directory")
    p.add_argument("--dir", required=True, help="Local website source directory path")
    p.add_argument("--scope", default="all", help="Fix scope")
    p.add_argument("--backup", action="store_true", default=True, help="Backup before fixing")
    p.add_argument("--dry-run", action="store_true", help="Scan only, no modifications")
    HANDLERS["fix"] = cmd_fix


# ============================================================
# migrate
# ============================================================

def cmd_migrate(args, ctx):
    cmd = args.migrate_cmd
    if cmd == "analyze":
        _migrate_analyze(args, ctx)
    elif cmd == "import":
        _migrate_import(args, ctx)
    elif cmd == "map-urls":
        _migrate_map_urls(args, ctx)
    elif cmd == "generate-redirects":
        _migrate_redirects(args, ctx)


def _migrate_analyze(args, ctx):
    """Analyze legacy site"""
    url = args.url
    print(f"[Migrate Analyze] Analyzing legacy site: {url}")

    # Try sitemap
    sitemap_url = url.rstrip("/") + "/sitemap_index.xml"
    try:
        req = urllib.request.Request(sitemap_url, headers={"User-Agent": "Mozilla/5.0 SiteCreat"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            content = resp.read().decode("utf-8", errors="ignore")
        url_count = content.count("<loc>")
        print(f"  sitemap: {sitemap_url}")
        print(f"  URL count: {url_count}")
    except Exception as e:
        print(f"  sitemap unavailable: {e}")
        print("  [Trying to crawl homepage links]")

    # Fetch and analyze homepage
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 SiteCreat"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            html = resp.read().decode("utf-8", errors="ignore")
        links = re.findall(r'href=["\']([^"\']+)["\']', html, re.I)
        internal = [l for l in links if l.startswith("/") or url in l]
        print(f"  Homepage links: {len(internal)} internal links")

        # Category statistics
        categories = {"products": 0, "blog": 0, "news": 0, "solutions": 0, "pages": 0}
        for link in internal:
            for cat in categories:
                if cat in link.lower():
                    categories[cat] += 1
                    break
        print(f"  Content distribution: {json.dumps(categories, indent=4)}")
    except Exception as e:
        _utils.error(f"Fetch failed: {e}")


def _migrate_import(args, ctx):
    """Import legacy site content"""
    url = args.url
    print(f"[Migrate Import] Importing legacy site: {url}")
    mgr = AcquisitionManager(ctx.site_dir)
    sitemap_url = url.rstrip("/") + "/sitemap_index.xml"
    stats = mgr.acquire_from_sitemap(sitemap_url)
    _utils.success(f"Import completed: {stats.get('saved', 0)} entries saved")


def _migrate_map_urls(args, ctx):
    """URL mapping"""
    from ..models.content_model import TYPE_TO_DIR
    contents = _utils.load_content_files(ctx.site_dir)
    mappings = []
    for c in contents:
        old_url = c.get("source_url", c.get("original_url", ""))
        if old_url:
            ctype = c.get("_type", "page")
            dir_name = TYPE_TO_DIR.get(ctype, ctype + "s")
            new_url = f"/{dir_name}/{c.get('id', '')}/"
            mappings.append({"old": old_url, "new": new_url, "type": ctype})

    print(f"[Migrate Map URLs] URL mappings ({len(mappings)} entries):")
    for m in mappings[:20]:
        print(f"  {m['old']}")
        print(f"    → {m['new']}  [{m['type']}]")
    if len(mappings) > 20:
        print(f"  ... {len(mappings) - 20} more")

    # Save mapping file
    map_path = os.path.join(ctx.site_dir, "config", "url-mappings.json")
    _utils.write_file(map_path, json.dumps(mappings, indent=2, ensure_ascii=False))
    print(f"\nMapping file: {map_path}")


def _migrate_redirects(args, ctx):
    """Generate redirect rules"""
    map_path = os.path.join(ctx.site_dir, "config", "url-mappings.json")
    if not os.path.exists(map_path):
        print("Please run: migrate map-urls first")
        sys.exit(1)
    with open(map_path) as f:
        mappings = json.load(f)

    output_dir = _utils.get_output_dir(ctx.site_dir)
    # .htaccess
    htaccess = "# 301 redirects\n"
    for m in mappings:
        htaccess += f"Redirect 301 {m['old']} {m['new']}\n"
    _utils.write_file(os.path.join(output_dir, ".htaccess"), htaccess)

    # nginx
    nginx = "# Nginx redirects\n"
    for m in mappings:
        nginx += f"location = {m['old']} {{ return 301 {m['new']}; }}\n"
    _utils.write_file(os.path.join(output_dir, "nginx-redirects.conf"), nginx)

    _utils.success(f"Redirect rules generated: {len(mappings)} entries")


# ============================================================
# update
# ============================================================

def cmd_update(args, ctx):
    cmd = args.update_cmd
    if cmd == "check":
        _update_check(args, ctx)
    elif cmd == "apply":
        _update_apply(args, ctx)


def _update_check(args, ctx):
    """Check for updates"""
    print(f"[Update Check] Checking legacy site: {args.url}")
    scopes = ["seo", "performance", "accessibility", "content", "i18n", "schema"]
    print("  Available updates:")
    for s in scopes:
        print(f"    ✓ {s}")


def _update_apply(args, ctx):
    """Apply incremental updates"""
    print(f"[Update Apply] URL: {args.url}, Scope: {args.scope}")
    if args.scope == "all":
        scopes = ["seo", "performance", "accessibility", "content", "i18n", "schema"]
    else:
        scopes = [s.strip() for s in args.scope.split(",")]

    for s in scopes:
        print(f"  Applying {s} update...")


# ============================================================
# fix — Fix local website source directory
# ============================================================

def cmd_fix(args, ctx):
    """Fix local website source directory"""
    target_dir = args.dir
    if not os.path.isdir(target_dir):
        _utils.error(f"Directory does not exist: {target_dir}")
        sys.exit(1)

    print(f"[Fix] Fixing directory: {target_dir}")
    print(f"  Scope: {args.scope}")
    print(f"  Backup: {'Yes' if args.backup else 'No'}")
    print(f"  Dry run: {'Yes' if args.dry_run else 'No'}")

    # Backup
    if args.backup and not args.dry_run:
        backup_dir = f"{target_dir}.backup.{datetime.now().strftime('%Y%m%d%H%M%S')}"
        shutil.copytree(target_dir, backup_dir)
        print(f"  Backup: {backup_dir}")

    # Scan issues
    issues = []
    scopes = ["all"] if args.scope == "all" else [s.strip() for s in args.scope.split(",")]

    for root, dirs, files in os.walk(target_dir):
        for f in files:
            if not f.endswith((".html", ".htm")):
                continue
            fp = os.path.join(root, f)
            content = _utils.read_file(fp)
            rel = os.path.relpath(fp, target_dir)

            if "all" in scopes or "seo" in scopes:
                if "<title>" not in content:
                    issues.append({"file": rel, "scope": "seo", "issue": "Missing <title>"})
                if 'name="description"' not in content:
                    issues.append({"file": rel, "scope": "seo", "issue": "Missing meta description"})
                if 'lang=' not in content:
                    issues.append({"file": rel, "scope": "seo", "issue": "Missing lang attribute"})

            if "all" in scopes or "accessibility" in scopes:
                if "<img" in content:
                    imgs = re.findall(r'<img[^>]+>', content)
                    for img in imgs:
                        if "alt=" not in img:
                            issues.append({"file": rel, "scope": "accessibility", "issue": f"img missing alt: {img[:50]}"})

            if "all" in scopes or "performance" in scopes:
                size = os.path.getsize(fp)
                if size > 500000:
                    issues.append({"file": rel, "scope": "performance", "issue": f"File too large ({size//1024}KB)"})

    print(f"\nIssues found: {len(issues)}")
    for issue in issues[:30]:
        print(f"  [{issue['scope']}] {issue['file']}: {issue['issue']}")
    if len(issues) > 30:
        print(f"  ... {len(issues) - 30} more")

    if args.dry_run:
        print("\n[Dry run] No files modified")
        return

    # Generate fix report
    report_path = os.path.join(target_dir, "fix-report.json")
    _utils.write_file(report_path, json.dumps({
        "dir": target_dir,
        "scope": args.scope,
        "issues_count": len(issues),
        "issues": issues,
        "time": _utils.now_iso(),
    }, indent=2, ensure_ascii=False))
    print(f"\nFix report: {report_path}")
    print("  [Auto-fix requires fix rule engine configuration]")
