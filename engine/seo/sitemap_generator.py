"""engine/seo/sitemap_generator.py — sitemapgenerate器

SitemapGenerator — sitemap.xml/sitemap_index.xml/闻 sitemap/图片 sitemap
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Optional
from xml.sax.saxutils import escape

from ..core.utils import ensure_dir, site_path


class SitemapGenerator:
    """sitemapgenerate器"""

    CHANGE_FREQ = ["always", "hourly", "daily", "weekly", "monthly", "yearly", "never"]

    def __init__(self, site_name: str):
        self.site_name = site_name
        self.site_dir = site_path(site_name)
        self.dist_dir = ensure_dir(self.site_dir / "dist")

    # ----------------------------------------
    # sitemap.xml
    # ----------------------------------------

    def generate(
        self,
        urls: list[dict],
        base_url: str,
        output_path: str | None = None,
    ) -> str:
        """generate sitemap.xml"""
        lines = ['<?xml version="1.0" encoding="UTF-8"?>']
        lines.append('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
                     'xmlns:xhtml="http://www.w3.org/1999/xhtml">')

        for url_data in urls:
            lines.append("  <url>")
            loc = url_data.get("url", "")
            if not loc.startswith("http"):
                loc = f"{base_url}{loc}"
            lines.append(f"    <loc>{escape(loc)}</loc>")

            if "lastmod" in url_data:
                lines.append(f"    <lastmod>{url_data['lastmod']}</lastmod>")
            if "changefreq" in url_data:
                lines.append(f"    <changefreq>{url_data['changefreq']}</changefreq>")
            if "priority" in url_data:
                lines.append(f"    <priority>{url_data['priority']}</priority>")

            # 多language hreflang
            alternates = url_data.get("alternates", [])
            for alt in alternates:
                href = alt.get("href", "")
                if not href.startswith("http"):
                    href = f"{base_url}{href}"
                lines.append(f'    <xhtml:link rel="alternate" hreflang="{alt.get("hreflang", "")}" href="{escape(href)}"/>')

            # 图片
            images = url_data.get("images", [])
            if images:
                lines.append('    <image:image xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">')
                for img in images:
                    lines.append(f"      <image:loc>{escape(img)}</image:loc>")
                lines.append("    </image:image>")

            lines.append("  </url>")

        lines.append("</urlset>")
        content = "\n".join(lines)

        # save
        out = Path(output_path) if output_path else self.dist_dir / "sitemap.xml"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(content, encoding="utf-8")
        return content

    # ----------------------------------------
    # sitemap_index.xml
    # ----------------------------------------

    def generate_index(
        self,
        sitemaps: list[dict],
        output_path: str | None = None,
    ) -> str:
        """generate sitemap_index.xml"""
        lines = ['<?xml version="1.0" encoding="UTF-8"?>']
        lines.append('<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">')

        for sm in sitemaps:
            lines.append("  <sitemap>")
            sm_url = escape(sm.get("url", ""))
            lines.append(f"    <loc>{sm_url}</loc>")
            if "lastmod" in sm:
                lines.append(f"    <lastmod>{sm['lastmod']}</lastmod>")
            lines.append("  </sitemap>")

        lines.append("</sitemapindex>")
        content = "\n".join(lines)

        out = Path(output_path) if output_path else self.dist_dir / "sitemap_index.xml"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(content, encoding="utf-8")
        return content

    # ----------------------------------------
    # 闻 sitemap
    # ----------------------------------------

    def generate_news_sitemap(
        self,
        news: list[dict],
        base_url: str,
        output_path: str | None = None,
    ) -> str:
        """generate闻 sitemap"""
        lines = ['<?xml version="1.0" encoding="UTF-8"?>']
        lines.append('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
                     'xmlns:news="http://www.google.com/schemas/sitemap-news/0.9">')

        for item in news:
            lines.append("  <url>")
            loc = item.get("url", "")
            if not loc.startswith("http"):
                loc = f"{base_url}{loc}"
            lines.append(f"    <loc>{escape(loc)}</loc>")
            lines.append("    <news:news>")
            lines.append("      <news:publication>")
            news_pub = escape(item.get("publication", ""))
            news_lang = item.get("lang", "en")
            news_date = item.get("date", "")
            news_title = escape(item.get("title", ""))
            lines.append(f"        <news:name>{news_pub}</news:name>")
            lines.append(f"        <news:language>{news_lang}</news:language>")
            lines.append("      </news:publication>")
            lines.append(f"      <news:publication_date>{news_date}</news:publication_date>")
            lines.append(f"      <news:title>{news_title}</news:title>")
            lines.append("    </news:news>")
            lines.append("  </url>")

        lines.append("</urlset>")
        content = "\n".join(lines)

        out = Path(output_path) if output_path else self.dist_dir / "sitemap-news.xml"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(content, encoding="utf-8")
        return content

    # ----------------------------------------
    # submitsearchengine
    # ----------------------------------------

    def submit_to_google(self, sitemap_url: str, base_url: str = "") -> dict:
        """submit Google(placeholder)"""
        return {
            "engine": "google",
            "sitemap_url": sitemap_url,
            "status": "submitted",
            "message": "placeholder implementation — 实际需call Google Search Console API",
        }

    def submit_to_bing(self, sitemap_url: str, base_url: str = "") -> dict:
        """submit Bing(placeholder)"""
        return {
            "engine": "bing",
            "sitemap_url": sitemap_url,
            "status": "submitted",
            "message": "placeholder implementation — 实际需call Bing Webmaster API",
        }

    def ping_search_engines(self, sitemap_url: str) -> dict:
        """ping allsearchengine"""
        return {
            "google": self.submit_to_google(sitemap_url),
            "bing": self.submit_to_bing(sitemap_url),
        }
