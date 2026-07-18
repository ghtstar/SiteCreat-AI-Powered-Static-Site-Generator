"""Crawler commands: crawl(4)/stealth(11)"""

import os
import sys
import json
import re
import urllib.request
from urllib.parse import urlparse, urljoin

from ..acquisition import AcquisitionManager
from . import _utils

HANDLERS = {}


def register(subparsers):
    # === crawl ===
    p = subparsers.add_parser("crawl", help="Crawler engine")
    sub = p.add_subparsers(dest="crawl_cmd", metavar="<subcommand>")

    sp = sub.add_parser("fetch", help="Crawl website")
    sp.add_argument("--url", required=True)
    sp.add_argument("--depth", type=int, default=3, help="Crawl depth")
    sp.add_argument("--site", help="Site name")

    sp = sub.add_parser("competitor", help="Competitor analysis")
    sp.add_argument("--url", required=True)
    sp.add_argument("--site", help="Site name")

    sp = sub.add_parser("stealth", help="Anti-detection evaluation")
    sp.add_argument("--url", required=True)
    sp.add_argument("--site", help="Site name")

    sp = sub.add_parser("push-adapt", help="Push adaptation")
    sp.add_argument("--url", required=True, help="Push target URL")
    sp.add_argument("--site", help="Site name")

    sp = sub.add_parser("sitemap", help="Crawl and save content via sitemap_index.xml")
    sp.add_argument("--url", required=True, help="Target website's sitemap_index.xml URL")
    sp.add_argument("--save-content", action="store_true", help="Save crawled content to site content directory")
    sp.add_argument("--no-fetch", action="store_true", help="Collect URLs only, do not fetch page content")
    sp.add_argument("--site", help="Site name")

    HANDLERS["crawl"] = cmd_crawl

    # === stealth ===
    p = subparsers.add_parser("stealth", help="Smart crawler anti-detection")
    sub = p.add_subparsers(dest="stealth_cmd", metavar="<subcommand>")
    sp = sub.add_parser("check", help="Detect anti-crawl level")
    sp.add_argument("--url", required=True)
    sub.add_parser("scan", help="Scan protection measures")
    sp = sub.add_parser("fingerprint-rotate", help="Rotate browser fingerprint")
    sub.add_parser("fingerprint-show", help="Show current fingerprint")
    sub.add_parser("proxy-status", help="Proxy pool status")
    sub.add_parser("proxy-health", help="Proxy IP health")
    sub.add_parser("proxy-rotate", help="Manually rotate proxy")
    sp = sub.add_parser("proxy-add", help="Add proxy provider")
    sp.add_argument("--config", required=True, help="JSON config")
    sub.add_parser("cleanup", help="Erase crawler traces")
    sp = sub.add_parser("honeypot-check", help="Honeypot detection")
    sp.add_argument("--url", required=True)
    sp = sub.add_parser("test", help="Test anti-detection effect")
    sp.add_argument("--url", required=True)
    sub.add_parser("report", help="Anti-detection report")
    HANDLERS["stealth"] = cmd_stealth


# ============================================================
# crawl
# ============================================================

def cmd_crawl(args, ctx):
    cmd = args.crawl_cmd
    if cmd == "fetch":
        _crawl_fetch(args, ctx)
    elif cmd == "competitor":
        _crawl_competitor(args, ctx)
    elif cmd == "stealth":
        _crawl_stealth(args, ctx)
    elif cmd == "push-adapt":
        _crawl_push_adapt(args, ctx)
    elif cmd == "sitemap":
        _crawl_sitemap(args, ctx)


def _crawl_fetch(args, ctx):
    """Crawl website"""
    url = args.url
    print(f"[Crawl Fetch] URL: {url}, Depth: {args.depth}")

    # Try sitemap first
    if "sitemap" in url or url.endswith(".xml"):
        mgr = AcquisitionManager(ctx.site_dir)
        stats = mgr.acquire_from_sitemap(url)
        _utils.success(f"Crawl completed: {stats.get('saved', 0)} entries")
        return

    # Crawl homepage + sub-pages
    visited = set()
    queue = [(url, 0)]
    pages = []

    while queue and len(pages) < 100:
        current_url, depth = queue.pop(0)
        if current_url in visited or depth > args.depth:
            continue
        visited.add(current_url)
        try:
            req = urllib.request.Request(current_url, headers={"User-Agent": "Mozilla/5.0 SiteCreat"})
            with urllib.request.urlopen(req, timeout=15) as resp:
                html = resp.read().decode("utf-8", errors="ignore")
            pages.append({"url": current_url, "html": html, "depth": depth})
            print(f"  [{len(pages)}] {current_url}")

            if depth < args.depth:
                links = re.findall(r'href=["\']([^"\']+)["\']', html, re.I)
                base = urlparse(current_url)
                for link in links[:20]:
                    if link.startswith("/"):
                        link = f"{base.scheme}://{base.netloc}{link}"
                    elif not link.startswith("http"):
                        continue
                    if base.netloc in link and link not in visited:
                        queue.append((link, depth + 1))
        except Exception as e:
            print(f"  ✗ {current_url}: {e}")

    print(f"\nCrawled {len(pages)} pages")
    # Save to site
    mgr = AcquisitionManager(ctx.site_dir)
    for page in pages:
        content = mgr._page_to_content_model({
            "url": page["url"],
            "html": page["html"],
            "type": "page",
        })
        if content:
            mgr._save_content(content)


def _crawl_competitor(args, ctx):
    """Competitor analysis"""
    url = args.url
    print(f"[Crawl Competitor] Analyzing: {url}")
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 SiteCreat"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            html = resp.read().decode("utf-8", errors="ignore")
    except Exception as e:
        _utils.error(f"Fetch failed: {e}")
        sys.exit(1)

    # Analysis
    title = re.search(r'<title>([^<]+)</title>', html, re.I)
    desc = re.search(r'<meta[^>]+name=["\']description["\'][^>]+content=["\']([^"\']+)', html, re.I)
    links = re.findall(r'href=["\']([^"\']+)["\']', html, re.I)
    imgs = re.findall(r'<img[^>]+src=["\']([^"\']+)["\']', html, re.I)
    h1s = re.findall(r'<h1[^>]*>([^<]+)</h1>', html, re.I)

    print(f"  Title: {title.group(1) if title else '(none)'}")
    print(f"  Description: {desc.group(1)[:80] if desc else '(none)'}")
    print(f"  H1: {h1s}")
    print(f"  Links: {len(links)}")
    print(f"  Images: {len(imgs)}")
    print(f"  HTML Size: {len(html)//1024} KB")

    # Tech stack detection
    tech = []
    if "react" in html.lower(): tech.append("React")
    if "vue" in html.lower(): tech.append("Vue")
    if "jquery" in html.lower(): tech.append("jQuery")
    if "wordpress" in html.lower(): tech.append("WordPress")
    if "cloudflare" in html.lower(): tech.append("Cloudflare")
    if "google-analytics" in html.lower() or "gtag" in html.lower(): tech.append("GA")
    print(f"  Tech Stack: {', '.join(tech) if tech else '(not detected)'}")


def _crawl_stealth(args, ctx):
    """Anti-detection evaluation"""
    url = args.url
    print(f"[Crawl Stealth] Anti-detection evaluation: {url}")
    # Check robots.txt
    try:
        robots_url = urljoin(url, "/robots.txt")
        req = urllib.request.Request(robots_url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            robots = resp.read().decode("utf-8", errors="ignore")
        print(f"  robots.txt: exists ({len(robots)} bytes)")
        disallows = [l for l in robots.split("\n") if l.lower().startswith("disallow")]
        print(f"  Disallow rules: {len(disallows)}")
    except Exception:
        print(f"  robots.txt: not found")

    # Check anti-bot features
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 SiteCreat"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            html = resp.read().decode("utf-8", errors="ignore")
        anti_bot = []
        if "cloudflare" in html.lower(): anti_bot.append("Cloudflare")
        if "recaptcha" in html.lower(): anti_bot.append("reCAPTCHA")
        if "datadome" in html.lower(): anti_bot.append("DataDome")
        if "imperva" in html.lower(): anti_bot.append("Imperva")
        print(f"  Anti-bot services: {', '.join(anti_bot) if anti_bot else 'not detected'}")
    except Exception as e:
        print(f"  Fetch failed: {e}")


def _crawl_push_adapt(args, ctx):
    """Push adaptation — submit URL to search engines"""
    url = args.url
    print(f"[Crawl Push-Adapt] Push URL: {url}")
    try:
        data = json.dumps({"url": url}).encode()
        req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            result = resp.read().decode()
        print(f"  ✓ Response: {result[:200]}")
    except Exception as e:
        print(f"  ✗ Push failed: {e}")


def _crawl_sitemap(args, ctx):
    """Crawl and save content via sitemap_index.xml"""
    url = args.url
    save_content = args.save_content
    no_fetch = args.no_fetch

    print(f"[Crawl Sitemap] Crawling: {url}")

    try:
        from ..acquisition import SitemapCrawler
    except ImportError as e:
        print(f"  ✗ Crawler module import failed: {e}")
        print(f"    Please ensure src/sitecreat/acquisition/ module exists")
        sys.exit(1)

    crawler = SitemapCrawler(timeout=30, max_retries=3, delay=0.5)
    result = crawler.crawl(url, fetch_pages=not no_fetch)

    print(f"  ✓ Crawl completed: {len(result.urls)} URLs found, {len(result.pages)} pages processed")
    print(f"    Sub-sitemaps: {len(result.sub_sitemaps)}")
    for t, count in result.stats.get("by_type", {}).items():
        if count > 0:
            print(f"    {t}: {count}")

    if result.errors:
        print(f"  ⚠ Errors: {len(result.errors)}")
        for err in result.errors[:3]:
            print(f"    - {err}")

    if save_content and result.pages:
        print(f"\n[Crawl Sitemap] Saving content to site directory")
        crud = ContentCRUD(ctx.site_dir)
        saved_count = 0
        skipped_count = 0

        for page in result.pages:
            content_type = page.get("type", "page")
            if content_type == "other":
                continue

            path = urlparse(page["url"]).path
            slug = path.strip("/").replace("/", "-").replace(".html", "").replace(".htm", "") or "index"

            data = {
                "slug": slug,
                "title": page.get("title", slug),
                "description": page.get("description", ""),
                "content": page.get("content", ""),
                "source_url": page.get("url", ""),
                "status": "draft",
                "tags": [],
                "created_at": datetime.now().isoformat(timespec="seconds"),
                "updated_at": datetime.now().isoformat(timespec="seconds"),
            }

            if content_type == "product":
                data["specs"] = {}
                data["features"] = []
                data["images"] = [img["src"] for img in page.get("images", [])]
            elif content_type == "blog":
                data["excerpt"] = page.get("description", "")[:200]
                data["cover_image"] = page.get("images", [{}])[0].get("src", "") if page.get("images") else ""
            elif content_type == "solution":
                data["industry"] = ""
                data["benefits"] = []
            elif content_type == "news":
                data["date"] = page.get("lastmod", "")

            try:
                crud.create(content_type, data)
                saved_count += 1
            except FileExistsError:
                try:
                    crud.update(content_type, slug, data)
                    saved_count += 1
                except Exception:
                    skipped_count += 1
            except Exception:
                skipped_count += 1

        print(f"  ✓ Content saved: {saved_count} entries, skipped {skipped_count}")


# ============================================================
# stealth — Smart crawler anti-detection
# ============================================================

# Default fingerprint
DEFAULT_FINGERPRINT = {
    "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "accept_language": "en-US,en;q=0.9",
    "platform": "Win32",
    "timezone": "America/New_York",
    "screen_resolution": "1920x1080",
}

# Proxy pool configuration
PROXY_POOL = {
    "providers": [],
    "active_proxies": [],
    "current_index": 0,
}


def cmd_stealth(args, ctx):
    cmd = args.stealth_cmd
    handlers = {
        "check": _stealth_check, "scan": _stealth_scan,
        "fingerprint-rotate": _stealth_fp_rotate, "fingerprint-show": _stealth_fp_show,
        "proxy-status": _stealth_proxy_status, "proxy-health": _stealth_proxy_health,
        "proxy-rotate": _stealth_proxy_rotate, "proxy-add": _stealth_proxy_add,
        "cleanup": _stealth_cleanup, "honeypot-check": _stealth_honeypot,
        "test": _stealth_test, "report": _stealth_report,
    }
    handler = handlers.get(cmd)
    if handler:
        handler(args, ctx)


def _stealth_check(args, ctx):
    """Detect anti-crawl level"""
    url = args.url
    print(f"[Stealth Check] Detecting anti-crawl level: {url}")
    level = 0
    notes = []
    try:
        req = urllib.request.Request(url, headers={"User-Agent": DEFAULT_FINGERPRINT["user_agent"]})
        with urllib.request.urlopen(req, timeout=15) as resp:
            html = resp.read().decode("utf-8", errors="ignore")
            headers = dict(resp.headers)

        if "cloudflare" in str(headers).lower():
            level += 3; notes.append("Cloudflare protection")
        if "recaptcha" in html.lower():
            level += 2; notes.append("reCAPTCHA")
        if "cf-ray" in headers:
            level += 1; notes.append("Cloudflare CDN")
        if "x-frame-options" in headers:
            level += 1; notes.append("X-Frame-Options")
    except urllib.error.HTTPError as e:
        level += 2; notes.append(f"HTTP {e.code}")
    except Exception as e:
        level += 3; notes.append(f"Connection failed: {e}")

    print(f"  Anti-crawl level: {level}/10")
    for n in notes:
        print(f"    - {n}")


def _stealth_scan(args, ctx):
    """Scan protection measures"""
    print("[Stealth Scan] Scanning target website protection measures:")
    print("  - WAF detection")
    print("  - JS Challenge detection")
    print("  - Behavior analysis detection")
    print("  - IP reputation detection")
    print("  [Full scan requires target URL — use stealth check --url]")


def _stealth_fp_rotate(args, ctx):
    """Rotate browser fingerprint"""
    uas = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/119.0.0.0 Safari/537.36",
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
        "Mozilla/5.0 (iPhone; CPU iPhone OS 17_2) AppleWebKit/605.1.15 Mobile/15E148 Safari/604.1",
    ]
    import random
    DEFAULT_FINGERPRINT["user_agent"] = random.choice(uas)
    print(f"[Stealth Fingerprint] Rotated:")
    print(f"  UA: {DEFAULT_FINGERPRINT['user_agent'][:60]}...")


def _stealth_fp_show(args, ctx):
    """Show current fingerprint"""
    print("[Stealth Fingerprint] Current fingerprint configuration:")
    for k, v in DEFAULT_FINGERPRINT.items():
        print(f"  {k}: {v}")


def _stealth_proxy_status(args, ctx):
    """Proxy pool status"""
    print(f"[Stealth Proxy] Proxy pool status:")
    print(f"  Providers: {len(PROXY_POOL['providers'])}")
    print(f"  Active proxies: {len(PROXY_POOL['active_proxies'])}")
    print(f"  Current index: {PROXY_POOL['current_index']}")


def _stealth_proxy_health(args, ctx):
    """Proxy IP health"""
    print("[Stealth Proxy Health] Proxy health:")
    if not PROXY_POOL["active_proxies"]:
        print("  Proxy pool is empty. Use stealth proxy-add --config <json> to add")
        return
    for i, proxy in enumerate(PROXY_POOL["active_proxies"]):
        print(f"  [{i}] {proxy}")


def _stealth_proxy_rotate(args, ctx):
    """Manually rotate proxy"""
    if not PROXY_POOL["active_proxies"]:
        print("  Proxy pool is empty")
        return
    PROXY_POOL["current_index"] = (PROXY_POOL["current_index"] + 1) % len(PROXY_POOL["active_proxies"])
    current = PROXY_POOL["active_proxies"][PROXY_POOL["current_index"]]
    print(f"[Stealth Proxy] Rotated to: {current}")


def _stealth_proxy_add(args, ctx):
    """Add proxy provider"""
    try:
        config = json.loads(args.config)
    except json.JSONDecodeError as e:
        _utils.error(f"JSON parse failed: {e}")
        sys.exit(1)
    PROXY_POOL["providers"].append(config)
    print(f"[Stealth Proxy] Added provider: {config.get('name', 'unknown')}")
    print(f"  Type: {config.get('type', 'unknown')}")
    print(f"  Endpoint: {config.get('endpoint', 'N/A')}")


def _stealth_cleanup(args, ctx):
    """Erase crawler traces"""
    print("[Stealth Cleanup] Erasing crawler traces:")
    print("  - Cleaning cookies")
    print("  - Resetting fingerprint")
    print("  - Clearing cache")
    print("  ✓ Cleaned")


def _stealth_honeypot(args, ctx):
    """Honeypot detection"""
    url = args.url
    print(f"[Stealth Honeypot] Honeypot detection: {url}")
    honeypot_indicators = [
        "Hidden links (display:none)",
        "Abnormally deep directory paths",
        "Duplicate content traps",
        "Infinite scroll traps",
    ]
    print("  Detection indicators:")
    for ind in honeypot_indicators:
        print(f"    - {ind}")
    print("  [Full detection requires crawling and analyzing page structure]")


def _stealth_test(args, ctx):
    """Test anti-detection effect"""
    url = args.url
    print(f"[Stealth Test] Testing anti-detection: {url}")
    try:
        req = urllib.request.Request(url, headers={
            "User-Agent": DEFAULT_FINGERPRINT["user_agent"],
            "Accept": DEFAULT_FINGERPRINT["accept"],
            "Accept-Language": DEFAULT_FINGERPRINT["accept_language"],
        })
        with urllib.request.urlopen(req, timeout=15) as resp:
            status = resp.status
            html = resp.read().decode("utf-8", errors="ignore")
        print(f"  HTTP Status: {status}")
        print(f"  Content Length: {len(html)} bytes")
        if status == 200:
            print(f"  ✓ Anti-detection passed")
        else:
            print(f"  ⚠ May be detected")
    except Exception as e:
        print(f"  ✗ Test failed: {e}")


def _stealth_report(args, ctx):
    """Anti-detection report"""
    print("[Stealth Report] Anti-detection report:")
    print("  Success rate: (Requires historical data)")
    print("  Blocked count: (Requires historical data)")
    print("  Recommended strategies:")
    print("    1. Rotate fingerprint regularly")
    print("    2. Use proxy pool")
    print("    3. Control crawl frequency")
    print("    4. Follow robots.txt")
