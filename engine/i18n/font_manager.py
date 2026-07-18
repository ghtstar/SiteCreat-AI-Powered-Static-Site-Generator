"""engine/i18n/font_manager.py — fontmanage

FontManager — 多languagefont选择/回退链/集化/loadoptimize
"""

from __future__ import annotations

from typing import Any

from .language_registry import LanguageRegistry


class FontManager:
    """fontmanage器"""

    # font栈
    FONT_STACKS = {
        "en": ["Inter", "Helvetica Neue", "Arial", "sans-serif"],
        "zh": ["Noto Sans SC", "PingFang SC", "Microsoft YaHei", "sans-serif"],
        "zh-TW": ["Noto Sans TC", "PingFang TC", "Microsoft JhengHei", "sans-serif"],
        "ja": ["Noto Sans JP", "Hiragino Sans", "Yu Gothic", "sans-serif"],
        "ko": ["Noto Sans KR", "Apple SD Gothic Neo", "Malgun Gothic", "sans-serif"],
        "ar": ["Noto Sans Arabic", "Tahoma", "Arial", "sans-serif"],
        "he": ["Noto Sans Hebrew", "Arial Hebrew", "Arial", "sans-serif"],
        "th": ["Noto Sans Thai", "Sukhumvit Set", "Tahoma", "sans-serif"],
        "hi": ["Noto Sans Devanagari", "Mangal", "Arial", "sans-serif"],
        "ru": ["Inter", "Helvetica Neue", "Arial", "sans-serif"],
        "de": ["Inter", "Helvetica Neue", "Arial", "sans-serif"],
        "fr": ["Inter", "Helvetica Neue", "Arial", "sans-serif"],
    }

    # 字重
    WEIGHTS = {
        "light": 300,
        "regular": 400,
        "medium": 500,
        "semibold": 600,
        "bold": 700,
    }

    def __init__(self):
        self.registry = LanguageRegistry()

    # ----------------------------------------
    # font选择
    # ----------------------------------------

    def get_font_stack(self, lang: str) -> list:
        """getfont栈"""
        return self.FONT_STACKS.get(lang, self.FONT_STACKS["en"])

    def get_font_family_css(self, lang: str) -> str:
        """get CSS font-family"""
        stack = self.get_font_stack(lang)
        return ", ".join(f'"{f}"' if " " in f else f for f in stack)

    # ----------------------------------------
    # font回退链
    # ----------------------------------------

    def get_fallback_chain(self, lang: str) -> list:
        """get回退链"""
        main = self.get_font_stack(lang)
        # 加上general回退
        generic = ["sans-serif", "serif", "monospace"]
        return main + [g for g in generic if g not in main]

    def build_fallback_css(self, langs: list[str]) -> str:
        """build多language回退 CSS"""
        all_fonts = []
        for lang in langs:
            stack = self.get_font_stack(lang)
            for f in stack:
                if f not in all_fonts and f not in ["sans-serif", "serif", "monospace"]:
                    all_fonts.append(f)
        all_fonts.extend(["sans-serif"])
        return ", ".join(f'"{f}"' if " " in f else f for f in all_fonts)

    # ----------------------------------------
    # fontloadoptimize
    # ----------------------------------------

    def generate_preload_tags(self, langs: list[str]) -> list:
        """generatefont预load标签"""
        tags = []
        for lang in langs:
            stack = self.get_font_stack(lang)
            primary = stack[0]
            if primary not in ["Arial", "sans-serif", "serif", "monospace"]:
                # Google Fonts URL(placeholder)
                url = f"https://fonts.googleapis.com/css2?family={primary.replace(' ', '+')}:wght@400;700&display=swap"
                tags.append(f'<link rel="preload" as="style" href="{url}">')
                tags.append(f'<link rel="stylesheet" href="{url}">')
        return tags

    def generate_font_face_css(self, font_name: str, urls: dict) -> str:
        """generate @font-face CSS"""
        src_parts = []
        for format_name, url in urls.items():
            src_parts.append(f"url('{url}') format('{format_name}')")
        return f"""@font-face {{
    font-family: '{font_name}';
    src: {', '.join(src_parts)};
    font-weight: normal;
    font-style: normal;
    font-display: swap;
}}"""

    # ----------------------------------------
    # font集化
    # ----------------------------------------

    def suggest_subset(self, lang: str) -> dict:
        """suggestfont集"""
        subsets = {
            "en": ["latin", "latin-ext"],
            "zh": ["chinese-simplified"],
            "zh-TW": ["chinese-traditional"],
            "ja": ["japanese"],
            "ko": ["korean"],
            "ar": ["arabic"],
            "he": ["hebrew"],
            "th": ["thai"],
            "hi": ["devanagari"],
            "ru": ["cyrillic", "cyrillic-ext"],
        }
        return {
            "lang": lang,
            "subsets": subsets.get(lang, ["latin"]),
        }

    # ----------------------------------------
    # 字重manage
    # ----------------------------------------

    def get_weight_value(self, weight_name: str) -> int:
        return self.WEIGHTS.get(weight_name, 400)

    def get_weight_css(self, weight_name: str) -> str:
        value = self.get_weight_value(weight_name)
        return f"font-weight: {value};"

    # ----------------------------------------
    # 行高/字距optimize
    # ----------------------------------------

    def get_optimal_line_height(self, lang: str) -> float:
        """get最佳行高(not同languagenot同)"""
        line_heights = {
            "en": 1.5,
            "zh": 1.8,
            "ja": 1.8,
            "ko": 1.7,
            "ar": 1.9,
            "th": 1.8,
        }
        return line_heights.get(lang, 1.5)

    def get_optimal_letter_spacing(self, lang: str) -> str:
        """get最佳字距"""
        spacings = {
            "en": "normal",
            "zh": "0.05em",
            "ja": "0.05em",
            "ar": "0",
        }
        return spacings.get(lang, "normal")
