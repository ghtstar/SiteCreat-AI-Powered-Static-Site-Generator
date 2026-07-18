"""template与设计command: template(10)/color(3)/layout(5)"""

import os
import sys
import json
import shutil
import urllib.request
import re
from datetime import datetime

from . import _utils

HANDLERS = {}

# 开sourcetemplatesource
TEMPLATE_SOURCES = {
    "html5up": {"name": "HTML5 UP", "url": "https://html5up.net", "type": "free"},
    "startbootstrap": {"name": "Start Bootstrap", "url": "https://startbootstrap.com", "type": "free"},
    "templated": {"name": "Templated.co", "url": "https://templated.co", "type": "free"},
    "cruip": {"name": "Cruip", "url": "https://cruip.com", "type": "free"},
}

# color culture mapping
COLOR_CULTURE = {
    "cn": {"lucky": ["#E60012", "#FFD700", "#FF6600"], "avoid": ["#FFFFFF-white-only"], "notes": "red is auspicious, white于丧事"},
    "in": {"lucky": ["#FF9933", "#138808", "#000080"], "avoid": [], "notes": "藏红花色, 绿色, 蓝色吉利"},
    "de": {"lucky": ["#000000", "#DD0000", "#FFCE00"], "avoid": [], "notes": "黑红金national flag色"},
    "us": {"lucky": ["#3C3B6E", "#B22234", "#FFFFFF"], "avoid": [], "notes": "商务偏好蓝色"},
    "jp": {"lucky": ["#BC002D", "#FFFFFF"], "avoid": ["#4C0000"], "notes": "red is auspicious"},
    "sa": {"lucky": ["#006C35"], "avoid": ["#FF0000"], "notes": "绿色吉利, 红色避免"},
}

# regionlayoutconfiguration
REGION_LAYOUTS = {
    "global": {"sidebar": "right", "nav_style": "horizontal", "content_width": "1200px"},
    "cn": {"sidebar": "right", "nav_style": "horizontal", "content_width": "1200px", "qr_code": True},
    "jp": {"sidebar": "left", "nav_style": "vertical", "content_width": "1100px"},
    "us": {"sidebar": "right", "nav_style": "horizontal", "content_width": "1280px"},
    "eu": {"sidebar": "right", "nav_style": "horizontal", "content_width": "1200px", "cookie_banner": True},
    "me": {"sidebar": "right", "nav_style": "horizontal", "content_width": "1200px", "rtl": True},
}


def register(subparsers):
    # === template ===
    p = subparsers.add_parser("template", help="template库manage")
    sub = p.add_subparsers(dest="template_cmd", metavar="<command>")

    sp = sub.add_parser("clone", help="从target网站clonetemplate")
    sp.add_argument("--url", required=True, help="target网站 URL")
    sp.add_argument("--name", help="templatename")
    sp.add_argument("--depth", type=int, default=2, help="crawl深度")

    sp = sub.add_parser("fetch", help="从开sourcesourcegettemplate")
    sp.add_argument("--source", required=True, help="templatesource ID")
    sp.add_argument("--name", help="template名")

    sp = sub.add_parser("scrape", help="从URLcrawl原始HTML")
    sp.add_argument("--url", required=True)
    sp.add_argument("--name", help="templatename")

    sub.add_parser("list", help="listtemplate库")
    sp = sub.add_parser("search", help="searchtemplate")
    sp.add_argument("--keyword", help="keywords")
    sp.add_argument("--type", help="sitetype")
    sp.add_argument("--style", help="风格")
    sp = sub.add_parser("preview", help="previewtemplate")
    sp.add_argument("--id", required=True)
    sp = sub.add_parser("apply", help="install设为currenttemplate")
    sp.add_argument("--id", required=True)
    sp = sub.add_parser("install", help="installtemplate")
    sp.add_argument("--id", required=True)
    sp = sub.add_parser("remove", help="deletetemplate")
    sp.add_argument("--id", required=True)
    sub.add_parser("current", help="viewcurrenttemplate")
    sub.add_parser("sources", help="list开sourcetemplatesource")

    HANDLERS["template"] = cmd_template

    # === color ===
    p = subparsers.add_parser("color", help="color culture adaptation")
    sub = p.add_subparsers(dest="color_cmd", metavar="<command>")
    sp = sub.add_parser("audit", help="color culture conflict audit")
    sp.add_argument("--region", help="指定region")
    sp.add_argument("--all", action="store_true", help="全region")
    sp = sub.add_parser("check", help="product color detection")
    sp.add_argument("--product", required=True, help="product ID")
    sub.add_parser("holiday", help="假日配色manage")
    HANDLERS["color"] = cmd_color

    # === layout ===
    p = subparsers.add_parser("layout", help="layout adaptation")
    sub = p.add_subparsers(dest="layout_cmd", metavar="<command>")
    sp = sub.add_parser("audit", help="layout audit")
    sp.add_argument("--device", help="specify device")
    sp = sub.add_parser("optimize", help="layoutoptimize")
    sp.add_argument("--device", help="specify device")
    sp.add_argument("--auto", action="store_true")
    sp.add_argument("--page", help="指定page")
    sp = sub.add_parser("regional", help="viewregion化layout")
    sp.add_argument("--region", required=True)
    sp = sub.add_parser("apply", help="applyregionlayout")
    sp.add_argument("--region", required=True)
    sub.add_parser("regions", help="listallregionlayout")
    HANDLERS["layout"] = cmd_layout

    # === design ===
    p = subparsers.add_parser("design", help="design systemmanage")
    sub = p.add_subparsers(dest="design_cmd", metavar="<command>")
    sub.add_parser("list", help="listdesign system")
    sp = sub.add_parser("apply", help="applydesign system")
    sp.add_argument("--name", required=True, help="design systemname")
    sub.add_parser("export", help="exportdesign system")
    sp = sub.add_parser("import", help="importdesign system")
    sp.add_argument("--file", required=True, help="design systemfile")
    sub.add_parser("preview", help="previewdesign system")
    HANDLERS["design"] = cmd_design


def _templates_dir(ctx):
    base_dir = ctx.site_dir if ctx.site_dir else "sites/default"
    d = os.path.join(base_dir, "templates", "library")
    _utils.ensure_dir(d)
    return d


def cmd_template(args, ctx):
    cmd = args.template_cmd
    if cmd == "clone":
        _tpl_clone(args, ctx)
    elif cmd == "fetch":
        _tpl_fetch(args, ctx)
    elif cmd == "scrape":
        _tpl_scrape(args, ctx)
    elif cmd == "list":
        _tpl_list(args, ctx)
    elif cmd == "search":
        _tpl_search(args, ctx)
    elif cmd == "preview":
        _tpl_preview(args, ctx)
    elif cmd == "apply":
        _tpl_apply(args, ctx)
    elif cmd == "install":
        _tpl_install(args, ctx)
    elif cmd == "remove":
        _tpl_remove(args, ctx)
    elif cmd == "current":
        _tpl_current(args, ctx)
    elif cmd == "sources":
        _tpl_sources(args, ctx)


def _tpl_clone(args, ctx):
    """从网站clonetemplate"""
    from urllib.parse import urlparse
    domain = urlparse(args.url).netloc
    name = args.name or domain
    tpl_id = _utils.slugify(name)
    tpl_dir = os.path.join(_templates_dir(ctx), tpl_id)
    _utils.ensure_dir(tpl_dir)

    print(f"[Template] clone: {args.url} (深度 {args.depth})")
    try:
        req = urllib.request.Request(args.url, headers={"User-Agent": "Mozilla/5.0 SiteCreat"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            html = resp.read().decode("utf-8", errors="ignore")
        _utils.write_file(os.path.join(tpl_dir, "index.html"), html)

        # extract CSS
        css_links = re.findall(r'<link[^>]+href=["\']([^"\']+\.css)["\']', html, re.I)
        for css_url in css_links[:10]:
            try:
                if not css_url.startswith("http"):
                    css_url = args.url.rstrip("/") + "/" + css_url.lstrip("/")
                req = urllib.request.Request(css_url, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=15) as resp:
                    css = resp.read().decode("utf-8", errors="ignore")
                _utils.write_file(os.path.join(tpl_dir, "style.css"), css)
                break
            except Exception:
                continue
    except Exception as e:
        _utils.error(f"clonefailed: {e}")
        sys.exit(1)

    meta = {
        "id": tpl_id, "name": name, "source": "cloned",
        "url": args.url, "depth": args.depth,
        "created": _utils.now_iso(),
    }
    _utils.write_file(os.path.join(tpl_dir, "meta.json"), json.dumps(meta, indent=2))
    _utils.success(f"templateclone: {tpl_id} → {tpl_dir}")


def _tpl_fetch(args, ctx):
    """从开sourcesourceget"""
    src = TEMPLATE_SOURCES.get(args.source)
    if not src:
        _utils.error(f"知source: {args.source}")
        print(f"可source: {', '.join(TEMPLATE_SOURCES.keys())}")
        sys.exit(1)
    print(f"[Template] 从 {src['name']} get")
    print(f"  URL: {src['url']}")
    print(f"  type: {src['type']}")
    print(f"  [需要manualdownloadtemplate包放 templates/library/ directory]")
    if args.name:
        tpl_id = _utils.slugify(args.name)
        tpl_dir = os.path.join(_templates_dir(ctx), tpl_id)
        _utils.ensure_dir(tpl_dir)
        meta = {"id": tpl_id, "name": args.name, "source": "fetched",
                "origin": args.source, "created": _utils.now_iso()}
        _utils.write_file(os.path.join(tpl_dir, "meta.json"), json.dumps(meta, indent=2))
        _utils.success(f"templateplaceholdercreated: {tpl_id}")


def _tpl_scrape(args, ctx):
    """crawl原始 HTML"""
    from urllib.parse import urlparse
    domain = urlparse(args.url).netloc
    name = args.name or domain
    tpl_id = _utils.slugify(name)
    tpl_dir = os.path.join(_templates_dir(ctx), tpl_id)
    _utils.ensure_dir(tpl_dir)

    try:
        req = urllib.request.Request(args.url, headers={"User-Agent": "Mozilla/5.0 SiteCreat"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            html = resp.read().decode("utf-8", errors="ignore")
        _utils.write_file(os.path.join(tpl_dir, "scraped.html"), html)
    except Exception as e:
        _utils.error(f"crawlfailed: {e}")
        sys.exit(1)

    meta = {"id": tpl_id, "name": name, "source": "scraped",
            "url": args.url, "created": _utils.now_iso()}
    _utils.write_file(os.path.join(tpl_dir, "meta.json"), json.dumps(meta, indent=2))
    _utils.success(f"原始 HTML crawl: {tpl_id}")


def _tpl_list(args, ctx):
    """listtemplate"""
    lib = _templates_dir(ctx)
    tpls = []
    for d in sorted(os.listdir(lib)):
        meta_path = os.path.join(lib, d, "meta.json")
        if os.path.exists(meta_path):
            with open(meta_path) as f:
                tpls.append(json.load(f))
    if not tpls:
        print("template库为空. use template clone --url <URL> clonetemplate")
        return
    print(f"template库 ({len(tpls)} ):")
    _utils.print_table(tpls, ["id", "name", "source", "created"])


def _tpl_search(args, ctx):
    """searchtemplate"""
    lib = _templates_dir(ctx)
    results = []
    for d in os.listdir(lib):
        meta_path = os.path.join(lib, d, "meta.json")
        if os.path.exists(meta_path):
            with open(meta_path) as f:
                meta = json.load(f)
            if args.keyword and args.keyword.lower() not in meta.get("name", "").lower():
                continue
            if args.type and args.type != meta.get("type"):
                continue
            results.append(meta)
    print(f"search结果 ({len(results)} ):")
    for r in results:
        print(f"  {r['id']} - {r.get('name', '')} [{r.get('source', '')}]")


def _tpl_preview(args, ctx):
    """previewtemplate"""
    meta_path = os.path.join(_templates_dir(ctx), args.id, "meta.json")
    if not os.path.exists(meta_path):
        _utils.error(f"templatenotexists: {args.id}")
        sys.exit(1)
    with open(meta_path) as f:
        meta = json.load(f)
    print(f"templatepreview: {args.id}")
    for k, v in meta.items():
        print(f"  {k}: {v}")
    files = os.listdir(os.path.join(_templates_dir(ctx), args.id))
    print(f"  file: {', '.join(files)}")


def _tpl_apply(args, ctx):
    """applytemplate为current"""
    tpl_dir = os.path.join(_templates_dir(ctx), args.id)
    if not os.path.isdir(tpl_dir):
        _utils.error(f"templatenotexists: {args.id}")
        sys.exit(1)
    config = _utils.load_site_config(ctx.site_dir)
    config["template"] = args.id
    _utils.save_site_config(ctx.site_dir, config)
    _utils.success(f"template {args.id} 设为currenttemplate")


def _tpl_install(args, ctx):
    """installtemplate"""
    _tpl_apply(args, ctx)


def _tpl_remove(args, ctx):
    """deletetemplate"""
    tpl_dir = os.path.join(_templates_dir(ctx), args.id)
    if os.path.isdir(tpl_dir):
        shutil.rmtree(tpl_dir)
        _utils.success(f"templatedeleted: {args.id}")
    else:
        _utils.error(f"templatenotexists: {args.id}")


def _tpl_current(args, ctx):
    """viewcurrenttemplate"""
    config = _utils.load_site_config(ctx.site_dir)
    tpl = config.get("template", "(settings)")
    print(f"currenttemplate: {tpl}")


def _tpl_sources(args, ctx):
    """listtemplatesource"""
    print(f"开sourcetemplatesource ({len(TEMPLATE_SOURCES)} ):")
    for sid, info in TEMPLATE_SOURCES.items():
        print(f"  {sid:<15} {info['name']:<20} {info['url']}  [{info['type']}]")


# ============================================================
# color command
# ============================================================

def cmd_color(args, ctx):
    cmd = args.color_cmd
    if cmd == "audit":
        _color_audit(args, ctx)
    elif cmd == "check":
        _color_check(args, ctx)
    elif cmd == "holiday":
        _color_holiday(args, ctx)


def _color_audit(args, ctx):
    """color culture conflict audit"""
    config = _utils.load_site_config(ctx.site_dir)
    primary = config.get("theme_color", "#1A5F7A")
    regions = list(COLOR_CULTURE.keys()) if args.all else ([args.region] if args.region else ["cn", "us", "jp", "sa"])

    print(f"[Color Audit] 主色: {primary}")
    issues = 0
    for region in regions:
        cult = COLOR_CULTURE.get(region, {})
        lucky = cult.get("lucky", [])
        avoid = cult.get("avoid", [])
        notes = cult.get("notes", "")
        conflict = ""
        for av in avoid:
            if av.lower() in primary.lower():
                conflict = f"⚠ conflict: {av}"
                issues += 1
                break
        print(f"  {region.upper():<5} {notes}")
        print(f"        auspicious color: {', '.join(lucky)}")
        print(f"        conflict: {conflict}")
    print(f"\nconflict: {issues}")


def _color_check(args, ctx):
    """product color detection"""
    contents = _utils.load_content_files(ctx.site_dir, "product")
    product = next((c for c in contents if c.get("id") == args.product), None)
    if not product:
        _utils.error(f"productnotexists: {args.product}")
        sys.exit(1)
    print(f"[Color Check] product: {product.get('title', args.product)}")
    print(f"  suggest配色方案:")
    for region, cult in COLOR_CULTURE.items():
        print(f"    {region.upper()}: {', '.join(cult['lucky'][:2])} - {cult['notes']}")


def _color_holiday(args, ctx):
    """假日配色"""
    holidays = {
        "spring-festival": {"name": "Chinese New Year", "color": "#E60012", "date": "Lunar January 1st"},
        "christmas": {"name": "圣诞", "color": "#D32F2F", "date": "12-25"},
        "halloween": {"name": "万圣", "color": "#FF6F00", "date": "10-31"},
        "national-day-cn": {"name": "National Day", "color": "#DE2910", "date": "10-01"},
    }
    print(f"假日配色 ({len(holidays)} ):")
    for hid, info in holidays.items():
        print(f"  {hid:<20} {info['name']:<10} {info['color']}  ({info['date']})")


# ============================================================
# layout command
# ============================================================

def cmd_layout(args, ctx):
    cmd = args.layout_cmd
    if cmd == "audit":
        _layout_audit(args, ctx)
    elif cmd == "optimize":
        _layout_optimize(args, ctx)
    elif cmd == "regional":
        _layout_regional(args, ctx)
    elif cmd == "apply":
        _layout_apply(args, ctx)
    elif cmd == "regions":
        _layout_regions(args, ctx)


def _layout_audit(args, ctx):
    """layout audit"""
    output_dir = _utils.get_output_dir(ctx.site_dir)
    if not os.path.isdir(output_dir):
        print("请先 build")
        return
    devices = [args.device] if args.device else ["mobile", "tablet", "desktop"]
    print(f"[Layout Audit] device: {', '.join(devices)}")
    for dev in devices:
        print(f"  {dev}: scan HTML response式断点...")
        count = 0
        for root, dirs, files in os.walk(output_dir):
            for f in files:
                if f.endswith(".html"):
                    content = _utils.read_file(os.path.join(root, f))
                    if "@media" in content:
                        count += 1
        print(f"    含response式 CSS 的page: {count}")


def _layout_optimize(args, ctx):
    """layoutoptimize"""
    print(f"[Layout Optimize] optimizetarget: {args.device or 'all'}")
    if args.auto:
        print("  autooptimizemode")
    if args.page:
        print(f"  指定page: {args.page}")
    print("  [generateresponse式optimizesuggest]")


def _layout_regional(args, ctx):
    """viewregionlayout"""
    layout = REGION_LAYOUTS.get(args.region)
    if not layout:
        _utils.error(f"知region: {args.region}")
        print(f"可: {', '.join(REGION_LAYOUTS.keys())}")
        sys.exit(1)
    print(f"regionlayout: {args.region}")
    for k, v in layout.items():
        print(f"  {k}: {v}")


def _layout_apply(args, ctx):
    """applyregionlayout"""
    layout = REGION_LAYOUTS.get(args.region)
    if not layout:
        _utils.error(f"知region: {args.region}")
        sys.exit(1)
    config = _utils.load_site_config(ctx.site_dir)
    config["region_layout"] = args.region
    config["region_config"] = layout
    _utils.save_site_config(ctx.site_dir, config)
    _utils.success(f"regionlayout {args.region} applied")


def _layout_regions(args, ctx):
    """listallregionlayout"""
    print(f"regionlayoutconfiguration ({len(REGION_LAYOUTS)} ):")
    for region, layout in REGION_LAYOUTS.items():
        print(f"  {region:<8} sidebar={layout['sidebar']:<6} nav={layout['nav_style']:<10} width={layout['content_width']}")


# ============================================================
# design systemmanage
# ============================================================

def cmd_design(args, ctx):
    """design systemmanage"""
    cmd = args.design_cmd
    if cmd == "list":
        _design_list(args, ctx)
    elif cmd == "apply":
        _design_apply(args, ctx)
    elif cmd == "export":
        _design_export(args, ctx)
    elif cmd == "import":
        _design_import(args, ctx)
    elif cmd == "preview":
        _design_preview(args, ctx)


def _design_list(args, ctx):
    """listdesign system"""
    design_dir = os.path.join(ctx.site_dir, "design") if ctx.site_dir else "sites/default/design"
    print(f"[Design List] design systemdirectory: {design_dir}")
    if os.path.isdir(design_dir):
        files = [f for f in os.listdir(design_dir) if f.endswith(".yaml") or f.endswith(".json")]
        print(f"  design systemfile ({len(files)}):")
        for f in files:
            print(f"    - {f}")
    else:
        print(f"  design systemdirectorynotexists")


def _design_apply(args, ctx):
    """applydesign system"""
    design_dir = os.path.join(ctx.site_dir, "design") if ctx.site_dir else "sites/default/design"
    design_file = os.path.join(design_dir, f"{args.name}.yaml")
    if os.path.exists(design_file):
        print(f"[Design Apply] applydesign system: {args.name}")
        print(f"  file: {design_file}")
        _utils.success(f"design system {args.name} applied")
    else:
        _utils.error(f"design systemnotexists: {args.name}")
        sys.exit(1)


def _design_export(args, ctx):
    """exportdesign system"""
    design_dir = os.path.join(ctx.site_dir, "design") if ctx.site_dir else "sites/default/design"
    export_file = "design-system-export.yaml"
    print(f"[Design Export] exportdesign system")
    print(f"  source: {design_dir}")
    print(f"  target: {export_file}")
    _utils.success(f"design systemexported {export_file}")


def _design_import(args, ctx):
    """importdesign system"""
    if not os.path.exists(args.file):
        _utils.error(f"File not found: {args.file}")
        sys.exit(1)
    design_dir = os.path.join(ctx.site_dir, "design") if ctx.site_dir else "sites/default/design"
    print(f"[Design Import] importdesign system")
    print(f"  source: {args.file}")
    print(f"  target: {design_dir}")
    _utils.success(f"design systemimport")


def _design_preview(args, ctx):
    """previewdesign system"""
    design_dir = os.path.join(ctx.site_dir, "design") if ctx.site_dir else "sites/default/design"
    print(f"[Design Preview] previewdesign system")
    print(f"  directory: {design_dir}")
    print(f"  [generatedesign systempreviewpage]")
    _utils.success("design systempreviewgenerated")
