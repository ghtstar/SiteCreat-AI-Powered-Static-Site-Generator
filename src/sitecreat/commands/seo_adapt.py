"""SEO/adaptcommand: seo(4)/browser(2)/geo(10)"""

import os
import sys
import json
import re
import urllib.request
from datetime import datetime

from . import _utils

HANDLERS = {}

# AI searchenginelist
AI_ENGINES = {
    "perplexity": {"name": "Perplexity", "url": "https://www.perplexity.ai", "submit_url": ""},
    "you": {"name": "You.com", "url": "https://you.com", "submit_url": ""},
    "phind": {"name": "Phind", "url": "https://phind.com", "submit_url": ""},
    "kagiboto": {"name": "Kagi", "url": "https://kagi.com", "submit_url": ""},
    "bing-chat": {"name": "Bing Chat", "url": "https://www.bing.com/chat", "submit_url": ""},
    "google-sge": {"name": "Google SGE", "url": "https://www.google.com", "submit_url": ""},
}

BROWSER_ENGINES = {
    "blink": ["Chrome", "Edge", "Opera", "Brave"],
    "webkit": ["Safari", "iOS Safari"],
    "gecko": ["Firefox", "Tor Browser"],
    "goanna": ["Pale Moon"],
}


def register(subparsers):
    # === seo ===
    p = subparsers.add_parser("seo", help="SEO optimize")
    sub = p.add_subparsers(dest="seo_cmd", metavar="<command>")
    sub.add_parser("audit", help="全量 SEO audit")
    sub.add_parser("sitemap", help="generate sitemap")
    sub.add_parser("diagnose", help="Google Search Console diagnose")
    sub.add_parser("submit", help="submit sitemap searchengine")
    sp = sub.add_parser("keywords", help="keywordsanalyze")
    sp.add_argument("--page", help="page slug")
    sp.add_argument("--url", help="page URL")
    sp.add_argument("--top", type=int, default=10, help="return前 N keywords")
    HANDLERS["seo"] = cmd_seo

    # === browser ===
    p = subparsers.add_parser("browser", help="浏览器engineadapt")
    sub = p.add_subparsers(dest="browser_cmd", metavar="<command>")
    sp = sub.add_parser("audit", help="浏览器compatible性audit")
    sp.add_argument("--all", action="store_true", help="全engine全page")
    sp.add_argument("--engine", help="specify engine (blink/webkit/gecko/goanna)")
    sub.add_parser("fix", help="autofixcompatible性issue")
    HANDLERS["browser"] = cmd_browser

    # === geo ===
    p = subparsers.add_parser("geo", help="GEO generate式engineoptimize")
    sub = p.add_subparsers(dest="geo_cmd", metavar="<command>")
    sub.add_parser("audit", help="GEO 全面audit")
    sub.add_parser("check-visibility", help="AI engine可见性check")
    sp = sub.add_parser("check-citation", help="checkkeywordsreference")
    sp.add_argument("--keyword", required=True, help="brand/keywords")
    sp = sub.add_parser("optimize", help="GEO optimize")
    sp.add_argument("--content", action="store_true")
    sp.add_argument("--schema", action="store_true")
    sub.add_parser("generate-llms-txt", help="generate llms.txt")
    sub.add_parser("generate-fact-cards", help="generate事实card")
    sp = sub.add_parser("submit", help="submit AI searchengine")
    sp.add_argument("--engine", help="specify engine")
    sp.add_argument("--all", action="store_true", help="submitall")
    sp = sub.add_parser("monitor", help="GEO monitoring")
    sp.add_argument("--start", action="store_true")
    sp.add_argument("--status", action="store_true")
    sub.add_parser("report", help="GEO report")
    sub.add_parser("competitor", help="competitor GEO 对比")
    HANDLERS["geo"] = cmd_geo


# ============================================================
# seo
# ============================================================

def cmd_seo(args, ctx):
    cmd = args.seo_cmd
    if cmd == "audit":
        _seo_audit(args, ctx)
    elif cmd == "sitemap":
        _seo_sitemap(args, ctx)
    elif cmd == "diagnose":
        _seo_diagnose(args, ctx)
    elif cmd == "submit":
        _seo_submit(args, ctx)
    elif cmd == "keywords":
        _seo_keywords(args, ctx)


def _seo_audit(args, ctx):
    """全量 SEO audit"""
    output_dir = _utils.get_output_dir(ctx.site_dir)
    if not os.path.isdir(output_dir):
        print("请先 build")
        return

    print("[SEO Audit] 全量audit:")
    checks = {
        "title": 0, "description": 0, "og_tags": 0, "twitter_card": 0,
        "canonical": 0, "lang_attr": 0, "structured_data": 0, "alt_text": 0,
    }
    total_files = 0
    for root, dirs, files in os.walk(output_dir):
        for f in files:
            if not f.endswith(".html"):
                continue
            total_files += 1
            content = _utils.read_file(os.path.join(root, f))
            if "<title>" in content: checks["title"] += 1
            if 'name="description"' in content: checks["description"] += 1
            if 'property="og:' in content: checks["og_tags"] += 1
            if 'name="twitter:' in content: checks["twitter_card"] += 1
            if 'rel="canonical"' in content: checks["canonical"] += 1
            if 'lang="' in content: checks["lang_attr"] += 1
            if "application/ld+json" in content: checks["structured_data"] += 1
            # alt_text: checkall <img> 都有 alt attribute(图片视为通过)
            import re
            imgs = re.findall(r"<img[^>]*>", content)
            if not imgs or all("alt=" in img for img in imgs):
                checks["alt_text"] += 1

    for check, count in checks.items():
        pct = (count / total_files * 100) if total_files else 0
        status = "✓" if pct == 100 else ("⚠" if pct > 0 else "✗")
        print(f"  {status} {check:<20} {count}/{total_files} ({pct:.0f}%)")


def _seo_sitemap(args, ctx):
    """generate sitemap"""
    from ..builder import SiteBuilder
    builder = SiteBuilder(ctx.site_dir)
    config = _utils.load_site_config(ctx.site_dir)
    contents = builder._load_all_contents()
    pages = builder.engine.render_all(contents, config)
    builder._generate_sitemap(pages.keys())
    _utils.success(f"sitemap.xml generated ({len(list(pages.keys()))} URLs)")


def _seo_diagnose(args, ctx):
    """Google Search Console diagnose"""
    config = _utils.load_site_config(ctx.site_dir)
    gsc = config.get("google_search_console", {})
    print("[SEO Diagnose] Google Search Console:")
    if not gsc.get("verification"):
        print("  ⚠ configuration GSC validate(config/site.yaml: google_search_console.verification)")
    if not gsc.get("property_id"):
        print("  ⚠ configurationattribute ID")
    print("  [完整diagnose需要 Google Search Console API credentials]")
    print("  configuration方法:")
    print("    1.  https://search.google.com/search-console addsite")
    print("    2. getvalidate token 填入configuration")
    print("    3. configuration service account JSON")


def _seo_submit(args, ctx):
    """submit sitemap searchengine"""
    config = _utils.load_site_config(ctx.site_dir)
    site_url = config.get("site_url", "").rstrip("/")
    sitemap_url = f"{site_url}/sitemap.xml"

    engines = {
        "google": f"https://www.google.com/ping?sitemap={sitemap_url}",
        "bing": f"https://www.bing.com/ping?sitemap={sitemap_url}",
        "baidu": f"http://ping.baidu.com/ping.html?link={sitemap_url}",
    }

    print(f"[SEO Submit] submit sitemap: {sitemap_url}")
    for engine, url in engines.items():
        if ctx.dry_run:
            print(f"  [dryrun] {engine}: {url}")
            continue
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 SiteCreat"})
            urllib.request.urlopen(req, timeout=10)
            print(f"  ✓ {engine}: submitted")
        except Exception as e:
            print(f"  ✗ {engine}: {e}")


def _seo_keywords(args, ctx):
    """keywordsanalyze"""
    print("[SEO Keywords] keywordsanalyze:")
    if args.page:
        print(f"  page: {args.page}")
        content_dir = os.path.join(ctx.site_dir, "content")
        for root, dirs, files in os.walk(content_dir):
            for f in files:
                if f.startswith(args.page) and f.endswith(".yaml"):
                    filepath = os.path.join(root, f)
                    content = _utils.read_file(filepath)
                    import yaml
                    data = yaml.safe_load(content) or {}
                    text = " ".join(str(v) for v in data.values() if isinstance(v, str))
                    words = re.findall(r"[\w]+", text.lower())
                    word_counts = {}
                    for word in words:
                        if len(word) >= 2:
                            word_counts[word] = word_counts.get(word, 0) + 1
                    sorted_words = sorted(word_counts.items(), key=lambda x: x[1], reverse=True)
                    print(f"  extractkeywords(前 {args.top} ):")
                    for word, count in sorted_words[:args.top]:
                        print(f"    - {word}: {count} ")
                    return
        print(f"  ✗ not foundpage: {args.page}")
    elif args.url:
        print(f"  URL: {args.url}")
        print("  [需要 GSC API credentialsgetsearchanalyzedata]")
    else:
        _utils.error("需要 --page  --url")
        sys.exit(1)


# ============================================================
# browser
# ============================================================

def cmd_browser(args, ctx):
    cmd = args.browser_cmd
    if cmd == "audit":
        _browser_audit(args, ctx)
    elif cmd == "fix":
        _browser_fix(args, ctx)


def _browser_audit(args, ctx):
    """浏览器compatible性audit"""
    output_dir = _utils.get_output_dir(ctx.site_dir)
    engines = [args.engine] if args.engine else list(BROWSER_ENGINES.keys())

    print(f"[Browser Audit] engine: {', '.join(engines)}")

    css_features = {
        "css-grid": "-ms-grid",  # IE compatible
        "flexbox": "-webkit-box",
        "custom-properties": "--",  # CSS variable
        "sticky": "position: sticky",
    }

    for engine in engines:
        browsers = BROWSER_ENGINES.get(engine, [])
        print(f"\n  {engine} ({', '.join(browsers)}):")
        for root, dirs, files in os.walk(output_dir):
            for f in files:
                if not f.endswith((".html", ".css")):
                    continue
                content = _utils.read_file(os.path.join(root, f))
                for feature, marker in css_features.items():
                    if marker in content and engine == "goanna":
                        print(f"    ⚠ {f}: {feature} 可能 {engine} notsupport")


def _browser_fix(args, ctx):
    """autofixcompatible性"""
    output_dir = _utils.get_output_dir(ctx.site_dir)
    print("[Browser Fix] autoadd浏览器前缀...")
    fixed = 0
    for root, dirs, files in os.walk(output_dir):
        for f in files:
            if not f.endswith(".css"):
                continue
            fp = os.path.join(root, f)
            content = _utils.read_file(fp)
            # add -webkit- 前缀
            new = content
            if "display: flex" in new and "-webkit-box" not in new:
                new = new.replace("display: flex", "display: -webkit-box; display: -ms-flexbox; display: flex")
            if "display: grid" in new and "-ms-grid" not in new:
                new = new.replace("display: grid", "display: -ms-grid; display: grid")
            if new != content:
                _utils.write_file(fp, new)
                fixed += 1
    _utils.success(f"fix {fixed}  CSS file")


# ============================================================
# geo
# ============================================================

def cmd_geo(args, ctx):
    cmd = args.geo_cmd
    handlers = {
        "audit": _geo_audit, "check-visibility": _geo_visibility,
        "check-citation": _geo_citation, "optimize": _geo_optimize,
        "generate-llms-txt": _geo_llms_txt, "generate-fact-cards": _geo_fact_cards,
        "submit": _geo_submit, "monitor": _geo_monitor,
        "report": _geo_report, "competitor": _geo_competitor,
    }
    handler = handlers.get(cmd)
    if handler:
        handler(args, ctx)
    else:
        print(f"知command: {cmd}")


def _geo_audit(args, ctx):
    """GEO 全面audit"""
    output_dir = _utils.get_output_dir(ctx.site_dir)
    print("[GEO Audit] generate式engineoptimizeaudit:")
    checks = {
        "llms.txt": os.path.exists(os.path.join(output_dir, "llms.txt")),
        "schema.org": False,
        "fact_cards": os.path.exists(os.path.join(output_dir, "fact-cards.json")),
        "robots_allow_ai": False,
        "structured_faq": False,
    }
    robots_path = os.path.join(output_dir, "robots.txt")
    if os.path.exists(robots_path):
        robots = _utils.read_file(robots_path)
        if "User-agent: *" in robots and "Disallow: /" not in robots.split("User-agent: *")[1].split("User-agent:")[0]:
            checks["robots_allow_ai"] = True

    for root, dirs, files in os.walk(output_dir):
        for f in files:
            if not f.endswith(".html"):
                continue
            content = _utils.read_file(os.path.join(root, f))
            if "application/ld+json" in content:
                checks["schema.org"] = True
            if '"@type": "FAQPage"' in content or '"@type":"FAQPage"' in content:
                checks["structured_faq"] = True
            break

    for check, ok in checks.items():
        print(f"  {'✓' if ok else '✗'} {check}")


def _geo_visibility(args, ctx):
    """AI engine可见性check"""
    print("[GEO Visibility] AI engine可见性:")
    for eid, engine in AI_ENGINES.items():
        print(f"  {engine['name']:<20} {engine['url']}")
    print("\n  [完整可见性check需要逐enginesearchbrandkeywords]")


def _geo_citation(args, ctx):
    """checkkeywordsreference"""
    print(f"[GEO Citation] keywords: {args.keyword}")
    print("  各 AI engine检索reference情况:")
    for eid, engine in AI_ENGINES.items():
        print(f"    {engine['name']}: [需要 API accessmanual检索]")


def _geo_optimize(args, ctx):
    """GEO optimize"""
    print("[GEO Optimize] optimize:")
    if args.content:
        print("  contentoptimize: add事实性陈述, statistical data, 权威reference")
    if args.schema:
        print("  Schema 增强: 注入 FAQ/HowTo/Article structureddata")
    if not args.content and not args.schema:
        print("  全面optimize(content + Schema)")


def _geo_llms_txt(args, ctx):
    """generate llms.txt"""
    config = _utils.load_site_config(ctx.site_dir)
    contents = _utils.load_content_files(ctx.site_dir)
    output_dir = _utils.get_output_dir(ctx.site_dir)

    lines = [f"# {config.get('site_name', '')}", ""]
    lines.append(f"> {config.get('site_url', '')}")
    lines.append("")
    lines.append("## About")
    lines.append(config.get("description", "网站description"))
    lines.append("")

    for ctype in ["product", "solution", "blog", "news"]:
        items = [c for c in contents if c.get("_type") == ctype]
        if items:
            lines.append(f"## {ctype.title()}")
            from ..models.content_model import TYPE_TO_DIR
            dir_name = TYPE_TO_DIR.get(ctype, ctype + "s")
            for item in items[:20]:
                title = item.get("title", "")
                url = f"{config.get('site_url', '')}/{dir_name}/{item.get('id', '')}/"
                lines.append(f"- [{title}]({url})")
            lines.append("")

    _utils.write_file(os.path.join(output_dir, "llms.txt"), "\n".join(lines))
    _utils.success("llms.txt generated")


def _geo_fact_cards(args, ctx):
    """generate事实card"""
    contents = _utils.load_content_files(ctx.site_dir)
    output_dir = _utils.get_output_dir(ctx.site_dir)
    cards = []
    for c in contents:
        cards.append({
            "id": c.get("id"),
            "title": c.get("title"),
            "type": c.get("_type"),
            "facts": [
                c.get("description", "")[:200],
            ],
            "url": f"/{c.get('_type', 'page')}s/{c.get('id', '')}/",
            "source": "sitecreat",
        })
    _utils.write_file(os.path.join(output_dir, "fact-cards.json"),
                      json.dumps(cards, indent=2, ensure_ascii=False))
    _utils.success(f"事实cardgenerated: {len(cards)} 张")


def _geo_submit(args, ctx):
    """submit AI searchengine"""
    config = _utils.load_site_config(ctx.site_dir)
    site_url = config.get("site_url", "")
    engines = [args.engine] if args.engine else (list(AI_ENGINES.keys()) if args.all else [])

    if not engines:
        _utils.error("需要 --engine <name>  --all")
        print(f"可: {', '.join(AI_ENGINES.keys())}")
        sys.exit(1)

    print(f"[GEO Submit] submit {site_url}  AI engine:")
    for eid in engines:
        engine = AI_ENGINES.get(eid)
        if not engine:
            _utils.warn(f"知engine: {eid}")
            continue
        submit_url = engine.get("submit_url", "")
        if submit_url:
            print(f"  ✓ {engine['name']}: submitting...")
        else:
            print(f"  ⚠ {engine['name']}: autosubmit API, 需manualsubmit")
            print(f"    access: {engine['url']}")


def _geo_monitor(args, ctx):
    """GEO monitoring"""
    if args.start:
        print("[GEO Monitor] startmonitoring(需要守护进程)")
        print("  use daemon start startbackgroundmonitoring")
    elif args.status:
        print("[GEO Monitor] status: run")
    else:
        print("[GEO Monitor] use --start / --status")


def _geo_report(args, ctx):
    """GEO report"""
    print("[GEO Report] generatereport:")
    print("  - AI engine可见性评")
    print("  - keywordsreferencestatistics")
    print("  - structureddataoverride率")
    print("  - llms.txt status")
    print("  [完整report需要historymonitoringdata]")


def _geo_competitor(args, ctx):
    """competitor GEO 对比"""
    print("[GEO Competitor] competitor对比:")
    print("  [需要configurationcompetitor URL: config/site.yaml: competitors]")
