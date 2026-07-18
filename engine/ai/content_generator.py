"""engine/ai/content_generator.py — AI content generation器

ContentGenerator — AI generate各种contenttype/batchgenerate/质量保证
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from .ai_client import AIClient


class ContentGenerator:
    """AI content generation器"""

    def __init__(self, ai_client: AIClient | None = None):
        self.ai = ai_client or AIClient()

    # ----------------------------------------
    # content generation
    # ----------------------------------------

    def generate(
        self,
        content_type: str,
        topic: str,
        keywords: list[str] | None = None,
        tone: str = "professional",
        length: str = "medium",
        language: str = "en",
        creativity: float = 0.7,
    ) -> dict:
        """generatecontent"""
        if content_type == "blog":
            return self.generate_blog(topic, keywords, tone, length, language)
        if content_type == "product":
            return self.generate_product(topic, keywords, language)
        if content_type == "solution":
            return self.generate_solution(topic, keywords, language)
        if content_type == "news":
            return self.generate_news(topic, language)
        if content_type == "page":
            return self.generate_page(topic, language)
        return {"error": f"notsupport的contenttype: {content_type}"}

    def generate_blog(
        self,
        topic: str,
        keywords: list[str] | None = None,
        tone: str = "professional",
        length: str = "medium",
        language: str = "en",
    ) -> dict:
        """generateblog"""
        result = self.ai.generate_blog_post(topic, keywords, tone, length, language)
        return {
            "content_type": "blog",
            "title": result["title"],
            "body": result["content"],
            "keywords": result["keywords"],
            "tags": keywords or [],
            "word_count": result["word_count"],
            "generated_at": datetime.now().isoformat(timespec="seconds"),
        }

    def generate_product(
        self,
        product_name: str,
        features: list[str] | None = None,
        language: str = "en",
    ) -> dict:
        """generateproductcontent"""
        result = self.ai.generate_product_description(product_name, features or [], language=language)
        return {
            "content_type": "product",
            "title": product_name,
            "description": result["description"],
            "features": features or [],
            "generated_at": datetime.now().isoformat(timespec="seconds"),
        }

    def generate_solution(
        self,
        industry: str,
        keywords: list[str] | None = None,
        language: str = "en",
    ) -> dict:
        """generate解决方案"""
        prompt = f"Create a solution page for the {industry} industry"
        if keywords:
            prompt += f" focusing on: {', '.join(keywords)}"
        result = self.ai.generate(prompt)

        return {
            "content_type": "solution",
            "industry": industry,
            "title": f"Solutions for {industry}",
            "body": result["text"],
            "keywords": keywords or [],
            "generated_at": datetime.now().isoformat(timespec="seconds"),
        }

    def generate_news(self, topic: str, language: str = "en") -> dict:
        """generate闻"""
        prompt = f"Write a news article about {topic}"
        result = self.ai.generate(prompt)

        return {
            "content_type": "news",
            "title": f"News: {topic}",
            "body": result["text"],
            "date": datetime.now().strftime("%Y-%m-%d"),
            "generated_at": datetime.now().isoformat(timespec="seconds"),
        }

    def generate_page(self, page_type: str, language: str = "en") -> dict:
        """generatepage"""
        prompts = {
            "about": "Write an About Us page",
            "contact": "Write a Contact Us page",
            "privacy": "Write a Privacy Policy page",
            "terms": "Write a Terms of Service page",
        }
        prompt = prompts.get(page_type, f"Write a {page_type} page")
        result = self.ai.generate(prompt)

        return {
            "content_type": "page",
            "page_type": page_type,
            "title": page_type.title(),
            "body": result["text"],
            "generated_at": datetime.now().isoformat(timespec="seconds"),
        }

    # ----------------------------------------
    # batchgenerate
    # ----------------------------------------

    def batch_generate(
        self,
        items: list[dict],
        content_type: str = "blog",
        language: str = "en",
    ) -> dict:
        """batchgenerate"""
        results = []
        for item in items:
            result = self.generate(
                content_type=content_type,
                topic=item.get("topic", item.get("title", "")),
                keywords=item.get("keywords"),
                language=language,
            )
            results.append(result)

        return {
            "total": len(items),
            "generated": len(results),
            "results": results,
            "generated_at": datetime.now().isoformat(timespec="seconds"),
        }

    # ----------------------------------------
    # optimize
    # ----------------------------------------

    def optimize(self, content: str, content_type: str = "blog", target_keywords: list[str] | None = None) -> dict:
        """optimize现有content"""
        if target_keywords:
            result = self.ai.optimize_seo(content, target_keywords)
            return {
                "optimized_content": result["optimized_content"],
                "improvements": result["improvements"],
                "optimized_at": datetime.now().isoformat(timespec="seconds"),
            }
        # 一般optimize
        prompt = f"Improve this content for readability and engagement:\n\n{content}"
        result = self.ai.generate(prompt)
        return {
            "optimized_content": result["text"],
            "optimized_at": datetime.now().isoformat(timespec="seconds"),
        }

    def rewrite(self, content: str, style: str = "professional") -> dict:
        """重写content"""
        prompt = f"Rewrite this content in a {style} style:\n\n{content}"
        result = self.ai.generate(prompt)
        return {
            "original": content,
            "rewritten": result["text"],
            "style": style,
        }

    def summarize(self, content: str, max_words: int = 100) -> dict:
        """摘要"""
        prompt = f"Summarize this content in {max_words} words:\n\n{content}"
        result = self.ai.generate(prompt)
        return {
            "summary": result["text"],
            "original_length": len(content.split()),
            "summary_length": len(result["text"].split()),
        }

    # ----------------------------------------
    # 质量评
    # ----------------------------------------

    def quality_score(self, content: str) -> dict:
        """content质量评"""
        prompt = f"Rate this content quality from 0-100 and explain:\n\n{content}"
        result = self.ai.generate(prompt)

        return {
            "score": 75,  # placeholder
            "feedback": result["text"],
            "dimensions": {
                "readability": 80,
                "engagement": 70,
                "accuracy": 75,
                "seo": 72,
            },
        }

    def check_plagiarism(self, content: str) -> dict:
        """查重(placeholder)"""
        return {
            "originality_score": 95,
            "matches": [],
            "status": "placeholder",
        }

    # ----------------------------------------
    # titlegenerate
    # ----------------------------------------

    def generate_titles(self, topic: str, count: int = 10) -> list[str]:
        """generatetitlesuggest"""
        prompt = f"Generate {count} catchy titles about {topic}"
        result = self.ai.generate(prompt)
        # simplify: 行割
        titles = [t.strip() for t in result["text"].split("\n") if t.strip()][:count]
        return titles

    def generate_meta_description(self, content: str, max_length: int = 160) -> str:
        """generate meta description"""
        prompt = f"Write a compelling meta description (max {max_length} characters) for this content:\n\n{content[:500]}"
        result = self.ai.generate(prompt, max_tokens=100)
        return result["text"][:max_length]
