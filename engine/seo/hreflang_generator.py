"""engine/seo/hreflang_generator.py — hreflang 标签generate器

HreflangGenerator — 多language/多region hreflang 标签
"""

from __future__ import annotations

from typing import Any

from ..i18n.language_registry import LanguageRegistry


class HreflangGenerator:
    """hreflang generate器"""

    def __init__(self):
        self.registry = LanguageRegistry()

    def generate(
        self,
        url: str,
        lang_url_map: dict[str, str],
        include_x_default: bool = True,
        base_url: str = "",
    ) -> list[dict]:
        """generate hreflang 标签data"""
        tags = []

        for lang, lang_url in lang_url_map.items():
            if not self.registry.validate_code(lang):
                # try回退
                lang = self.registry.suggest_fallback(lang)

            href = lang_url
            if base_url and not href.startswith("http"):
                href = f"{base_url}{href}"

            tags.append({
                "hreflang": lang,
                "href": href,
            })

        # x-default
        if include_x_default:
            default_url = lang_url_map.get("en", url)
            if base_url and not default_url.startswith("http"):
                default_url = f"{base_url}{default_url}"
            tags.append({
                "hreflang": "x-default",
                "href": default_url,
            })

        return tags

    def generate_html(self, tags: list[dict]) -> str:
        """generate HTML link 标签"""
        lines = []
        for tag in tags:
            lines.append(
                f'<link rel="alternate" hreflang="{tag["hreflang"]}" href="{tag["href"]}">'
            )
        return "\n".join(lines)

    def generate_sitemap_entries(
        self,
        url: str,
        lang_url_map: dict[str, str],
        base_url: str = "",
    ) -> dict:
        """generate sitemap 的 hreflang 目"""
        tags = self.generate(url, lang_url_map, include_x_default=False, base_url=base_url)
        return {
            "url": url,
            "alternates": tags,
        }

    def validate(self, tags: list[dict]) -> dict:
        """validate hreflang 标签"""
        issues = []
        has_x_default = False
        lang_codes = []

        for tag in tags:
            hreflang = tag.get("hreflang", "")
            if hreflang == "x-default":
                has_x_default = True
            elif not self.registry.validate_code(hreflang):
                issues.append(f"效language代码: {hreflang}")
            else:
                lang_codes.append(hreflang)

            if not tag.get("href"):
                issues.append(f"缺少 href: {hreflang}")

        if not has_x_default:
            issues.append("缺少 x-default")

        return {
            "valid": len(issues) == 0,
            "issues": issues,
            "lang_count": len(lang_codes),
            "has_x_default": has_x_default,
        }
