"""engine/i18n/language_registry.py — language registry

LanguageRegistry — language元data/方向/文化adaptrule
"""

from __future__ import annotations

from typing import Any


class LanguageRegistry:
    """Language registry"""

    # Complete language definitions
    LANGUAGES = {
        # Germanic
        "en": {"name": "English", "native": "English", "direction": "ltr", "family": "Germanic", "locale": "en_US", "currency": "USD"},
        "en-GB": {"name": "British English", "native": "English", "direction": "ltr", "family": "Germanic", "locale": "en_GB", "currency": "GBP"},
        "en-AU": {"name": "Australian English", "native": "English", "direction": "ltr", "family": "Germanic", "locale": "en_AU", "currency": "AUD"},
        # Sino-Tibetan
        "zh": {"name": "Chinese Simplified", "native": "简体中文", "direction": "ltr", "family": "Sino-Tibetan", "locale": "zh_CN", "currency": "CNY"},
        "zh-TW": {"name": "Chinese Traditional", "native": "繁體中文", "direction": "ltr", "family": "Sino-Tibetan", "locale": "zh_TW", "currency": "TWD"},
        # East Asia
        "ja": {"name": "Japanese", "native": "Japanese", "direction": "ltr", "family": "Japonic", "locale": "ja_JP", "currency": "JPY"},
        "ko": {"name": "Korean", "native": "한국어", "direction": "ltr", "family": "Koreanic", "locale": "ko_KR", "currency": "KRW"},
        # Europe
        "de": {"name": "German", "native": "Deutsch", "direction": "ltr", "family": "Germanic", "locale": "de_DE", "currency": "EUR"},
        "fr": {"name": "French", "native": "Français", "direction": "ltr", "family": "Romance", "locale": "fr_FR", "currency": "EUR"},
        "es": {"name": "Spanish", "native": "Español", "direction": "ltr", "family": "Romance", "locale": "es_ES", "currency": "EUR"},
        "it": {"name": "Italian", "native": "Italiano", "direction": "ltr", "family": "Romance", "locale": "it_IT", "currency": "EUR"},
        "pt": {"name": "Portuguese", "native": "Português", "direction": "ltr", "family": "Romance", "locale": "pt_PT", "currency": "EUR"},
        "pt-BR": {"name": "Brazilian Portuguese", "native": "Português", "direction": "ltr", "family": "Romance", "locale": "pt_BR", "currency": "BRL"},
        "ru": {"name": "Russian", "native": "Русский", "direction": "ltr", "family": "Slavic", "locale": "ru_RU", "currency": "RUB"},
        "nl": {"name": "Dutch", "native": "Nederlands", "direction": "ltr", "family": "Germanic", "locale": "nl_NL", "currency": "EUR"},
        "pl": {"name": "Polish", "native": "Polski", "direction": "ltr", "family": "Slavic", "locale": "pl_PL", "currency": "PLN"},
        # Middle East
        "ar": {"name": "Arabic", "native": "العربية", "direction": "rtl", "family": "Semitic", "locale": "ar_SA", "currency": "SAR"},
        "he": {"name": "Hebrew", "native": "עברית", "direction": "rtl", "family": "Semitic", "locale": "he_IL", "currency": "ILS"},
        "fa": {"name": "Persian", "native": "فارسی", "direction": "rtl", "family": "Iranian", "locale": "fa_IR", "currency": "IRR"},
        # India
        "hi": {"name": "Hindi", "native": "हिन्दी", "direction": "ltr", "family": "Indo-Aryan", "locale": "hi_IN", "currency": "INR"},
        # Southeast Asia
        "th": {"name": "Thai", "native": "ไทย", "direction": "ltr", "family": "Tai", "locale": "th_TH", "currency": "THB"},
        "vi": {"name": "Vietnamese", "native": "Tiếng Việt", "direction": "ltr", "family": "Austroasiatic", "locale": "vi_VN", "currency": "VND"},
        "id": {"name": "Indonesian", "native": "Bahasa Indonesia", "direction": "ltr", "family": "Austronesian", "locale": "id_ID", "currency": "IDR"},
        "ms": {"name": "Malay", "native": "Bahasa Melayu", "direction": "ltr", "family": "Austronesian", "locale": "ms_MY", "currency": "MYR"},
        # Turkic
        "tr": {"name": "Turkish", "native": "Türkçe", "direction": "ltr", "family": "Turkic", "locale": "tr_TR", "currency": "TRY"},
    }

    # Region groups
    REGIONS = {
        "north_america": ["en", "en-GB", "pt-BR"],
        "europe": ["en", "de", "fr", "es", "it", "pt", "ru", "nl", "pl", "tr"],
        "east_asia": ["zh", "zh-TW", "ja", "ko"],
        "southeast_asia": ["th", "vi", "id", "ms"],
        "middle_east": ["ar", "he", "fa", "tr"],
        "south_asia": ["hi"],
    }

    def get_language(self, code: str) -> dict:
        """Get language info"""
        return self.LANGUAGES.get(code, {"name": code, "direction": "ltr", "locale": code})

    def list_languages(self) -> dict:
        """List all languages"""
        return self.LANGUAGES

    def list_by_region(self, region: str) -> list:
        """List languages by region"""
        return self.REGIONS.get(region, [])

    def is_rtl(self, code: str) -> bool:
        """Check if RTL language"""
        return self.get_language(code).get("direction") == "rtl"

    def get_locale(self, code: str) -> str:
        return self.get_language(code).get("locale", code)

    def get_currency(self, code: str) -> str:
        return self.get_language(code).get("currency", "USD")

    def get_family(self, code: str) -> str:
        return self.get_language(code).get("family", "Unknown")

    def validate_code(self, code: str) -> bool:
        """Validate language code"""
        return code in self.LANGUAGES

    def suggest_fallback(self, code: str) -> str:
        """Suggest fallback language"""
        if code in self.LANGUAGES:
            return code
        # extract主language
        main = code.split("-")[0]
        if main in self.LANGUAGES:
            return main
        return "en"
