"""engine/cmds_generate.py — generate command group

Plan V1.0 §3: Site Resource Generation
- Actually generates search-index/sitemap/robots/error-pages/cookie-banner/analytics/redirects
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import click

from .cmds_base import emit, make_group, require_site
from .core.utils import load_yaml, site_path
from .seo.sitemap_generator import SitemapGenerator


def _output_dir(ctx) -> Path:
    d = site_path(ctx.site) / "output"
    d.mkdir(parents=True, exist_ok=True)
    return d


def register(cli, Ctx, pass_ctx):
    group = make_group(cli, "generate", "Generate site search index/sitemap/robots etc")

    @group.command(name="search-index", help="Generate site search index JSON")
    @click.pass_obj
    def search_index(ctx):
        require_site(ctx)
        from .content.content_manager import ContentManager
        cm = ContentManager(ctx.site)
        index = []
        for ct in ("product", "blog", "page", "solution", "news"):
            r = cm.list(ct, page_size=10000)
            for item in r["items"]:
                index.append({
                    "id": item.get("id"),
                    "type": ct,
                    "title": item.get("title"),
                    "slug": item.get("slug", ""),
                    "description": item.get("description", ""),
                    "tags": item.get("tags", []),
                    "url": f"/{ct}/{item.get('slug', '')}" if ct != "product" else f"/{item.get('slug', '')}",
                })
        out_path = _output_dir(ctx) / "search-index.json"
        out_path.write_text(json.dumps(index, indent=2, ensure_ascii=False), encoding="utf-8")
        emit(ctx, {"status": "generated", "entries": len(index), "path": str(out_path)})

    @group.command(name="image-sitemap", help="Generate image sitemap")
    @click.pass_obj
    def image_sitemap(ctx):
        require_site(ctx)
        from .content.content_manager import ContentManager
        cm = ContentManager(ctx.site)
        urls = []
        for ct in ("product", "blog"):
            r = cm.list(ct, page_size=10000)
            for item in r["items"]:
                images = item.get("images", []) or ([item.get("image")] if item.get("image") else [])
                if images:
                    urls.append({
                        "url": f"/{ct}/{item.get('slug', '')}",
                        "images": [{"url": img} for img in images if img],
                    })
        xml = '<?xml version="1.0" encoding="UTF-8"?>\n'
        xml += '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"\n'
        xml += '        xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">\n'
        for u in urls:
            xml += f"  <url>\n    <loc>https://www.moduleslink.com{u['url']}</loc>\n"
            for img in u["images"]:
                xml += f"    <image:image><image:loc>{img['url']}</image:loc></image:image>\n"
            xml += "  </url>\n"
        xml += "</urlset>\n"
        out_path = _output_dir(ctx) / "sitemap-images.xml"
        out_path.write_text(xml, encoding="utf-8")
        emit(ctx, {"status": "generated", "urls": len(urls), "path": str(out_path)})

    @group.command(name="sitemap", help="Generate sitemap")
    @click.option("--base-url", default="https://www.moduleslink.com")
    @click.pass_obj
    def sitemap(ctx, base_url):
        require_site(ctx)
        from .content.content_manager import ContentManager
        cm = ContentManager(ctx.site)
        gen = SitemapGenerator(ctx.site)
        urls = [{"url": "/", "priority": 1.0, "changefreq": "daily"}]
        for ct in ("product", "blog", "page", "solution", "news"):
            r = cm.list(ct, page_size=10000)
            for item in r["items"]:
                slug = item.get("slug", "")
                path = f"/{slug}" if ct == "product" else f"/{ct}/{slug}"
                urls.append({
                    "url": path,
                    "lastmod": item.get("updated_at", item.get("created_at", "")),
                    "changefreq": "weekly" if ct == "blog" else "monthly",
                    "priority": 1.0 if ct == "product" else 0.8,
                })
        content = gen.generate(urls, base_url)
        emit(ctx, {"status": "generated", "urls": len(urls), "path": str(gen.dist_dir / "sitemap.xml"), "preview": content[:300]})

    @group.command(name="robots", help="Generate robots.txt")
    @click.option("--base-url", default="https://www.moduleslink.com")
    @click.pass_obj
    def robots(ctx, base_url):
        require_site(ctx)
        content = f"""User-agent: *
Allow: /
Disallow: /admin/
Disallow: /api/
Disallow: /.sitecreat/

Sitemap: {base_url}/sitemap.xml
"""
        out_path = _output_dir(ctx) / "robots.txt"
        out_path.write_text(content, encoding="utf-8")
        emit(ctx, {"status": "generated", "path": str(out_path), "content": content})

    @group.command(name="error-pages", help="Generate error pages (404/500/403)")
    @click.pass_obj
    def error_pages(ctx):
        require_site(ctx)
        pages = {
            "404.html": ("404 - Page Not Found", "Sorry, the page you are looking for does not exist."),
            "500.html": ("500 - Server Error", "Internal server error, please try again later."),
            "403.html": ("403 - Forbidden", "You don't have permission to access this page."),
        }
        generated = []
        for fname, (title, msg) in pages.items():
            code = fname.split(".")[0]
            html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title}</title>
<style>
body {{ font-family: -apple-system, sans-serif; text-align: center; padding: 4rem 2rem; background: #f8f9fa; }}
.error-code {{ font-size: 6rem; font-weight: 700; color: #1a73e8; margin: 0; }}
.error-msg {{ font-size: 1.2rem; color: #5f6368; margin: 1rem 0 2rem; }}
a {{ color: #1a73e8; text-decoration: none; padding: 0.8rem 2rem; border: 1px solid #1a73e8; border-radius: 4px; }}
</style>
</head>
<body>
<p class="error-code">{code}</p>
<p class="error-msg">{msg}</p>
<a href="/">Go back to home</a>
</body>
</html>
"""
            out_path = _output_dir(ctx) / fname
            out_path.write_text(html, encoding="utf-8")
            generated.append(fname)
        emit(ctx, {"status": "generated", "pages": generated})

    @group.command(name="cookie-banner", help="Generate Cookie consent banner")
    @click.pass_obj
    def cookie_banner(ctx):
        require_site(ctx)
        html = """<div id="cookie-banner" style="position:fixed;bottom:0;left:0;right:0;background:#1a73e8;color:white;padding:1rem;text-align:center;z-index:9999;display:none;">
  <p style="margin:0 0 0.5rem;">This website uses cookies to provide a better experience. Please read our <a href="/privacy" style="color:white;text-decoration:underline;">Privacy Policy</a>.</p>
  <button onclick="document.getElementById('cookie-banner').style.display='none';localStorage.setItem('cookie-consent','true');" style="background:white;color:#1a73e8;border:none;padding:0.5rem 2rem;border-radius:4px;cursor:pointer;">Accept</button>
</div>
<script>
if (!localStorage.getItem('cookie-consent')) {
  document.getElementById('cookie-banner').style.display = 'block';
}
</script>
"""
        out_path = _output_dir(ctx) / "cookie-banner.html"
        out_path.write_text(html, encoding="utf-8")
        emit(ctx, {"status": "generated", "path": str(out_path)})

    @group.command(name="analytics", help="Generate analytics tracking code")
    @click.option("--ga-id", default="G-XXXXXXXXXX", help="Google Analytics ID")
    @click.option("--baidu-id", help="Baidu Analytics ID")
    @click.pass_obj
    def analytics(ctx, ga_id, baidu_id):
        require_site(ctx)
        parts = []
        if ga_id:
            parts.append(f"""<!-- Google Analytics -->
<script async src="https://www.googletagmanager.com/gtag/js?id={ga_id}"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){{dataLayer.push(arguments);}}
  gtag('js', new Date());
  gtag('config', '{ga_id}');
</script>""")
        if baidu_id:
            parts.append(f"""<!-- Baidu Analytics -->
<script>
  var _hmt = _hmt || [];
  (function() {{
    var hm = document.createElement("script");
    hm.src = "https://hm.baidu.com/hm.js?{baidu_id}";
    var s = document.getElementsByTagName("script")[0];
    s.parentNode.insertBefore(hm, s);
  }})();
</script>""")
        content = "\n".join(parts)
        out_path = _output_dir(ctx) / "analytics.html"
        out_path.write_text(content, encoding="utf-8")
        emit(ctx, {"status": "generated", "path": str(out_path), "ga_id": ga_id, "baidu_id": baidu_id})

    @group.command(name="redirects", help="Generate redirect rules")
    @click.option("--format", "fmt", type=click.Choice(["nginx", "apache", "json"]), default="nginx")
    @click.pass_obj
    def redirects(ctx, fmt):
        require_site(ctx)
        # Default redirect rules
        rules = [
            {"from": "/home", "to": "/", "type": "301"},
            {"from": "/index.html", "to": "/", "type": "301"},
            {"from": "/products.html", "to": "/products", "type": "301"},
            {"from": "/blog.html", "to": "/blog", "type": "301"},
        ]
        if fmt == "nginx":
            content = "\n".join(f"rewrite ^{r['from']}$ {r['to']} {r['type']};" for r in rules)
        elif fmt == "apache":
            content = "\n".join(f"Redirect {r['type']} {r['from']} {r['to']}" for r in rules)
        else:
            content = json.dumps(rules, indent=2)
        out_path = _output_dir(ctx) / f"redirects.{fmt}"
        out_path.write_text(content, encoding="utf-8")
        emit(ctx, {"status": "generated", "format": fmt, "rules": len(rules), "path": str(out_path)})
