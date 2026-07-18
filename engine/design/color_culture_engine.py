"""engine/design/color_culture_engine.py — color文化engine

ColorCultureEngine — regioncolor adaptation/日theme/brand一致性
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

from ..i18n.cultural_adapter import CulturalAdapter


class ColorCultureEngine:
    """color文化engine"""

    def __init__(self):
        self.adapter = CulturalAdapter()

    # color定义
    BRAND_COLORS = {
        "primary": "#007bff",
        "secondary": "#6c757d",
        "success": "#28a745",
        "danger": "#dc3545",
        "warning": "#ffc107",
        "info": "#17a2b8",
        "light": "#f8f9fa",
        "dark": "#343a40",
    }

    # regioncolor偏好
    REGION_PREFERENCES = {
        "west": {"preferred": ["blue", "green", "neutral"], "avoid": []},
        "china": {"preferred": ["red", "gold", "green"], "avoid": ["white"]},
        "india": {"preferred": ["orange", "red", "green"], "avoid": []},
        "middle_east": {"preferred": ["green", "gold", "white"], "avoid": []},
        "japan": {"preferred": ["red", "white", "black"], "avoid": []},
    }

    # ----------------------------------------
    # adapt
    # ----------------------------------------

    def adapt_palette(self, palette: dict, region: str) -> dict:
        """为regionadapt色板"""
        adapted = dict(palette)
        prefs = self.REGION_PREFERENCES.get(region, {"preferred": [], "avoid": []})

        # checkeachcolor
        warnings = []
        for name, color in adapted.items():
            color_name = self._extract_color_name(color)
            safety = self.adapter.check_color_safety(color_name, region)
            if not safety["safe"]:
                # 替换为安全color
                suggested = self._suggest_alternative(color_name, region)
                adapted[name] = suggested["color"]
                warnings.append({
                    "original": color,
                    "name": name,
                    "issue": safety["meaning"],
                    "replaced_with": suggested["color"],
                })

        return {
            "original": palette,
            "adapted": adapted,
            "region": region,
            "warnings": warnings,
        }

    def get_region_palette(self, region: str) -> dict:
        """getregion推荐色板"""
        prefs = self.REGION_PREFERENCES.get(region, {"preferred": ["blue"], "avoid": []})
        # based on偏好generate色板
        palettes = {
            "west": {"primary": "#007bff", "accent": "#28a745", "neutral": "#6c757d"},
            "china": {"primary": "#c8102e", "accent": "#ffd700", "neutral": "#333333"},
            "india": {"primary": "#ff9933", "accent": "#138808", "neutral": "#333333"},
            "middle_east": {"primary": "#006c35", "accent": "#ffd700", "neutral": "#ffffff"},
            "japan": {"primary": "#bc002d", "accent": "#ffffff", "neutral": "#333333"},
        }
        return palettes.get(region, palettes["west"])

    # ----------------------------------------
    # 日theme
    # ----------------------------------------

    def get_holiday_palette(self, holiday: str) -> dict:
        """get日色板"""
        holiday_colors = {
            "spring_festival": {"primary": "#c8102e", "accent": "#ffd700", "background": "#fff8e7"},
            "christmas": {"primary": "#d32f2f", "accent": "#388e3c", "background": "#ffffff"},
            "ramadan": {"primary": "#6a1b9a", "accent": "#ffd700", "background": "#1a237e"},
            "diwali": {"primary": "#ff9800", "accent": "#ffc107", "background": "#3e2723"},
            "independence_day_us": {"primary": "#bf0a30", "accent": "#002868", "background": "#ffffff"},
            "mid_autumn": {"primary": "#ffa726", "accent": "#5d4037", "background": "#fff3e0"},
        }
        return holiday_colors.get(holiday, {})

    def get_active_holiday_palette(self, region: str, current_date: date | None = None) -> dict | None:
        """getcurrent活动日色板"""
        holiday = self.adapter.get_active_holiday(region, current_date)
        if holiday:
            return {
                "holiday": holiday["name"],
                "palette": self.get_holiday_palette(holiday["name"]),
            }
        return None

    # ----------------------------------------
    # 对比度/可access性
    # ----------------------------------------

    def check_contrast(self, fg: str, bg: str) -> dict:
        """check对比度"""
        fg_lum = self._relative_luminance(fg)
        bg_lum = self._relative_luminance(bg)

        # 对比度公式
        lighter = max(fg_lum, bg_lum)
        darker = min(fg_lum, bg_lum)
        contrast = (lighter + 0.05) / (darker + 0.05)

        # WCAG standard
        aa_normal = contrast >= 4.5
        aa_large = contrast >= 3.0
        aaa_normal = contrast >= 7.0

        return {
            "fg": fg,
            "bg": bg,
            "ratio": round(contrast, 2),
            "wcag_aa_normal": aa_normal,
            "wcag_aa_large": aa_large,
            "wcag_aaa_normal": aaa_normal,
        }

    def ensure_accessible(self, fg: str, bg: str, min_ratio: float = 4.5) -> str:
        """ensurecolor可access, 必要时调整"""
        check = self.check_contrast(fg, bg)
        if check["ratio"] >= min_ratio:
            return fg

        # 调整前景色(simplify)
        fg_lum = self._relative_luminance(fg)
        bg_lum = self._relative_luminance(bg)

        if bg_lum > 0.5:
            # 背景亮, 前景变暗
            return self._darken_color(fg, 0.3)
        else:
            # 背景暗, 前景变亮
            return self._lighten_color(fg, 0.3)

    # ----------------------------------------
    # helper
    # ----------------------------------------

    def _extract_color_name(self, color: str) -> str:
        """从color值extract color名(simplify)"""
        color = color.lower()
        if "red" in color or color.startswith("#d") or color.startswith("#c") and int(color[1:3], 16) > 150:
            return "red"
        if "green" in color or color.startswith("#28") or color.startswith("#2"):
            return "green"
        if "blue" in color or color.startswith("#00"):
            return "blue"
        if "yellow" in color or color.startswith("#ff") and int(color[1:3], 16) > 200:
            return "yellow"
        if "white" in color or color == "#fff" or color == "#ffffff":
            return "white"
        if "black" in color or color == "#000" or color == "#000000":
            return "black"
        return "blue"  # default

    def _suggest_alternative(self, color_name: str, region: str) -> dict:
        """suggest alternative color"""
        safe = self.adapter.suggest_safe_colors(region)
        # 取第一安全color
        color_map = {
            "red": "#dc3545", "green": "#28a745", "blue": "#007bff",
            "yellow": "#ffc107", "white": "#f8f9fa", "black": "#343a40",
        }
        return {"color": color_map.get(safe[0] if safe else "blue", "#007bff")}

    def _relative_luminance(self, color: str) -> float:
        """calculate相对亮度"""
        # parse hex
        color = color.lstrip("#")
        if len(color) == 3:
            color = "".join(c * 2 for c in color)
        r = int(color[0:2], 16) / 255
        g = int(color[2:4], 16) / 255
        b = int(color[4:6], 16) / 255

        # 线性化
        def linearize(c):
            return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

        r = linearize(r)
        g = linearize(g)
        b = linearize(b)

        return 0.2126 * r + 0.7152 * g + 0.0722 * b

    def _darken_color(self, color: str, amount: float) -> str:
        """darken color"""
        color = color.lstrip("#")
        r = int(color[0:2], 16)
        g = int(color[2:4], 16)
        b = int(color[4:6], 16)
        r = int(r * (1 - amount))
        g = int(g * (1 - amount))
        b = int(b * (1 - amount))
        return f"#{r:02x}{g:02x}{b:02x}"

    def _lighten_color(self, color: str, amount: float) -> str:
        """lighten color"""
        color = color.lstrip("#")
        r = int(color[0:2], 16)
        g = int(color[2:4], 16)
        b = int(color[4:6], 16)
        r = int(r + (255 - r) * amount)
        g = int(g + (255 - g) * amount)
        b = int(b + (255 - b) * amount)
        return f"#{r:02x}{g:02x}{b:02x}"
