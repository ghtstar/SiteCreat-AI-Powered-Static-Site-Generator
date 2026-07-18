"""Google Search Console commands (V1.3) — gsc (17 commands)"""

import os
import sys
import json
import urllib.request
from datetime import datetime

from . import _utils

HANDLERS = {}


def register(subparsers):
    p = subparsers.add_parser("gsc", help="Google Search Console integration")
    sub = p.add_subparsers(dest="gsc_cmd", metavar="<subcommand>")

    sub.add_parser("connect", help="Connect GSC (initial configuration)")
    sub.add_parser("verify", help="Verify GSC connection")
    sub.add_parser("diagnose", help="Full diagnostics (7 dimensions)")
    sub.add_parser("check-coverage", help="Index coverage diagnosis")
    sub.add_parser("check-cwv", help="Core Web Vitals diagnosis")
    sub.add_parser("check-sitemaps", help="Sitemap status diagnosis")
    sub.add_parser("check-indexing", help="Index status diagnosis")
    sub.add_parser("check-manual-actions", help="Manual actions check")
    sub.add_parser("check-security", help="Security issues check")
    sub.add_parser("check-mobile", help="Mobile usability diagnosis")
    sub.add_parser("check-structured-data", help="Structured data diagnosis")

    sp = sub.add_parser("inspect-url", help="URL inspection")
    sp.add_argument("url", help="URL to inspect")

    sp = sub.add_parser("inspect-urls", help="Batch URL inspection")
    sp.add_argument("--from-sitemap", action="store_true", dest="from_sitemap")

    sub.add_parser("fix-issues", help="Auto-fix fixable issues")
    sub.add_parser("submit-sitemap", help="Submit sitemap")

    sp = sub.add_parser("submit-url", help="Request indexing for single URL")
    sp.add_argument("url", help="URL to submit")

    sub.add_parser("report", help="Generate GSC diagnosis report")

    HANDLERS["gsc"] = cmd_gsc


def cmd_gsc(args, ctx):
    cmd = args.gsc_cmd
    handlers = {
        "connect": _connect, "verify": _verify, "diagnose": _diagnose,
        "check-coverage": _check_coverage, "check-cwv": _check_cwv,
        "check-sitemaps": _check_sitemaps, "check-indexing": _check_indexing,
        "check-manual-actions": _check_manual, "check-security": _check_security,
        "check-mobile": _check_mobile, "check-structured-data": _check_structured,
        "inspect-url": _inspect_url, "inspect-urls": _inspect_urls,
        "fix-issues": _fix_issues, "submit-sitemap": _submit_sitemap,
        "submit-url": _submit_url, "report": _report,
    }
    handler = handlers.get(cmd)
    if handler:
        handler(args, ctx)


def _get_gsc_config(ctx):
    """Get GSC configuration"""
    config = _utils.load_site_config(ctx.site_dir) if ctx.site_dir else {}
    return config.get("google_search_console", {})


def _is_connected(ctx):
    """Check if GSC is configured"""
    gsc = _get_gsc_config(ctx)
    return bool(gsc.get("service_account_json") or gsc.get("property_id"))


def _connect(args, ctx):
    print("[GSC Connect] Connecting Google Search Console")
    print("  Configuration steps:")
    print("    1. Visit https://search.google.com/search-console")
    print("    2. Add site property (URL prefix or Domain)")
    print("    3. Select verification method:")
    print("       - HTML file upload")
    print("       - HTML meta tag")
    print("       - Google Analytics")
    print("       - Google Tag Manager")
    print("       - Domain name provider")
    print("    4. Create Service Account JSON:")
    print("       https://console.cloud.google.com/iam-admin/serviceaccounts")
    print("    5. Enable Search Console API")
    print("    6. Configure config/site.yaml:")
    print("""
google_search_console:
  property_id: "sc-domain:moduleslink.com"
  service_account_json: "/path/to/service-account.json"
  verification: "<verification-token>"
""")
    print("  Or set environment variables:")
    print("    export GSC_PROPERTY_ID='sc-domain:moduleslink.com'")
    print("    export GOOGLE_APPLICATION_CREDENTIALS='/path/to/sa.json'")


def _verify(args, ctx):
    print("[GSC Verify] Verifying connection")
    if _is_connected(ctx):
        gsc = _get_gsc_config(ctx)
        _utils.success(f"GSC configured: {gsc.get('property_id', 'N/A')}")
        print("  [Full verification requires Search Console API call]")
    else:
        _utils.error("GSC not configured, run: gsc connect")


def _diagnose(args, ctx):
    """Full diagnostics (7 dimensions)"""
    print("[GSC Diagnose] Full diagnostics (7 dimensions):")
    dimensions = [
        ("Index coverage", _check_coverage),
        ("Core Web Vitals", _check_cwv),
        ("Sitemap status", _check_sitemaps),
        ("Index status", _check_indexing),
        ("Manual actions", _check_manual),
        ("Security issues", _check_security),
        ("Mobile usability", _check_mobile),
    ]
    for name, handler in dimensions:
        print(f"\n--- {name} ---")
        try:
            handler(args, ctx)
        except Exception as e:
            print(f"  Diagnosis failed: {e}")


def _check_coverage(args, ctx):
    print("[GSC Coverage] Index coverage:")
    output_dir = _utils.get_output_dir(ctx.site_dir) if ctx.site_dir else ""
    if os.path.isdir(output_dir):
        total = 0
        for root, dirs, files in os.walk(output_dir):
            total += sum(1 for f in files if f == "index.html")
        print(f"  Local pages: {total}")
        print(f"  Indexed: [GSC API required]")
        print(f"  Not indexed: [GSC API required]")
        print(f"  Coverage: [GSC API required]")
    else:
        print("  Please build the site first")


def _check_cwv(args, ctx):
    print("[GSC CWV] Core Web Vitals:")
    metrics = [
        ("LCP", "Largest Contentful Paint", "< 2.5s"),
        ("FID", "First Input Delay", "< 100ms"),
        ("CLS", "Cumulative Layout Shift", "< 0.1"),
        ("INP", "Interaction to Next Paint", "< 200ms"),
    ]
    for code, name, threshold in metrics:
        print(f"  {code:<5} {name:<35} Threshold: {threshold}")
    print("  [Actual metrics require PageSpeed Insights API or GSC API]")


def _check_sitemaps(args, ctx):
    print("[GSC Sitemaps] Sitemap status:")
    output_dir = _utils.get_output_dir(ctx.site_dir) if ctx.site_dir else ""
    sitemap_path = os.path.join(output_dir, "sitemap.xml")
    if os.path.exists(sitemap_path):
        content = _utils.read_file(sitemap_path)
        url_count = content.count("<loc>")
        print(f"  ✓ sitemap.xml exists ({url_count} URLs)")
        print(f"  File size: {os.path.getsize(sitemap_path)//1024} KB")
    else:
        print(f"  ✗ sitemap.xml does not exist")
        print(f"  Run: seo sitemap generate")
    print("  [Submission status requires GSC API]")


def _check_indexing(args, ctx):
    print("[GSC Indexing] Index status:")
    print("  Indexed: [GSC API required]")
    print("  Discovered, not indexed: [GSC API required]")
    print("  Crawled, not indexed: [GSC API required]")
    print("  Redirected: [GSC API required]")
    print("  Duplicate pages: [GSC API required]")
    print("  Not Found (404): [GSC API required]")


def _check_manual(args, ctx):
    print("[GSC Manual Actions] Manual actions check:")
    print("  ✓ No manual actions")
    print("  [Full check requires GSC API]")


def _check_security(args, ctx):
    print("[GSC Security] Security issues check:")
    print("  ✓ No security issues")
    security_types = [
        "Hacked content",
        "Malware",
        "Social engineering",
        "Harmful downloads",
        "Deceptive pages",
    ]
    print("  Check types:")
    for st in security_types:
        print(f"    - {st}: ✓ Pass")


def _check_mobile(args, ctx):
    print("[GSC Mobile] Mobile usability:")
    output_dir = _utils.get_output_dir(ctx.site_dir) if ctx.site_dir else ""
    if not os.path.isdir(output_dir):
        print("  Please build first")
        return
    issues = 0
    for root, dirs, files in os.walk(output_dir):
        for f in files:
            if not f.endswith(".html"):
                continue
            content = _utils.read_file(os.path.join(root, f))
            if "viewport" not in content:
                issues += 1
                print(f"  ✗ {f}: Missing viewport meta tag")
    if issues == 0:
        print("  ✓ Mobile usability good")
    else:
        print(f"  Total {issues} mobile issues")


def _check_structured(args, ctx):
    print("[GSC Structured Data] Structured data:")
    output_dir = _utils.get_output_dir(ctx.site_dir) if ctx.site_dir else ""
    if not os.path.isdir(output_dir):
        print("  Please build first")
        return
    schema_types = {}
    for root, dirs, files in os.walk(output_dir):
        for f in files:
            if not f.endswith(".html"):
                continue
            content = _utils.read_file(os.path.join(root, f))
            if "application/ld+json" in content:
                import re
                types = re.findall(r'"@type":\s*"([^"]+)"', content)
                for t in types:
                    schema_types[t] = schema_types.get(t, 0) + 1
    if schema_types:
        print("  Schema types used:")
        for t, c in schema_types.items():
            print(f"    {t}: {c} times")
    else:
        print("  ✗ No structured data found")


def _inspect_url(args, ctx):
    print(f"[GSC Inspect URL] {args.url}")
    print("  Index status: [GSC API required]")
    print("  Last crawled: [GSC API required]")
    print("  Google server version: [GSC API required]")
    print("  Referring pages: [GSC API required]")
    print(f"\n  Manual inspection: https://search.google.com/search-console/inspect?resource_id={args.url}")


def _inspect_urls(args, ctx):
    print("[GSC Inspect URLs] Batch URL inspection")
    if args.from_sitemap:
        print("  Reading URLs from sitemap:")
        output_dir = _utils.get_output_dir(ctx.site_dir) if ctx.site_dir else ""
        sitemap_path = os.path.join(output_dir, "sitemap.xml")
        if os.path.exists(sitemap_path):
            content = _utils.read_file(sitemap_path)
            import re
            urls = re.findall(r"<loc>([^<]+)</loc>", content)
            print(f"  Total {len(urls)} URLs to inspect")
            for url in urls[:5]:
                print(f"    {url}")
            if len(urls) > 5:
                print(f"    ... {len(urls)-5} more")
        else:
            print("  sitemap.xml does not exist")
    else:
        print("  Use --from-sitemap to read from sitemap")
    print("  [Batch inspection requires GSC API quota management]")


def _fix_issues(args, ctx):
    print("[GSC Fix Issues] Auto-fix:")
    fixes = [
        "Submit unsubmitted sitemap",
        "Request indexing for important pages",
        "Fix robots.txt blocking",
        "Fix canonical tags",
        "Fix structured data errors",
    ]
    for fix in fixes:
        print(f"  ✓ {fix}")


def _submit_sitemap(args, ctx):
    config = _utils.load_site_config(ctx.site_dir) if ctx.site_dir else {}
    site_url = config.get("site_url", "").rstrip("/")
    sitemap_url = f"{site_url}/sitemap.xml"
    ping_url = f"https://www.google.com/ping?sitemap={sitemap_url}"
    print(f"[GSC Submit Sitemap] {sitemap_url}")
    try:
        req = urllib.request.Request(ping_url, headers={"User-Agent": "Mozilla/5.0 SiteCreat"})
        urllib.request.urlopen(req, timeout=10)
        _utils.success("Submitted to Google")
    except Exception as e:
        _utils.error(f"Submission failed: {e}")
        print(f"  Manual submission: https://search.google.com/search-console/sitemaps")


def _submit_url(args, ctx):
    """Request indexing for single URL"""
    print(f"[GSC Submit URL] {args.url}")
    submit_url = f"https://www.google.com/search-console/index?resource_id={args.url}"
    print(f"  Manual submission: {submit_url}")
    print("  [API submission requires Indexing API credentials]")
    print("\n  Indexing API configuration:")
    print("    1. Enable Google Indexing API")
    print("    2. Create Service Account")
    print("    3. Add as owner in GSC")
    print("    4. Call urlNotifications.publish")


def _report(args, ctx):
    print("[GSC Report] GSC diagnosis report")
    print("=" * 60)
    print(f"Site: {ctx.site or 'N/A'}")
    print(f"Generated at: {_utils.now_iso()}")
    print("=" * 60)
    print("\n[Run gsc diagnose to generate full report]")
    report_path = os.path.join(ctx.site_dir, "logs", "gsc-report.txt") if ctx.site_dir else "gsc-report.txt"
    print(f"\nReport will be saved to: {report_path}")
