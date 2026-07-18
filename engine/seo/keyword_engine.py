"""engine/seo/keyword_engine.py — keyword engine

KeywordEngine — keywords研究/密度analyze/competitorkeywords/长尾词
"""

from __future__ import annotations

import re
from collections import Counter
from typing import Any


class KeywordEngine:
    """keyword engine"""

    # 停词
    STOP_WORDS = {
        "en": {"the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for", "of", "with", "by", "from", "as", "is", "was", "are", "were", "be", "been", "being", "have", "has", "had", "do", "does", "did", "will", "would", "could", "should", "may", "might", "must", "shall", "can", "need", "dare", "ought", "used", "it", "its", "they", "them", "their", "we", "us", "our", "you", "your", "he", "him", "his", "she", "her", "i", "me", "my", "this", "that", "these", "those", "what", "which", "who", "when", "where", "why", "how"},
        "zh": {"的", "了", "和", "", "", "我", "有", "他", "这", "", "们", "", "", "上", "大", "为", "和", "国", "地", "", "以", "说", "时", "要", "就", "出", "会", "可", "also", "你", "对", "生", "能", "而", "", "那", "得", "于", "着", "下", "自", "之", "", "过", "发", "后", "作", "里", "", "道", "行", "所"},
    }

    # ----------------------------------------
    # extract
    # ----------------------------------------

    def extract(self, content: str, lang: str = "en", max_count: int = 20) -> list[dict]:
        """从contentextractkeywords"""
        if lang.startswith("zh"):
            return self._extract_chinese(content, max_count)
        return self._extract_english(content, lang, max_count)

    def _extract_english(self, content: str, lang: str, max_count: int) -> list[dict]:
        # 词
        words = re.findall(r"\b[A-Za-z][A-Za-z-]+\b", content.lower())
        stop = self.STOP_WORDS.get(lang, self.STOP_WORDS["en"])

        # filter停词
        filtered = [w for w in words if w not in stop and len(w) > 2]

        # statistics
        counter = Counter(filtered)
        total = sum(counter.values())

        keywords = []
        for word, count in counter.most_common(max_count):
            keywords.append({
                "keyword": word,
                "count": count,
                "density": round((count / total * 100) if total > 0 else 0, 2),
            })
        return keywords

    def _extract_chinese(self, content: str, max_count: int) -> list[dict]:
        # simplify:  2-4 字extract
        stop = self.STOP_WORDS.get("zh", set())
        words = []
        # extract 2 字词
        for i in range(len(content) - 1):
            w = content[i:i+2]
            if all('\u4e00' <= c <= '\u9fff' for c in w) and w not in stop:
                words.append(w)

        counter = Counter(words)
        total = sum(counter.values())

        keywords = []
        for word, count in counter.most_common(max_count):
            keywords.append({
                "keyword": word,
                "count": count,
                "density": round((count / total * 100) if total > 0 else 0, 2),
            })
        return keywords

    # ----------------------------------------
    # 密度analyze
    # ----------------------------------------

    def analyze_density(self, content: str, keywords: list[str], lang: str = "en") -> dict:
        """analyze指定keywords的密度"""
        content_lower = content.lower()
        total_words = len(content_lower.split())

        results = {}
        for kw in keywords:
            count = content_lower.count(kw.lower())
            density = (count / total_words * 100) if total_words > 0 else 0
            results[kw] = {
                "count": count,
                "density": round(density, 2),
                "optimal": 0.5 <= density <= 3.0,
            }

        return {
            "total_words": total_words,
            "keywords": results,
        }

    # ----------------------------------------
    # 长尾词generate
    # ----------------------------------------

    def generate_long_tail(self, base_keyword: str, lang: str = "en") -> list[str]:
        """generate长尾词(placeholder)"""
        modifiers_en = ["best", "top", "cheap", "affordable", "professional", "custom", "industrial", "commercial", "for sale", "near me", "reviews", "guide", "how to", "what is", "vs"]
        modifiers_zh = ["最好", "professional", "定制", "industrial", "商", "价格", "厂家", "应商", "批发", "指南", "推荐", "对比"]

        modifiers = modifiers_zh if lang.startswith("zh") else modifiers_en
        return [f"{m} {base_keyword}" for m in modifiers]

    # ----------------------------------------
    # competitorkeywords
    # ----------------------------------------

    def competitor_analysis(self, competitor_url: str) -> dict:
        """competitorkeywordsanalyze(placeholder)"""
        return {
            "competitor": competitor_url,
            "keywords": [],
            "status": "placeholder",
            "message": "需要actual crawlcompetitorpage进行analyze",
        }

    # ----------------------------------------
    # suggest
    # ----------------------------------------

    def suggest(self, topic: str, lang: str = "en", max_suggestions: int = 10) -> list[str]:
        """keywordssuggest"""
        # based onthemegeneratesuggest
        suggestions = [topic]
        suggestions.extend(self.generate_long_tail(topic, lang))
        return suggestions[:max_suggestions]

    def score_content(self, content: str, target_keywords: list[str], lang: str = "en") -> dict:
        """contentkeywords评"""
        density = self.analyze_density(content, target_keywords, lang)

        score = 100
        issues = []

        for kw, data in density["keywords"].items():
            if data["count"] == 0:
                issues.append(f"keywords '{kw}' 出现")
                score -= 20
            elif not data["optimal"]:
                if data["density"] < 0.5:
                    issues.append(f"keywords '{kw}' 密度过低 ({data['density']}%)")
                    score -= 10
                else:
                    issues.append(f"keywords '{kw}' 密度过高 ({data['density']}%) — 可能堆砌")
                    score -= 15

        # checktitle(simplify)
        first_line = content.split("\n")[0]
        for kw in target_keywords:
            if kw.lower() not in first_line.lower():
                issues.append(f"keywords '{kw}' 出现title")
                score -= 5

        return {
            "score": max(0, score),
            "issues": issues,
            "density": density,
        }
