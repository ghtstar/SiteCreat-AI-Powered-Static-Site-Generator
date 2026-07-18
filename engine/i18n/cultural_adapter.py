"""engine/i18n/cultural_adapter.py — cultural adaptation engine

CulturalAdapter — color文化/日theme/字格式/日期格式/货币符号
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, Optional

from .language_registry import LanguageRegistry


class CulturalAdapter:
    """文化adapt器"""

    # color文化
    COLOR_CULTURE = {
        # color含义: positive/neutral/negative/warning
        "red": {
            "west": {"meaning": "danger/stop", "sentiment": "negative"},
            "china": {"meaning": "luck/joy", "sentiment": "positive"},
            "india": {"meaning": "purity/marriage", "sentiment": "positive"},
            "middle_east": {"meaning": "danger", "sentiment": "negative"},
        },
        "white": {
            "west": {"meaning": "purity/wedding", "sentiment": "positive"},
            "china": {"meaning": "mourning/funeral", "sentiment": "negative"},
            "india": {"meaning": "mourning", "sentiment": "negative"},
            "middle_east": {"meaning": "purity/peace", "sentiment": "positive"},
        },
        "green": {
            "west": {"meaning": "nature/go", "sentiment": "positive"},
            "china": {"meaning": "health/prosperity", "sentiment": "positive"},
            "india": {"meaning": "new beginnings", "sentiment": "positive"},
            "middle_east": {"meaning": "sacred/Islam", "sentiment": "positive"},
        },
        "yellow": {
            "west": {"meaning": "caution/optimism", "sentiment": "warning"},
            "china": {"meaning": "imperial/power", "sentiment": "positive"},
            "india": {"meaning": "saffron/sacred", "sentiment": "positive"},
            "middle_east": {"meaning": "happiness", "sentiment": "positive"},
        },
    }

    # 日theme
    HOLIDAYS = {
        "spring_festival": {
            "date": "varies",  # 农历
            "regions": ["china", "east_asia"],
            "colors": ["red", "gold"],
            "duration_days": 15,
        },
        "christmas": {
            "date": "12-25",
            "regions": ["west", "americas", "europe"],
            "colors": ["red", "green", "gold", "white"],
            "duration_days": 12,
        },
        "ramadan": {
            "date": "varies",
            "regions": ["middle_east"],
            "colors": ["purple", "gold", "green"],
            "duration_days": 30,
        },
        "diwali": {
            "date": "varies",
            "regions": ["india"],
            "colors": ["gold", "orange", "red", "purple"],
            "duration_days": 5,
        },
        "independence_day_us": {
            "date": "07-04",
            "regions": ["us"],
            "colors": ["red", "white", "blue"],
            "duration_days": 1,
        },
        "mid_autumn": {
            "date": "varies",
            "regions": ["china", "east_asia"],
            "colors": ["gold", "orange"],
            "duration_days": 1,
        },
    }

    # 字/日期格式
    FORMATS = {
        "date": {
            "en": "%m/%d/%Y",
            "en-GB": "%d/%m/%Y",
            "zh": "%Y%m月%d日",
            "ja": "%Y%m月%d日",
            "ko": "%Y년%m월%d일",
            "de": "%d.%m.%Y",
            "fr": "%d/%m/%Y",
            "ar": "%d/%m/%Y",
        },
        "currency_symbol": {
            "en": "$",
            "en-GB": "£",
            "zh": "¥",
            "ja": "¥",
            "ko": "₩",
            "de": "€",
            "fr": "€",
            "ar": "﷼",
            "hi": "₹",
        },
        "number_format": {
            "en": "1,234.56",
            "de": "1.234,56",
            "fr": "1 234,56",
            "zh": "1,234.56",
        },
    }

    def __init__(self):
        self.registry = LanguageRegistry()

    # ----------------------------------------
    # color文化
    # ----------------------------------------

    def get_color_culture(self, color: str, region: str = "west") -> dict:
        """getcolor文化"""
        return self.COLOR_CULTURE.get(color, {}).get(region, {"meaning": "unknown", "sentiment": "neutral"})

    def suggest_safe_colors(self, region: str) -> list:
        """为regionsuggest安全color"""
        safe = ["blue", "green"]
        for color, regions in self.COLOR_CULTURE.items():
            if region in regions and regions[region]["sentiment"] == "positive":
                safe.append(color)
        return list(set(safe))

    def check_color_safety(self, color: str, region: str) -> dict:
        """checkcolor某region的文化安全性"""
        culture = self.get_color_culture(color, region)
        return {
            "color": color,
            "region": region,
            "meaning": culture.get("meaning", "unknown"),
            "sentiment": culture.get("sentiment", "neutral"),
            "safe": culture.get("sentiment") != "negative",
        }

    # ----------------------------------------
    # 日theme
    # ----------------------------------------

    def get_active_holiday(self, region: str, current_date: date | None = None) -> Optional[dict]:
        """getcurrent活动日"""
        current = current_date or date.today()
        month_day = current.strftime("%m-%d")

        for name, holiday in self.HOLIDAYS.items():
            if region in holiday["regions"] or any(r in region for r in holiday["regions"]):
                if holiday["date"] == month_day:
                    return {"name": name, **holiday}
        return None

    def get_holiday_theme(self, holiday_name: str) -> dict:
        """get日theme"""
        holiday = self.HOLIDAYS.get(holiday_name, {})
        return {
            "name": holiday_name,
            "colors": holiday.get("colors", []),
            "duration_days": holiday.get("duration_days", 1),
        }

    def list_holidays(self, region: str | None = None) -> dict:
        """list日"""
        if region:
            return {k: v for k, v in self.HOLIDAYS.items() if region in v["regions"]}
        return self.HOLIDAYS

    # ----------------------------------------
    # 格式化
    # ----------------------------------------

    def format_date(self, dt: datetime | date, lang: str) -> str:
        """language格式化日期"""
        fmt = self.FORMATS["date"].get(lang, "%Y-%m-%d")
        if isinstance(dt, datetime):
            return dt.strftime(fmt)
        return dt.strftime(fmt)

    def format_currency(self, amount: float, lang: str) -> str:
        """格式化货币"""
        symbol = self.FORMATS["currency_symbol"].get(lang, "$")
        return f"{symbol}{amount:,.2f}"

    def format_number(self, num: float, lang: str) -> str:
        """格式化字"""
        # simplify实现
        return f"{num:,.2f}"

    # ----------------------------------------
    # regionadapt
    # ----------------------------------------

    def adapt_for_region(self, content: dict, region: str) -> dict:
        """为regionadaptcontent"""
        adapted = dict(content)
        # color adaptation
        if "colors" in adapted:
            adapted["colors"] = [c for c in adapted["colors"] if self.check_color_safety(c, region)["safe"]]
        # currency adaptation
        if "price" in adapted:
            lang = self._region_to_lang(region)
            adapted["price_display"] = self.format_currency(adapted["price"], lang)
        return adapted

    def _region_to_lang(self, region: str) -> str:
        """region映射主language"""
        mapping = {
            "west": "en", "us": "en", "uk": "en-GB",
            "china": "zh", "east_asia": "zh",
            "japan": "ja", "korea": "ko",
            "germany": "de", "europe": "en",
            "france": "fr", "middle_east": "ar",
            "india": "hi",
        }
        return mapping.get(region, "en")
