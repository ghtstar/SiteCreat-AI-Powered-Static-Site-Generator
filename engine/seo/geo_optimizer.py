"""engine/seo/geo_optimizer.py — 地理 SEO optimize器

GeoOptimizer — local SEO/regionkeywords/Google Business Profile/地理定
"""

from __future__ import annotations

from typing import Any


class GeoOptimizer:
    """地理 SEO optimize器"""

    # 主要市场
    MARKETS = {
        "us": {"name": "United States", "lang": "en", "search_engine": "google", "currency": "USD", "timezone": "America/New_York"},
        "uk": {"name": "United Kingdom", "lang": "en-GB", "search_engine": "google", "currency": "GBP", "timezone": "Europe/London"},
        "de": {"name": "Germany", "lang": "de", "search_engine": "google", "currency": "EUR", "timezone": "Europe/Berlin"},
        "fr": {"name": "France", "lang": "fr", "search_engine": "google", "currency": "EUR", "timezone": "Europe/Paris"},
        "cn": {"name": "China", "lang": "zh", "search_engine": "baidu", "currency": "CNY", "timezone": "Asia/Shanghai"},
        "jp": {"name": "Japan", "lang": "ja", "search_engine": "google", "currency": "JPY", "timezone": "Asia/Tokyo"},
        "kr": {"name": "South Korea", "lang": "ko", "search_engine": "naver", "currency": "KRW", "timezone": "Asia/Seoul"},
        "ru": {"name": "Russia", "lang": "ru", "search_engine": "yandex", "currency": "RUB", "timezone": "Europe/Moscow"},
        "ae": {"name": "UAE", "lang": "ar", "search_engine": "google", "currency": "AED", "timezone": "Asia/Dubai"},
        "in": {"name": "India", "lang": "hi", "search_engine": "google", "currency": "INR", "timezone": "Asia/Kolkata"},
        "br": {"name": "Brazil", "lang": "pt-BR", "search_engine": "google", "currency": "BRL", "timezone": "America/Sao_Paulo"},
        "au": {"name": "Australia", "lang": "en-AU", "search_engine": "google", "currency": "AUD", "timezone": "Australia/Sydney"},
    }

    # ----------------------------------------
    # 市场info
    # ----------------------------------------

    def get_market(self, code: str) -> dict:
        return self.MARKETS.get(code, {"name": code, "lang": "en", "search_engine": "google"})

    def list_markets(self) -> dict:
        return self.MARKETS

    def get_search_engine(self, market: str) -> str:
        return self.get_market(market).get("search_engine", "google")

    # ----------------------------------------
    # regionkeywords
    # ----------------------------------------

    def localize_keywords(self, keywords: list[str], market: str) -> list[str]:
        """为市场local化keywords"""
        market_info = self.get_market(market)
        localized = []

        # addregion修饰词
        location_modifiers = {
            "us": ["USA", "America", "United States"],
            "uk": ["UK", "Britain", "United Kingdom"],
            "de": ["Deutschland", "Germany"],
            "fr": ["France"],
            "cn": ["国"],
            "jp": ["日本"],
        }

        modifiers = location_modifiers.get(market, [market_info.get("name", market)])
        for kw in keywords:
            localized.append(kw)
            for mod in modifiers:
                localized.append(f"{kw} {mod}")

        return list(set(localized))

    # ----------------------------------------
    # local SEO
    # ----------------------------------------

    def generate_local_schema(
        self,
        name: str,
        address: dict,
        phone: str,
        geo: dict | None = None,
        hours: list[str] | None = None,
    ) -> dict:
        """generatelocal业务 schema"""
        schema = {
            "@context": "https://schema.org",
            "@type": "LocalBusiness",
            "name": name,
            "telephone": phone,
            "address": {
                "@type": "PostalAddress",
                **address,
            },
        }
        if geo:
            schema["geo"] = {
                "@type": "GeoCoordinates",
                "latitude": geo.get("lat"),
                "longitude": geo.get("lng"),
            }
        if hours:
            schema["openingHoursSpecification"] = [
                {"@type": "OpeningHoursSpecification", "dayOfWeek": day, "opens": opens, "closes": closes}
                for day, opens, closes in hours
            ]
        return schema

    def optimize_for_local(
        self,
        content: str,
        city: str,
        region: str,
        country: str,
    ) -> dict:
        """为localsearchoptimizecontent"""
        # contentadded in地理info
        location_terms = [city, region, country]
        missing = []

        for term in location_terms:
            if term.lower() not in content.lower():
                missing.append(term)

        suggestions = []
        if missing:
            suggestions.append(f"suggestcontentadded in以下regionkeywords: {', '.join(missing)}")
        suggestions.append(f"titleinclude '{city}'  '{region}'")
        suggestions.append("add Google Maps 嵌入")
        suggestions.append("addlocal业务 schema")

        return {
            "location": {"city": city, "region": region, "country": country},
            "missing_terms": missing,
            "suggestions": suggestions,
        }

    # ----------------------------------------
    # hreflang region
    # ----------------------------------------

    def generate_hreflang_for_markets(self, markets: list[str], base_path: str = "") -> list[dict]:
        """为市场generate hreflang"""
        from .hreflang_generator import HreflangGenerator
        gen = HreflangGenerator()

        lang_url_map = {}
        for market in markets:
            info = self.get_market(market)
            lang = info.get("lang", "en")
            lang_url_map[lang] = f"{base_path}/{lang}/"

        return gen.generate(base_path, lang_url_map)

    # ----------------------------------------
    # 货币/价格optimize
    # ----------------------------------------

    def localize_price(self, price: float, market: str) -> dict:
        """local化价格"""
        info = self.get_market(market)
        currency = info.get("currency", "USD")

        # simplify汇率(placeholder)
        rates = {"USD": 1.0, "EUR": 0.92, "GBP": 0.79, "CNY": 7.2, "JPY": 150, "KRW": 1300}

        rate = rates.get(currency, 1.0)
        local_price = price * rate

        symbols = {"USD": "$", "EUR": "€", "GBP": "£", "CNY": "¥", "JPY": "¥", "KRW": "₩"}
        symbol = symbols.get(currency, "")

        return {
            "original_price": price,
            "local_price": round(local_price, 2),
            "currency": currency,
            "display": f"{symbol}{local_price:,.2f}",
        }
