"""engine/navigation/smart_router.py — 智能导航engine

SmartRouter — language switch/product关联/user旅程/表单重定向/404智能推荐
"""

from __future__ import annotations

import json
import re
import difflib
from pathlib import Path
from typing import Any, Optional


class SmartRouter:
    """智能导航engine"""

    def __init__(self, site_name: str):
        self.site_name = site_name
        self._routes: list[dict] = []
        self._content_map: dict = {}
        self._load_routes()

    def _site_path(self) -> Path:
        return Path(__file__).resolve().parents[2] / "sites" / self.site_name

    def _load_routes(self):
        routes_file = self._site_path() / ".sitecreat" / "routes.json"
        if routes_file.exists():
            try:
                self._routes = json.loads(routes_file.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                self._routes = []

        output_dir = self._site_path() / "output"
        if output_dir.exists():
            for html_file in output_dir.rglob("*.html"):
                rel_path = html_file.relative_to(output_dir)
                url_path = "/" + str(rel_path).replace("\\", "/").replace(".html", "")
                if url_path.endswith("/index"):
                    url_path = url_path[:-6] or "/"

                title_match = re.search(r'<title>([^<]+)</title>', html_file.read_text(encoding="utf-8"), re.IGNORECASE)
                title = title_match.group(1).strip() if title_match else str(rel_path)

                self._content_map[url_path] = {
                    "path": str(html_file),
                    "title": title,
                    "url": url_path,
                }

    def get_similar_pages(self, url: str, limit: int = 5) -> list[dict]:
        """get相似page推荐(于404)"""
        candidates = []
        url_lower = url.lower().strip("/")

        for path, info in self._content_map.items():
            path_lower = path.lower().strip("/")

            if path_lower == url_lower:
                continue

            similarity = difflib.SequenceMatcher(None, url_lower, path_lower).ratio()
            candidates.append({
                "url": path,
                "title": info["title"],
                "similarity": similarity,
            })

        candidates.sort(key=lambda x: x["similarity"], reverse=True)
        return candidates[:limit]

    def generate_404_page(self, url: str, lang: str = "en") -> str:
        """generate智能404page"""
        similar_pages = self.get_similar_pages(url, 5)

        suggestions_html = ""
        if similar_pages:
            suggestions_html = """<div class="suggestions">
            <h3>您可能想找:</h3>
            <ul>"""
            for page in similar_pages:
                suggestions_html += f'<li><a href="{page["url"]}">{page["title"]}</a></li>'
            suggestions_html += """</ul>
            </div>"""

        error_pages = {
            "en": {
                "title": "Page Not Found - 404",
                "heading": "Oops! Page Not Found",
                "message": f"The page you're looking for at '{url}' doesn't exist.",
                "suggestion": "Try one of these pages:",
            },
            "zh": {
                "title": "pagenot found - 404",
                "heading": "抱歉! pagenot found",
                "message": f"您access的page '{url}' notexists. ",
                "suggestion": "试试这些page:",
            },
            "de": {
                "title": "Seite nicht gefunden - 404",
                "heading": "Oops! Seite nicht gefunden",
                "message": f"Die Seite '{url}' existiert nicht.",
                "suggestion": "Versuchen Sie eine dieser Seiten:",
            },
            "ja": {
                "title": "ページが見つかりません - 404",
                "heading": "申し訳ありません! ページが見つかりません",
                "message": f"アクセスしたページ '{url}' はexistsしません. ",
                "suggestion": "これらのページをお試しください:",
            },
        }

        locale = error_pages.get(lang, error_pages["en"])

        html = f"""<!DOCTYPE html>
<html lang="{lang}">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{locale["title"]}</title>
    <meta name="description" content="{locale["message"]}">
    <meta name="theme-color" content="#1a73e8">
    <link rel="canonical" href="https://www.moduleslink.com/404">
    <meta property="og:title" content="{locale["title"]}">
    <meta property="og:description" content="{locale["message"]}">
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; max-width: 800px; margin: 0 auto; padding: 2rem; text-align: center; }}
        h1 {{ font-size: 3rem; color: #333; }}
        .error-code {{ font-size: 8rem; color: #1a73e8; margin-bottom: 0; }}
        .suggestions {{ text-align: left; margin-top: 2rem; padding: 1rem; background: #f8f9fa; border-radius: 8px; }}
        .suggestions ul {{ list-style: none; padding: 0; }}
        .suggestions li {{ padding: 0.5rem 0; }}
        .suggestions a {{ color: #1a73e8; text-decoration: none; }}
        .suggestions a:hover {{ text-decoration: underline; }}
        .home-link {{ display: inline-block; margin-top: 2rem; padding: 0.75rem 1.5rem; background: #1a73e8; color: white; text-decoration: none; border-radius: 4px; }}
        .home-link:hover {{ background: #1557b0; }}
    </style>
</head>
<body>
    <main>
        <div class="error-code">404</div>
        <h1>{locale["heading"]}</h1>
        <p>{locale["message"]}</p>
        {suggestions_html}
        <a href="/" class="home-link">return首</a>
    </main>
</body>
</html>"""

        return html

    def save_404_pages(self, languages: list[str] = None):
        """save404page各languagedirectory"""
        langs = languages or ["en", "zh"]
        output_dir = self._site_path() / "output"

        for lang in langs:
            lang_dir = output_dir / lang
            lang_dir.mkdir(parents=True, exist_ok=True)
            html = self.generate_404_page("/404", lang)
            (lang_dir / "404.html").write_text(html, encoding="utf-8")

        root_404 = output_dir / "404.html"
        root_404.write_text(self.generate_404_page("/404", "en"), encoding="utf-8")

        return {"status": "generated", "languages": langs}

    def switch_language(self, current_url: str, target_lang: str) -> str:
        """language switch: according tocurrentURLgeneratetargetlanguage的URL"""
        current_url = current_url.strip()
        if not current_url.startswith("/"):
            current_url = "/" + current_url

        lang_pattern = re.compile(r'^/([a-z]{2}(?:-[A-Z]{2})?)(/.*)$')
        match = lang_pattern.match(current_url)

        if match:
            new_url = "/" + target_lang + match.group(2)
        else:
            new_url = "/" + target_lang + current_url

        if new_url.endswith("/index"):
            new_url = new_url[:-6]

        return new_url

    def get_related_products(self, product_slug: str, limit: int = 3) -> list[dict]:
        """get关联product"""
        related = []
        content_dir = self._site_path() / "content" / "products"
        if content_dir.exists():
            for prod_file in content_dir.rglob("*.yaml"):
                slug = prod_file.stem
                if slug == product_slug:
                    continue
                try:
                    import yaml
                    prod_data = yaml.safe_load(prod_file.read_text(encoding="utf-8"))
                    related.append({
                        "slug": slug,
                        "title": prod_data.get("title", slug),
                        "url": f"/products/{slug}",
                    })
                except Exception:
                    continue

        return related[:limit]

    def get_user_journey(self, current_page: str) -> list[dict]:
        """getuser旅程suggest"""
        journeys = {
            "/": [
                {"title": "了解我们", "url": "/about"},
                {"title": "viewproduct", "url": "/products"},
                {"title": "阅读blog", "url": "/blog"},
            ],
            "/products": [
                {"title": "了解productdetails", "url": "/products"},
                {"title": "联系我们", "url": "/contact"},
                {"title": "view案例", "url": "/cases"},
            ],
            "/blog": [
                {"title": "订阅blog", "url": "/subscribe"},
                {"title": "联系作", "url": "/contact"},
            ],
        }

        return journeys.get(current_page, [
            {"title": "return首", "url": "/"},
            {"title": "联系我们", "url": "/contact"},
        ])

    def redirect_form(self, form_type: str, success: bool = True) -> str:
        """表单submit后重定向"""
        redirects = {
            "contact": "/contact-success" if success else "/contact",
            "inquiry": "/thank-you" if success else "/contact",
            "subscribe": "/subscribe-success" if success else "/subscribe",
        }
        return redirects.get(form_type, "/")

    def list_routes(self) -> list[dict]:
        """List all routes"""
        routes = []
        for path, info in self._content_map.items():
            routes.append({
                "url": path,
                "title": info["title"],
                "file": info["path"],
            })
        return sorted(routes, key=lambda x: x["url"])