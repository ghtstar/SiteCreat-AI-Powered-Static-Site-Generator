"""Promotion & Backlink commands: promo/distribute/backlink/leads(12)/revenue(10)/affiliate(7)/push-adapt(7)"""

import os
import sys
import json
import urllib.request
import re
from datetime import datetime

from . import _utils

HANDLERS = {}

# Distribution platforms
DISTRIBUTE_PLATFORMS = {
    "wordpress": {"name": "WordPress", "type": "cms", "needs_api": True},
    "medium": {"name": "Medium", "type": "blog", "needs_api": True},
    "linkedin": {"name": "LinkedIn", "type": "social", "needs_api": True},
    "twitter": {"name": "Twitter/X", "type": "social", "needs_api": True},
    "facebook": {"name": "Facebook", "type": "social", "needs_api": True},
    "telegram": {"name": "Telegram", "type": "messaging", "needs_api": True},
    "wechat": {"name": "WeChat Official", "type": "messaging", "needs_api": True},
    "weibo": {"name": "Weibo", "type": "social", "needs_api": True},
    "email": {"name": "Email", "type": "email", "needs_api": False},
    "rss": {"name": "RSS Feed", "type": "feed", "needs_api": False},
}

# Promotion material types
PROMO_TYPES = {
    "social-post": "Social media post",
    "email-template": "Email template",
    "ad-copy": "Ad copy",
    "landing-page": "Landing page copy",
    "press-release": "Press release",
    "whitepaper-excerpt": "Whitepaper excerpt",
    "infographic-text": "Infographic text",
    "video-script": "Video script",
}


def register(subparsers):
    # === promo ===
    p = subparsers.add_parser("promo", help="Promotion materials")
    sub = p.add_subparsers(dest="promo_cmd", metavar="<subcommand>")
    sub.add_parser("engine-start", help="Start promo engine")
    sp = sub.add_parser("generate", help="Generate promo materials")
    sp.add_argument("--type", default="all", help="Material type")
    HANDLERS["promo"] = cmd_promo

    # === distribute ===
    p = subparsers.add_parser("distribute", help="Multi-platform content distribution")
    sub = p.add_subparsers(dest="distribute_cmd", metavar="<subcommand>")
    sub.add_parser("platforms", help="List supported platforms")
    sp = sub.add_parser("publish", help="Publish content")
    sp.add_argument("--title", required=True)
    sp.add_argument("--content", help="Content file path")
    sp.add_argument("--platforms", default="rss,email", help="Target platforms (comma separated)")
    HANDLERS["distribute"] = cmd_distribute

    # === backlink ===
    p = subparsers.add_parser("backlink", help="Backlink building & management")
    sub = p.add_subparsers(dest="backlink_cmd", metavar="<subcommand>")
    sub.add_parser("campaigns", help="List all outreach campaigns")
    sp = sub.add_parser("email", help="Generate outreach email")
    sp.add_argument("--target-site", default="https://www.moduleslink.com", dest="target_site")
    sp.add_argument("--template", default="guest_post")
    sp = sub.add_parser("extract-emails", help="Extract emails")
    sp.add_argument("--url", required=True)
    sub.add_parser("monitor", help="Monitor backlink status")
    sub.add_parser("toxic", help="Detect toxic backlinks")
    sp = sub.add_parser("outreach", help="Create outreach campaign")
    sp.add_argument("--target-sites", default="https://www.moduleslink.com", dest="target_sites")
    sp.add_argument("--name", default="Guest Post Campaign")
    sp.add_argument("--template", default="guest_post")
    sp.add_argument("--no-crawl", action="store_true", dest="no_crawl")
    sp.add_argument("--report-only", action="store_true", dest="report_only")
    HANDLERS["backlink"] = cmd_backlink

    # === leads ===
    p = subparsers.add_parser("leads", help="Lead management")
    sub = p.add_subparsers(dest="leads_cmd", metavar="<subcommand>")
    sp = sub.add_parser("list", help="Lead list")
    sp.add_argument("--status", help="Status filter")
    sp.add_argument("--score-min", type=int, dest="score_min")
    sp = sub.add_parser("show", help="Lead details")
    sp.add_argument("--id", required=True)
    sp = sub.add_parser("score", help="AI lead scoring")
    sp.add_argument("--id", required=True)
    sp = sub.add_parser("assign", help="Assign lead")
    sp.add_argument("--id", required=True)
    sp.add_argument("--to", required=True)
    sp = sub.add_parser("followup", help="Start follow-up sequence")
    sp.add_argument("--id", required=True)
    sp = sub.add_parser("nurture", help="Start nurture sequence")
    sp.add_argument("--id", required=True)
    sp = sub.add_parser("stats", help="Lead stats")
    sp.add_argument("--period", default="30d")
    sp = sub.add_parser("funnel", help="Conversion funnel")
    sp = sub.add_parser("export", help="Export")
    sp.add_argument("--format", default="json")
    sp = sub.add_parser("import", help="Import")
    sp.add_argument("--file", required=True)
    sp = sub.add_parser("crm-sync", help="CRM sync")
    sp.add_argument("--platform", default="hubspot")
    sp = sub.add_parser("auto-reply", help="Auto-reply config")
    sp.add_argument("--config", help="Config file")
    HANDLERS["leads"] = cmd_leads

    # === revenue ===
    p = subparsers.add_parser("revenue", help="Revenue analysis")
    sub = p.add_subparsers(dest="revenue_cmd", metavar="<subcommand>")
    sub.add_parser("dashboard", help="Revenue overview")
    sp = sub.add_parser("roi", help="ROI analysis")
    sp.add_argument("--period", default="30d")
    sp.add_argument("--by-channel", action="store_true", dest="by_channel")
    sp = sub.add_parser("cac", help="Customer acquisition cost")
    sp.add_argument("--period", default="30d")
    sp = sub.add_parser("ltv", help="Customer lifetime value")
    sp.add_argument("--period", default="30d")
    sp = sub.add_parser("channels", help="Channel performance")
    sp.add_argument("--period", default="30d")
    sp = sub.add_parser("funnel", help="Conversion funnel")
    sp.add_argument("--from", required=True, dest="from_stage")
    sp.add_argument("--to", required=True, dest="to_stage")
    sp = sub.add_parser("optimize", help="AI optimization suggestions")
    sp.add_argument("--auto-apply-safe", action="store_true", dest="auto_apply_safe")
    sp = sub.add_parser("report", help="Revenue report")
    sp.add_argument("--period", default="30d")
    sp.add_argument("--format", default="text")
    sp = sub.add_parser("attribution", help="Attribution analysis")
    sp.add_argument("--model", default="last-touch")
    sp = sub.add_parser("forecast", help="Revenue forecast")
    sp.add_argument("--period", default="30d")
    HANDLERS["revenue"] = cmd_revenue

    # === affiliate ===
    p = subparsers.add_parser("affiliate", help="Affiliate marketing")
    sub = p.add_subparsers(dest="affiliate_cmd", metavar="<subcommand>")
    sp = sub.add_parser("partner-add", help="Add partner")
    sp.add_argument("--name", required=True)
    sp.add_argument("--type", required=True)
    sp = sub.add_parser("partner-list", help="Partner list")
    sp.add_argument("--type")
    sp = sub.add_parser("partner-link", help="Generate referral link")
    sp.add_argument("--id", required=True)
    sp = sub.add_parser("commission-calculate", help="Calculate commission")
    sp.add_argument("--period", default="30d")
    sp = sub.add_parser("commission-report", help="Commission report")
    sp.add_argument("--partner", required=True)
    sp = sub.add_parser("payout", help="Commission payout")
    sp.add_argument("--partner", required=True)
    sp.add_argument("--amount", type=float, required=True)
    sp = sub.add_parser("kol-campaign", help="KOL campaign")
    sp.add_argument("--kol-id", required=True, dest="kol_id")
    sp.add_argument("--product", required=True)
    sub.add_parser("dashboard", help="Affiliate performance dashboard")
    HANDLERS["affiliate"] = cmd_affiliate

    # === push-adapt ===
    p = subparsers.add_parser("push-adapt", help="Push adaptation")
    sub = p.add_subparsers(dest="push_adapt_cmd", metavar="<subcommand>")
    sp = sub.add_parser("analyze", help="Analyze platform profile")
    sp.add_argument("--platform")
    sp.add_argument("--all", action="store_true")
    sp = sub.add_parser("match", help="Content-platform matching")
    sp.add_argument("--content", required=True)
    sp.add_argument("--platform", required=True)
    sp = sub.add_parser("generate", help="Generate platform-adapted version")
    sp.add_argument("--content", required=True)
    sp.add_argument("--platform")
    sp.add_argument("--all", action="store_true")
    sp = sub.add_parser("score", help="Credibility scoring")
    sp.add_argument("--content", required=True)
    sp.add_argument("--fix", action="store_true")
    sp = sub.add_parser("schedule", help="Smart scheduling")
    sp.add_argument("--content", required=True)
    sp.add_argument("--platform")
    sp.add_argument("--auto", action="store_true")
    sp = sub.add_parser("track", help="Track performance")
    sp.add_argument("--campaign", required=True)
    sp = sub.add_parser("optimize", help="Optimize strategy")
    sp.add_argument("--platform", required=True)
    sp = sub.add_parser("report", help="Performance report")
    sp.add_argument("--period", default="30d")
    HANDLERS["push-adapt"] = cmd_push_adapt


# ============================================================
# Data storage helpers
# ============================================================

def _data_dir(ctx, subdir):
    d = os.path.join(ctx.site_dir, "data", subdir)
    _utils.ensure_dir(d)
    return d


def _load_data(ctx, subdir, filename, default=None):
    fp = os.path.join(_data_dir(ctx, subdir), filename)
    if os.path.exists(fp):
        with open(fp) as f:
            return json.load(f)
    return default if default is not None else []


def _save_data(ctx, subdir, filename, data):
    fp = os.path.join(_data_dir(ctx, subdir), filename)
    _utils.write_file(fp, json.dumps(data, indent=2, ensure_ascii=False, default=str))


# ============================================================
# promo
# ============================================================

def cmd_promo(args, ctx):
    if args.promo_cmd == "engine-start":
        print("[Promo Engine] Starting promo engine:")
        print("  - Material generator: Ready")
        print("  - Distribution scheduler: Ready")
        print("  - Performance tracker: Ready")
        print("  Use 'daemon start' for background operation")
    elif args.promo_cmd == "generate":
        _promo_generate(args, ctx)


def _promo_generate(args, ctx):
    types = [args.type] if args.type != "all" else list(PROMO_TYPES.keys())
    print(f"[Promo Generate] Generating {len(types)} types of promo materials:")
    contents = _utils.load_content_files(ctx.site_dir)
    if not contents:
        print("  No site content available, cannot generate materials")
        return
    materials = []
    for ptype in types:
        print(f"\n  {ptype} ({PROMO_TYPES[ptype]}):")
        for content in contents[:3]:
            title = content.get("title", "")
            material = {
                "type": ptype, "source_id": content.get("id"),
                "title": title, "generated": _utils.now_iso(),
                "content": _gen_promo_text(ptype, content),
            }
            materials.append(material)
            print(f"    ✓ {title[:40]}")
    _save_data(ctx, "promo", "materials.json", materials)
    _utils.success(f"Generated {len(materials)} materials → data/promo/materials.json")


def _gen_promo_text(ptype, content):
    title = content.get("title", "")
    desc = content.get("description", "")
    if ptype == "social-post":
        return f"🚀 {title}\n\n{desc}\n\nLearn more → [link]"
    elif ptype == "email-template":
        return f"Subject: {title}\n\nHi [Name],\n\n{desc}\n\nBest regards"
    elif ptype == "ad-copy":
        return f"Headline: {title}\nDescription: {desc[:80]}"
    elif ptype == "press-release":
        return f"FOR IMMEDIATE RELEASE\n\n{title}\n\n{desc}"
    return f"[{ptype}] {title}: {desc}"


# ============================================================
# distribute
# ============================================================

def cmd_distribute(args, ctx):
    if args.distribute_cmd == "platforms":
        print(f"[Distribute Platforms] Supported platforms ({len(DISTRIBUTE_PLATFORMS)}):")
        for pid, p in DISTRIBUTE_PLATFORMS.items():
            api = "API req" if p["needs_api"] else "Local"
            print(f"  {pid:<12} {p['name']:<20} [{p['type']:<10}] {api}")
    elif args.distribute_cmd == "publish":
        _distribute_publish(args, ctx)


def _distribute_publish(args, ctx):
    platforms = [p.strip() for p in args.platforms.split(",")]
    content_text = ""
    if args.content and os.path.exists(args.content):
        with open(args.content, "r", encoding="utf-8") as f:
            content_text = f.read()
    else:
        content_text = f"Title: {args.title}"

    print(f"[Distribute Publish] Distributing content:")
    print(f"  Title: {args.title}")
    print(f"  Platforms: {', '.join(platforms)}")

    for pid in platforms:
        p = DISTRIBUTE_PLATFORMS.get(pid)
        if not p:
            _utils.warn(f"Unknown platform: {pid}")
            continue

        if pid == "rss":
            # Generate RSS
            rss_dir = _utils.get_output_dir(ctx.site_dir)
            rss = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel>
<title>{args.title}</title>
<description>{content_text[:200]}</description>
<link>https://www.moduleslink.com</link>
<generator>ModulesLink</generator>
<item><title>{args.title}</title><description>{content_text[:200]}</description></item>
</channel></rss>"""
            _utils.write_file(os.path.join(rss_dir, "feed.xml"), rss)
            print(f"  ✓ {p['name']}: RSS generated → output/feed.xml")
        elif pid == "email":
            email_dir = _data_dir(ctx, "distribute")
            email = f"To: [subscribers]\nSubject: {args.title}\n\n{content_text}"
            _utils.write_file(os.path.join(email_dir, f"email-{_utils.slugify(args.title)}.txt"), email)
            print(f"  ✓ {p['name']}: Email generated → data/distribute/")
        else:
            print(f"  ⚠ {p['name']}: API key configuration required")
            print(f"    [Available after configuring {pid} API]")


# ============================================================
# backlink
# ============================================================

def cmd_backlink(args, ctx):
    cmd = args.backlink_cmd
    handlers = {
        "campaigns": _bl_campaigns, "email": _bl_email,
        "extract-emails": _bl_extract, "monitor": _bl_monitor,
        "toxic": _bl_toxic, "outreach": _bl_outreach,
    }
    handler = handlers.get(cmd)
    if handler:
        handler(args, ctx)


def _bl_campaigns(args, ctx):
    campaigns = _load_data(ctx, "backlink", "campaigns.json", [])
    print(f"[Backlink Campaigns] Outreach campaigns ({len(campaigns)}):")
    for c in campaigns:
        print(f"  {c.get('name',''):<30} {c.get('status','')} targets={len(c.get('targets',[]))}")


def _bl_email(args, ctx):
    """Generate outreach email"""
    templates = {
        "guest_post": f"""Subject: Guest Post Opportunity - {args.target_site}

Hi [Name],

I hope this email finds you well. I've been following {args.target_site} and really enjoyed your recent content.

I'd love to contribute a guest post to your site. I have several topic ideas that would resonate with your audience:

1. [Topic 1]
2. [Topic 2]

Please let me know if this interests you.

Best regards,
[Your Name]""",
        "link_exchange": f"""Subject: Link Exchange Proposal

Hi [Name],

I noticed your site {args.target_site} and think there's synergy between our content.

Would you be open to a link exchange? I can link to your [page] from my [page], and vice versa.

Best,
[Your Name]""",
    }
    email = templates.get(args.template, templates["guest_post"])
    print(f"[Backlink Email] Template: {args.template}")
    print(f"  Target: {args.target_site}")
    print()
    print(email)


def _bl_extract(args, ctx):
    """Extract emails"""
    url = args.url
    print(f"[Backlink Extract Emails] Extracting emails from {url}:")
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 SiteCreat"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            html = resp.read().decode("utf-8", errors="ignore")
        emails = list(set(re.findall(r'[\w.+-]+@[\w-]+\.[\w.-]+', html)))
        emails = [e for e in emails if not e.endswith((".png", ".jpg", ".gif"))]
        print(f"  Found {len(emails)} emails:")
        for e in emails[:20]:
            print(f"    - {e}")
        if emails:
            _save_data(ctx, "backlink", "emails.json", {"url": url, "emails": emails})
    except Exception as e:
        _utils.error(f"Fetch failed: {e}")


def _bl_monitor(args, ctx):
    """Monitor backlink status"""
    backlinks = _load_data(ctx, "backlink", "backlinks.json", [])
    print(f"[Backlink Monitor] Monitoring {len(backlinks)} backlinks:")
    if not backlinks:
        print("  No backlink records. Use 'backlink outreach' to create campaigns")
        return
    for bl in backlinks:
        status = bl.get("status", "unknown")
        print(f"  {bl.get('url',''):<50} {status}")


def _bl_toxic(args, ctx):
    """Detect toxic backlinks"""
    backlinks = _load_data(ctx, "backlink", "backlinks.json", [])
    print(f"[Backlink Toxic] Detecting toxic backlinks ({len(backlinks)}):")
    toxic_indicators = ["spam", "pharma", "casino", "adult", "low-quality"]
    toxic_count = 0
    for bl in backlinks:
        url = bl.get("url", "").lower()
        is_toxic = any(ind in url for ind in toxic_indicators)
        if is_toxic:
            toxic_count += 1
            print(f"  ✗ {bl.get('url')} [suspicious]")
    print(f"\nToxic backlinks: {toxic_count}")


def _bl_outreach(args, ctx):
    """Create outreach campaign"""
    targets = [t.strip() for t in args.target_sites.split(",")]
    campaign = {
        "name": args.name,
        "template": args.template,
        "targets": targets,
        "status": "active",
        "created": _utils.now_iso(),
        "no_crawl": args.no_crawl,
    }
    campaigns = _load_data(ctx, "backlink", "campaigns.json", [])
    campaigns.append(campaign)
    _save_data(ctx, "backlink", "campaigns.json", campaigns)

    print(f"[Backlink Outreach] Campaign created: {args.name}")
    print(f"  Target sites: {len(targets)}")
    for t in targets:
        print(f"    - {t}")
    if args.report_only:
        print("  [Report only mode]")
    if args.no_crawl:
        print("  [Skip crawling]")


# ============================================================
# leads — Lead management (12 subcommands)
# ============================================================

def cmd_leads(args, ctx):
    cmd = args.leads_cmd
    handlers = {
        "list": _leads_list, "show": _leads_show, "score": _leads_score,
        "assign": _leads_assign, "followup": _leads_followup, "nurture": _leads_nurture,
        "stats": _leads_stats, "funnel": _leads_funnel, "export": _leads_export,
        "import": _leads_import, "crm-sync": _leads_crm_sync, "auto-reply": _leads_auto_reply,
    }
    handler = handlers.get(cmd)
    if handler:
        handler(args, ctx)


def _leads_list(args, ctx):
    leads = _load_data(ctx, "leads", "leads.json", [])
    if args.status:
        leads = [l for l in leads if l.get("status") == args.status]
    if args.score_min:
        leads = [l for l in leads if l.get("score", 0) >= args.score_min]
    print(f"[Leads List] Lead list ({len(leads)}):")
    for l in leads:
        print(f"  [{l.get('id','')[:8]}] {l.get('name',''):<20} {l.get('status',''):<12} score={l.get('score','-')}")


def _leads_show(args, ctx):
    leads = _load_data(ctx, "leads", "leads.json", [])
    lead = next((l for l in leads if l.get("id") == args.id), None)
    if not lead:
        _utils.error(f"Lead not found: {args.id}")
        sys.exit(1)
    print(f"[Leads Show] Lead details:")
    for k, v in lead.items():
        print(f"  {k}: {v}")


def _leads_score(args, ctx):
    leads = _load_data(ctx, "leads", "leads.json", [])
    lead = next((l for l in leads if l.get("id") == args.id), None)
    if not lead:
        _utils.error(f"Lead not found: {args.id}")
        sys.exit(1)
    # Simple scoring
    score = 50
    if lead.get("company"): score += 15
    if lead.get("budget"): score += 20
    if lead.get("timeline"): score += 10
    if "@" in lead.get("email", ""): score += 5
    lead["score"] = min(score, 100)
    _save_data(ctx, "leads", "leads.json", leads)
    print(f"[Leads Score] {args.id}: {lead['score']}/100")


def _leads_assign(args, ctx):
    leads = _load_data(ctx, "leads", "leads.json", [])
    lead = next((l for l in leads if l.get("id") == args.id), None)
    if lead:
        lead["assigned_to"] = args.to
        _save_data(ctx, "leads", "leads.json", leads)
        _utils.success(f"Lead {args.id} assigned to {args.to}")


def _leads_followup(args, ctx):
    print(f"[Leads Followup] Starting follow-up sequence: {args.id}")
    print("  Sequence: Day 1 → Day 3 → Day 7 → Day 14")


def _leads_nurture(args, ctx):
    print(f"[Leads Nurture] Starting nurture sequence: {args.id}")
    print("  Content: Industry insights → Case studies → Product intro → Lead conversion")


def _leads_stats(args, ctx):
    leads = _load_data(ctx, "leads", "leads.json", [])
    print(f"[Leads Stats] Statistics (period: {args.period}):")
    print(f"  Total leads: {len(leads)}")
    by_status = {}
    for l in leads:
        s = l.get("status", "new")
        by_status[s] = by_status.get(s, 0) + 1
    for s, c in by_status.items():
        print(f"  {s}: {c}")


def _leads_funnel(args, ctx):
    leads = _load_data(ctx, "leads", "leads.json", [])
    stages = ["new", "contacted", "qualified", "proposal", "won", "lost"]
    print("[Leads Funnel] Conversion funnel:")
    for stage in stages:
        count = len([l for l in leads if l.get("status") == stage])
        print(f"  {stage:<15} {count}")


def _leads_export(args, ctx):
    leads = _load_data(ctx, "leads", "leads.json", [])
    export_dir = _data_dir(ctx, "leads")
    if args.format == "json":
        _utils.write_file(os.path.join(export_dir, "leads-export.json"),
                          json.dumps(leads, indent=2, ensure_ascii=False, default=str))
    elif args.format == "csv":
        import csv
        with open(os.path.join(export_dir, "leads-export.csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["id", "name", "email", "status", "score"])
            for l in leads:
                w.writerow([l.get("id"), l.get("name"), l.get("email"), l.get("status"), l.get("score")])
    _utils.success(f"Exported {len(leads)} leads → data/leads/")


def _leads_import(args, ctx):
    if not os.path.exists(args.file):
        _utils.error(f"File not found: {args.file}")
        sys.exit(1)
    with open(args.file) as f:
        if args.file.endswith(".json"):
            new_leads = json.load(f)
        else:
            new_leads = []
    leads = _load_data(ctx, "leads", "leads.json", [])
    leads.extend(new_leads)
    _save_data(ctx, "leads", "leads.json", leads)
    _utils.success(f"Imported {len(new_leads)} leads")


def _leads_crm_sync(args, ctx):
    print(f"[Leads CRM Sync] Platform: {args.platform}")
    print("  [Requires CRM API credential configuration]")


def _leads_auto_reply(args, ctx):
    print("[Leads Auto Reply] Auto-reply configuration:")
    if args.config:
        print(f"  Config file: {args.config}")
    print("  Rule: Auto-reply confirmation email within 1 minute of receiving lead")


# ============================================================
# revenue — Revenue analysis (10 subcommands)
# ============================================================

def cmd_revenue(args, ctx):
    cmd = args.revenue_cmd
    handlers = {
        "dashboard": _rev_dashboard, "roi": _rev_roi, "cac": _rev_cac,
        "ltv": _rev_ltv, "channels": _rev_channels, "funnel": _rev_funnel,
        "optimize": _rev_optimize, "report": _rev_report,
        "attribution": _rev_attribution, "forecast": _rev_forecast,
    }
    handler = handlers.get(cmd)
    if handler:
        handler(args, ctx)


def _rev_dashboard(args, ctx):
    print("[Revenue Dashboard] Revenue overview:")
    print("  This month's revenue: $0 (requires lead/order data)")
    print("  Lead count: (see leads stats)")
    print("  Conversion rate: (requires funnel data)")
    print("  [Full dashboard requires business data collection]")


def _rev_roi(args, ctx):
    print(f"[Revenue ROI] ROI analysis (period: {args.period}):")
    if args.by_channel:
        print("  Breakdown by channel:")
        for pid in DISTRIBUTE_PLATFORMS:
            print(f"    {pid}: ROI = (requires data)")


def _rev_cac(args, ctx):
    print(f"[Revenue CAC] Customer acquisition cost (period: {args.period}):")
    print("  CAC = Marketing spend / New customers")
    print("  [Requires marketing spend data]")


def _rev_ltv(args, ctx):
    print(f"[Revenue LTV] Customer lifetime value (period: {args.period}):")
    print("  LTV = Average order value × Purchase frequency × Customer lifespan")


def _rev_channels(args, ctx):
    print(f"[Revenue Channels] Channel performance (period: {args.period}):")
    for pid in DISTRIBUTE_PLATFORMS:
        print(f"  {pid:<12} [requires tracking data]")


def _rev_funnel(args, ctx):
    print(f"[Revenue Funnel] {args.from_stage} → {args.to_stage}")
    print("  [需要漏斗转化data]")


def _rev_optimize(args, ctx):
    print("[Revenue Optimize] AI optimization suggestions:")
    print("  1. Increase budget for high-conversion channels")
    print("  2. Optimize low-conversion funnel stages")
    print("  3. A/B test landing pages")
    if args.auto_apply_safe:
        print("  [Auto-apply safe optimizations]")


def _rev_report(args, ctx):
    print(f"[Revenue Report] Revenue report (period: {args.period}, format: {args.format})")
    print("  [Generating PDF/HTML report requires data]")


def _rev_attribution(args, ctx):
    print(f"[Revenue Attribution] Attribution model: {args.model}")
    print("  Models: last-touch / first-touch / linear / time-decay")


def _rev_forecast(args, ctx):
    print(f"[Revenue Forecast] Revenue forecast (period: {args.period})")
    print("  [Requires historical data for forecasting]")


# ============================================================
# affiliate — Affiliate marketing (7 subcommands)
# ============================================================

def cmd_affiliate(args, ctx):
    cmd = args.affiliate_cmd
    handlers = {
        "partner-add": _aff_partner_add, "partner-list": _aff_partner_list,
        "partner-link": _aff_partner_link, "commission-calculate": _aff_commission_calc,
        "commission-report": _aff_commission_report, "payout": _aff_payout,
        "kol-campaign": _aff_kol, "dashboard": _aff_dashboard,
    }
    handler = handlers.get(cmd)
    if handler:
        handler(args, ctx)


def _aff_partner_add(args, ctx):
    partners = _load_data(ctx, "affiliate", "partners.json", [])
    partner = {
        "id": _utils.slugify(args.name),
        "name": args.name, "type": args.type,
        "status": "active", "joined": _utils.now_iso(),
    }
    partners.append(partner)
    _save_data(ctx, "affiliate", "partners.json", partners)
    _utils.success(f"Partner added: {args.name} ({args.type})")


def _aff_partner_list(args, ctx):
    partners = _load_data(ctx, "affiliate", "partners.json", [])
    if args.type:
        partners = [p for p in partners if p.get("type") == args.type]
    print(f"[Affiliate Partners] Partners ({len(partners)}):")
    for p in partners:
        print(f"  [{p['id'][:10]}] {p['name']:<25} {p['type']:<15} {p['status']}")


def _aff_partner_link(args, ctx):
    config = _utils.load_site_config(ctx.site_dir)
    site_url = config.get("site_url", "https://www.moduleslink.com")
    link = f"{site_url}/?ref={args.id}"
    print(f"[Affiliate Link] Referral link:")
    print(f"  {link}")


def _aff_commission_calc(args, ctx):
    print(f"[Affiliate Commission] Calculate commission (period: {args.period}):")
    print("  [Requires order data to calculate commission]")


def _aff_commission_report(args, ctx):
    print(f"[Affiliate Commission Report] Partner: {args.partner}")
    print("  [Requires order data to generate report]")


def _aff_payout(args, ctx):
    print(f"[Affiliate Payout] Payout:")
    print(f"  Partner: {args.partner}")
    print(f"  Amount: ${args.amount}")
    print("  [Payout record saved (requires payment gateway)]")


def _aff_kol(args, ctx):
    print(f"[Affiliate KOL Campaign]")
    print(f"  KOL ID: {args.kol_id}")
    print(f"  Product: {args.product}")
    print("  [Create KOL campaign]")


def _aff_dashboard(args, ctx):
    print("[Affiliate Dashboard] Affiliate performance dashboard:")
    partners = _load_data(ctx, "affiliate", "partners.json", [])
    print(f"  Partners: {len(partners)}")
    print("  [Full dashboard requires order/click data]")


# ============================================================
# push-adapt — Push adaptation (7 subcommands)
# ============================================================

def cmd_push_adapt(args, ctx):
    cmd = args.push_adapt_cmd
    handlers = {
        "analyze": _pa_analyze, "match": _pa_match, "generate": _pa_generate,
        "score": _pa_score, "schedule": _pa_schedule, "track": _pa_track,
        "optimize": _pa_optimize, "report": _pa_report,
    }
    handler = handlers.get(cmd)
    if handler:
        handler(args, ctx)


def _pa_analyze(args, ctx):
    platforms = [args.platform] if args.platform else list(DISTRIBUTE_PLATFORMS.keys())
    if args.all:
        platforms = list(DISTRIBUTE_PLATFORMS.keys())
    print(f"[Push-Adapt Analyze] Platform profiles ({len(platforms)}):")
    for pid in platforms:
        p = DISTRIBUTE_PLATFORMS.get(pid, {})
        print(f"  {pid}: {p.get('name', '')} [{p.get('type', '')}]")


def _pa_match(args, ctx):
    print(f"[Push-Adapt Match] Content-platform matching:")
    print(f"  Content: {args.content}")
    print(f"  Platform: {args.platform}")
    print(f"  Match score: [requires AI analysis]")


def _pa_generate(args, ctx):
    platforms = [args.platform] if args.platform else list(DISTRIBUTE_PLATFORMS.keys())
    if args.all:
        platforms = list(DISTRIBUTE_PLATFORMS.keys())
    print(f"[Push-Adapt Generate] Generate adapted versions:")
    for pid in platforms:
        print(f"  ✓ {pid} version generated [requires AI generation]")


def _pa_score(args, ctx):
    print(f"[Push-Adapt Score] Credibility scoring:")
    print(f"  Content: {args.content[:50]}")
    print(f"  Score: [requires AI evaluation]")
    if args.fix:
        print("  [Auto-fix]")


def _pa_schedule(args, ctx):
    print(f"[Push-Adapt Schedule] Smart scheduling:")
    print(f"  Content: {args.content}")
    if args.platform:
        print(f"  Platform: {args.platform}")
    if args.auto:
        print("  Auto-schedule: Push during peak hours")


def _pa_track(args, ctx):
    print(f"[Push-Adapt Track] Track campaign: {args.campaign}")
    print("  [Requires tracking pixel/UTM parameters]")


def _pa_optimize(args, ctx):
    print(f"[Push-Adapt Optimize] Optimization strategy: {args.platform}")
    print("  [Optimized based on historical data]")


def _pa_report(args, ctx):
    print(f"[Push-Adapt Report] Performance report (period: {args.period})")
    print("  [Generating report requires push history data]")
