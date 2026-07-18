"""engine/seo/seo_engine.py — SEO engine核心

SEOEngine — 元data/OG/Twitter Card/structureddata/Robots.txt
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from ..core.utils import dump_yaml, ensure_dir, load_yaml, site_path


class SEOEngine:
    """SEO engine"""

    def __init__(self, site_name: str):
        self.site_name = site_name
        self.site_dir = site_path(site_name)
        self.config = load_yaml(self.site_dir / "config" / "seo.yaml") or {}
        self.base_url = self.config.get("base_url", "")

    # ----------------------------------------
    # 元datagenerate
    # ----------------------------------------

    def generate_meta(
        self,
        title: str,
        description: str,
        url: str,
        og_type: str = "website",
        image: str | None = None,
        lang: str = "en",
    ) -> dict:
        """generate完整元data"""
        full_url = f"{self.base_url}{url}" if self.base_url else url

        meta = {
            "title": title,
            "description": description,
            "canonical": full_url,
            "og": {
                "title": title,
                "description": description,
                "url": full_url,
                "type": og_type,
                "site_name": self.config.get("site_name", ""),
                "image": image or self.config.get("default_og_image", ""),
            },
            "twitter": {
                "card": "summary_large_image" if image else "summary",
                "title": title,
                "description": description,
                "image": image or "",
            },
            "lang": lang,
        }
        return meta

    def generate_meta_html(self, meta: dict) -> str:
        """generate HTML meta 标签"""
        tags = []
        tags.append(f'<title>{meta["title"]}</title>')
        tags.append(f'<meta name="description" content="{meta["description"]}">')
        tags.append(f'<link rel="canonical" href="{meta["canonical"]}">')

        for key, value in meta.get("og", {}).items():
            tags.append(f'<meta property="og:{key}" content="{value}">')

        for key, value in meta.get("twitter", {}).items():
            tags.append(f'<meta name="twitter:{key}" content="{value}">')

        tags.append(f'<html lang="{meta.get("lang", "en")}">')
        return "\n".join(tags)

    # ----------------------------------------
    # Robots.txt
    # ----------------------------------------

    def generate_robots_txt(
        self,
        allow: list[str] | None = None,
        disallow: list[str] | None = None,
        sitemap_url: str | None = None,
    ) -> str:
        """generate robots.txt"""
        lines = ["User-agent: *"]
        for path in (allow or ["/"]):
            lines.append(f"Allow: {path}")
        for path in (disallow or []):
            lines.append(f"Disallow: {path}")
        if sitemap_url:
            lines.append(f"\nSitemap: {sitemap_url}")
        return "\n".join(lines) + "\n"

    # ----------------------------------------
    # audit
    # ----------------------------------------

    def audit(self) -> dict:
        """SEO audit"""
        issues = []
        score = 100

        # checkconfiguration
        if not self.base_url:
            issues.append({"severity": "high", "issue": "Missing base_url configuration"})
            score -= 20
        if not self.config.get("site_name"):
            issues.append({"severity": "medium", "issue": "Missing site_name"})
            score -= 10

        # check sitemap
        sitemap_path = self.site_dir / "dist" / "sitemap.xml"
        if not sitemap_path.exists():
            issues.append({"severity": "high", "issue": "Missing sitemap.xml"})
            score -= 15

        # check robots.txt
        robots_path = self.site_dir / "dist" / "robots.txt"
        if not robots_path.exists():
            issues.append({"severity": "medium", "issue": "Missing robots.txt"})
            score -= 10

        # check OG configuration
        if not self.config.get("default_og_image"):
            issues.append({"severity": "low", "issue": "Missing default OG image"})
            score -= 5

        return {
            "site": self.site_name,
            "score": max(0, score),
            "issues": issues,
            "timestamp": datetime.now().isoformat(timespec="seconds"),
        }

    # ----------------------------------------
    # keywordsanalyze
    # ----------------------------------------

    def analyze_keywords(self, content: str, target_keywords: list[str] | None = None) -> dict:
        """analyzekeywords密度"""
        words = content.lower().split()
        total = len(words)
        if total == 0:
            return {"total_words": 0, "keywords": []}

        freq = {}
        for word in words:
            word = word.strip(".,!?;:\"'()[]{}")
            if len(word) < 3:
                continue
            freq[word] = freq.get(word, 0) + 1

        # sort
        sorted_kw = sorted(freq.items(), key=lambda x: -x[1])[:20]

        keywords = []
        for word, count in sorted_kw:
            density = (count / total) * 100
            keywords.append({
                "keyword": word,
                "count": count,
                "density": round(density, 2),
                "is_target": word in (target_keywords or []),
            })

        return {
            "total_words": total,
            "keywords": keywords,
            "target_coverage": sum(1 for k in keywords if k["is_target"]),
        }

    # ----------------------------------------
    # 内部链接suggest
    # ----------------------------------------

    def suggest_internal_links(
        self,
        content: str,
        all_pages: list[dict],
        max_suggestions: int = 5,
    ) -> list:
        """suggest内部链接"""
        suggestions = []
        content_lower = content.lower()

        for page in all_pages:
            title = page.get("title", "").lower()
            keywords = page.get("keywords", [])

            # checktitlekeywordscontent
            matches = 0
            if title and title in content_lower:
                matches += 3
            for kw in keywords:
                if kw.lower() in content_lower:
                    matches += 1

            if matches > 0:
                suggestions.append({
                    "page": page.get("title"),
                    "url": page.get("url"),
                    "score": matches,
                })

        suggestions.sort(key=lambda x: -x["score"])
        return suggestions[:max_suggestions]
