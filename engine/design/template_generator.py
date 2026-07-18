"""engine/design/template_generator.py — templategenerate器

TemplateGenerator — AI/混合/向导modegeneratetemplate
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from ..core.utils import dump_yaml, ensure_dir, load_yaml, site_path
from .template_engine import TemplateEngine


class TemplateGenerator:
    """templategenerate器"""

    # 行业template预设
    INDUSTRY_TEMPLATES = {
        "industrial-b2b": {
            "sections": ["hero", "features", "products", "specs", "case_studies", "cta", "contact"],
            "style": "professional",
            "colors": {"primary": "#1a3a5c", "accent": "#ff6b35"},
        },
        "saas": {
            "sections": ["hero", "features", "pricing", "testimonials", "faq", "cta"],
            "style": "modern",
            "colors": {"primary": "#6c5ce7", "accent": "#00cec9"},
        },
        "ecommerce": {
            "sections": ["hero", "featured_products", "categories", "promotions", "newsletter"],
            "style": "vibrant",
            "colors": {"primary": "#e84393", "accent": "#fdcb6e"},
        },
        "corporate": {
            "sections": ["hero", "about", "services", "team", "news", "contact"],
            "style": "classic",
            "colors": {"primary": "#2c3e50", "accent": "#3498db"},
        },
        "portfolio": {
            "sections": ["hero", "works", "about", "skills", "contact"],
            "style": "creative",
            "colors": {"primary": "#1a1a1a", "accent": "#e74c3c"},
        },
        "blog": {
            "sections": ["hero", "featured_posts", "categories", "recent", "newsletter"],
            "style": "minimal",
            "colors": {"primary": "#34495e", "accent": "#e67e22"},
        },
    }

    def __init__(self, site_name: str):
        self.site_name = site_name
        self.site_dir = site_path(site_name)
        self.templates_dir = ensure_dir(self.site_dir / "templates")
        self.engine = TemplateEngine(site_name)

    # ----------------------------------------
    # generate
    # ----------------------------------------

    def generate(
        self,
        name: str,
        industry: str,
        style: str = "modern",
        brand: str | None = None,
        colors: dict | None = None,
        sections: list[str] | None = None,
        ai_generate: bool = False,
    ) -> dict:
        """generatetemplate"""
        # based on industry get预设
        preset = self.INDUSTRY_TEMPLATES.get(industry, self.INDUSTRY_TEMPLATES["corporate"])
        sections = sections or preset["sections"]
        colors = colors or preset["colors"]

        # generate HTML
        html = self._build_html(name, sections, colors, brand)

        # generate CSS
        css = self._build_css(colors, style)

        # save
        template_dir = self.templates_dir / name
        ensure_dir(template_dir)
        (template_dir / "index.html").write_text(html, encoding="utf-8")
        (template_dir / "style.css").write_text(css, encoding="utf-8")

        # saveconfiguration
        config = {
            "name": name,
            "industry": industry,
            "style": style,
            "brand": brand,
            "colors": colors,
            "sections": sections,
            "created_at": datetime.now().isoformat(timespec="seconds"),
        }
        dump_yaml(config, template_dir / "template.yaml")

        return {
            "name": name,
            "path": str(template_dir),
            "sections": sections,
            "status": "generated",
        }

    def ai_generate(
        self,
        industry: str,
        brand: str,
        style: str,
        reference_url: str | None = None,
    ) -> dict:
        """AI generatetemplate"""
        name = f"ai-{industry}-{datetime.now().strftime('%Y%m%d%H%M%S')}"
        return self.generate(
            name=name,
            industry=industry,
            style=style,
            brand=brand,
            ai_generate=True,
        )

    def hybrid(
        self,
        reference_url: str,
        ai_style: str,
        industry: str,
    ) -> dict:
        """混合modegenerate(参考 URL + AI 风格)"""
        name = f"hybrid-{datetime.now().strftime('%Y%m%d%H%M%S')}"
        return self.generate(
            name=name,
            industry=industry,
            style=ai_style,
            ai_generate=True,
        )

    def wizard(self, answers: dict) -> dict:
        """交互式向导generate"""
        return self.generate(
            name=answers.get("name", "wizard-template"),
            industry=answers.get("industry", "corporate"),
            style=answers.get("style", "modern"),
            brand=answers.get("brand"),
            colors=answers.get("colors"),
            sections=answers.get("sections"),
        )

    # ----------------------------------------
    # 评/对比
    # ----------------------------------------

    def score(self, template_name: str) -> dict:
        """template质量评"""
        template_dir = self.templates_dir / template_name
        if not template_dir.exists():
            return {"error": "templatenotexists"}

        config = load_yaml(template_dir / "template.yaml") or {}
        html = (template_dir / "index.html").read_text(encoding="utf-8") if (template_dir / "index.html").exists() else ""
        css = (template_dir / "style.css").read_text(encoding="utf-8") if (template_dir / "style.css").exists() else ""

        score = 100
        issues = []

        # checkresponse式
        if "@media" not in css:
            issues.append("缺少response式设计")
            score -= 15

        # check动画
        if "animation" not in css and "transition" not in css:
            issues.append("缺少动画effect")
            score -= 10

        # check SEO element
        if "<meta" not in html:
            issues.append("缺少 meta 标签")
            score -= 15
        if "<h1" not in html:
            issues.append("缺少 H1 标签")
            score -= 10

        # checkaccessibility
        if 'alt="' not in html:
            issues.append("图片缺少 alt attribute")
            score -= 10
        if 'aria-' not in html:
            issues.append("缺少 ARIA attribute")
            score -= 5

        # checkcontent
        if len(html) < 1000:
            issues.append("HTML content过少")
            score -= 10

        return {
            "template": template_name,
            "score": max(0, score),
            "issues": issues,
            "sections_count": len(config.get("sections", [])),
        }

    def compare(self, template_a: str, template_b: str) -> dict:
        """template对比"""
        score_a = self.score(template_a)
        score_b = self.score(template_b)

        return {
            "template_a": {"name": template_a, **score_a},
            "template_b": {"name": template_b, **score_b},
            "winner": template_a if score_a.get("score", 0) > score_b.get("score", 0) else template_b,
        }

    # ----------------------------------------
    # helper
    # ----------------------------------------

    def _build_html(self, name: str, sections: list[str], colors: dict, brand: str | None) -> str:
        """build HTML"""
        brand = brand or name.title()

        sections_html = []
        for section in sections:
            sections_html.append(self._build_section(section, brand))

        return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{brand}</title>
    <link rel="stylesheet" href="style.css">
</head>
<body>
    {self.engine._component_navbar({"brand": brand, "links": []})}
    <main>
{chr(10).join(sections_html)}
    </main>
    {self.engine._component_footer({"copyright": f"© {datetime.now().year} {brand}"})}
</body>
</html>"""

    def _build_section(self, section_type: str, brand: str) -> str:
        """build单区块"""
        builders = {
            "hero": lambda: self.engine._component_hero({
                "title": brand,
                "subtitle": "Welcome to our website",
                "cta_text": "Learn More",
                "cta_link": "#about",
            }),
            "features": lambda: self.engine._component_feature_list({
                "features": [
                    {"icon": "✓", "title": "Feature 1", "description": "Description"},
                    {"icon": "✓", "title": "Feature 2", "description": "Description"},
                    {"icon": "✓", "title": "Feature 3", "description": "Description"},
                ]
            }),
            "products": lambda: self.engine._component_card_grid({
                "cards": [{"title": "Product 1", "description": "Desc", "link": "#"}],
                "columns": 3,
            }),
            "cta": lambda: self.engine._component_cta({
                "title": "Ready to Get Started?",
                "button_text": "Contact Us",
            }),
            "contact": lambda: self.engine._component_contact_form({
                "fields": ["name", "email", "message"]
            }),
        }

        builder = builders.get(section_type)
        if builder:
            return f"        {builder()}"
        return f"        <!-- 区块: {section_type} -->"

    def _build_css(self, colors: dict, style: str) -> str:
        """build CSS"""
        primary = colors.get("primary", "#007bff")
        accent = colors.get("accent", "#28a745")

        return f""":root {{
    --color-primary: {primary};
    --color-accent: {accent};
    --color-text: #333;
    --color-bg: #fff;
    --font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    --spacing: 1rem;
}}

* {{
    margin: 0;
    padding: 0;
    box-sizing: border-box;
}}

body {{
    font-family: var(--font-family);
    color: var(--color-text);
    line-height: 1.6;
}}

/* response式 */
@media (max-width: 768px) {{
    body {{ font-size: 14px; }}
}}

/* 动画 */
@keyframes fadeInUp {{
    from {{ opacity: 0; transform: translateY(20px); }}
    to {{ opacity: 1; transform: translateY(0); }}
}}

.animate-fade-in-up {{
    animation: fadeInUp 0.6s ease-out;
}}"""
