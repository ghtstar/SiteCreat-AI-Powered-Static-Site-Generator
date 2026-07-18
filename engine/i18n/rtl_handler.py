"""engine/i18n/rtl_handler.py — RTL(从右左)languageprocess

RTLHandler — RTL layout/mirror/方向detect
"""

from __future__ import annotations

import re
from typing import Any

from .language_registry import LanguageRegistry


class RTLHandler:
    """RTL process器"""

    def __init__(self):
        self.registry = LanguageRegistry()

    # ----------------------------------------
    # 方向detect
    # ----------------------------------------

    def is_rtl(self, lang: str) -> bool:
        return self.registry.is_rtl(lang)

    def detect_direction(self, text: str) -> str:
        """detect文本方向"""
        rtl_chars = re.findall(r"[\u0600-\u06FF\u0590-\u05FF\uFB50-\uFDFF\uFE70-\uFEFF]", text)
        ltr_chars = re.findall(r"[A-Za-z]", text)
        if len(rtl_chars) > len(ltr_chars):
            return "rtl"
        return "ltr"

    # ----------------------------------------
    # layout mirror
    # ----------------------------------------

    def mirror_css(self, css: str) -> str:
        """mirror CSS(generate RTL version)"""
        # simplify的 CSS mirrorrule
        replacements = {
            "left": "right",
            "right": "left",
            "marginLeft": "marginRight",
            "marginRight": "marginLeft",
            "paddingLeft": "paddingRight",
            "paddingRight": "paddingLeft",
            "borderLeft": "borderRight",
            "borderRight": "borderLeft",
        }

        mirrored = css
        for old, new in replacements.items():
            mirrored = mirrored.replace(old, new)
        return mirrored

    def mirror_layout(self, layout: dict) -> dict:
        """mirrorlayoutconfiguration"""
        mirrored = dict(layout)
        if "sidebar" in mirrored:
            side = mirrored["sidebar"].get("position", "left")
            mirrored["sidebar"]["position"] = "right" if side == "left" else "left"
        if "direction" in mirrored:
            mirrored["direction"] = "rtl" if mirrored["direction"] == "ltr" else "ltr"
        return mirrored

    # ----------------------------------------
    # 文本process
    # ----------------------------------------

    def ensure_bidi(self, text: str, lang: str) -> str:
        """ensure双向文本正确"""
        if self.is_rtl(lang):
            # add Unicode 双向控制字符
            return f"\u202B{text}\u202C"
        return f"\u202A{text}\u202C"

    def fix_mixed_direction(self, text: str) -> str:
        """fix混合方向文本"""
        # simplify实现: 保持原样
        return text

    # ----------------------------------------
    # HTML adapt
    # ----------------------------------------

    def add_dir_attribute(self, html: str, lang: str) -> str:
        """为 HTML add dir attribute"""
        direction = "rtl" if self.is_rtl(lang) else "ltr"
        # 为 <html> 标签add dir 和 lang
        html = re.sub(r"<html([^>]*)>", f'<html\\1 dir="{direction}" lang="{lang}">', html, count=1)
        return html

    def adjust_alignment(self, html: str, lang: str) -> str:
        """调整对齐"""
        if not self.is_rtl(lang):
            return html
        # text-align: left → right
        html = re.sub(r"text-align:\s*left", "text-align: right", html)
        html = re.sub(r"text-align:\s*right", "text-align: left", html)
        return html
