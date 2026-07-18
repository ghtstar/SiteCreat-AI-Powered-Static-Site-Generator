"""engine/content/content_validator.py — Content Quality Validation

ContentValidator — content quality/SEO/compliance/readability checks
"""

from __future__ import annotations

from typing import Any


class ContentValidator:
    """Content validation engine"""

    # Validation dimensions
    DIMENSIONS = [
        "completeness",    # Completeness
        "seo",             # SEO
        "readability",     # Readability
        "compliance",      # Compliance
        "i18n",            # Multi-language
        "links",           # Links
        "images",          # Images
    ]

    def validate(self, content_type: str, data: dict) -> dict:
        """Comprehensive validation"""
        results = {}
        total_score = 0
        for dim in self.DIMENSIONS:
            method = getattr(self, f"_check_{dim}", None)
            if method:
                result = method(content_type, data)
                results[dim] = result
                total_score += result.get("score", 0)

        avg_score = total_score / len(self.DIMENSIONS)
        return {
            "content_type": content_type,
            "dimensions": results,
            "overall_score": round(avg_score, 1),
            "passed": avg_score >= 70,
            "issues": self._collect_issues(results),
        }

    # ----------------------------------------
    # Completeness
    # ----------------------------------------

    def _check_completeness(self, content_type: str, data: dict) -> dict:
        """Completeness check"""
        required_fields = ["title", "slug", "description", "body"]
        missing = [f for f in required_fields if not data.get(f)]
        score = max(0, 100 - len(missing) * 25)
        return {
            "score": score,
            "missing_fields": missing,
            "issues": [f"Missing required field: {f}" for f in missing],
        }

    # ----------------------------------------
    # SEO
    # ----------------------------------------

    def _check_seo(self, content_type: str, data: dict) -> dict:
        """SEO check"""
        issues = []
        score = 100

        title = data.get("title", "")
        if len(title) < 10:
            issues.append("Title too short (suggest 10-60 characters)")
            score -= 15
        if len(title) > 60:
            issues.append("Title too long (suggest 10-60 characters)")
            score -= 10

        desc = data.get("description", "")
        if len(desc) < 50:
            issues.append("Description too short (suggest 50-160 characters)")
            score -= 15
        if len(desc) > 160:
            issues.append("Description too long (suggest 50-160 characters)")
            score -= 10

        body = data.get("body", "")
        if len(body) < 300:
            issues.append("Body content too short (suggest at least 300 characters)")
            score -= 20

        keywords = data.get("keywords", data.get("tags", []))
        if not keywords:
            issues.append("Missing keywords/tags")
            score -= 10

        return {"score": max(0, score), "issues": issues}

    # ----------------------------------------
    # Readability
    # ----------------------------------------

    def _check_readability(self, content_type: str, data: dict) -> dict:
        """Readability check"""
        body = data.get("body", "")
        issues = []
        score = 100

        if not body:
            return {"score": 0, "issues": ["No body content"]}

        # Paragraph check
        paragraphs = body.split("\n\n")
        if len(paragraphs) < 3:
            issues.append("Too few paragraphs, suggest more")
            score -= 10

        # Sentence length
        sentences = body.replace(". ", ".").replace("! ", "!").replace("? ", "?").split(".")
        long_sentences = [s for s in sentences if len(s.strip()) > 200]
        if long_sentences:
            issues.append(f"{len(long_sentences)} long sentences")
            score -= 15

        # Heading hierarchy
        headings = [line for line in body.split("\n") if line.startswith("#")]
        if len(headings) < 2:
            issues.append("Missing heading hierarchy")
            score -= 10

        return {"score": max(0, score), "issues": issues}

    # ----------------------------------------
    # Compliance
    # ----------------------------------------

    def _check_compliance(self, content_type: str, data: dict) -> dict:
        """Compliance check"""
        issues = []
        score = 100
        body = data.get("body", "")

        # PII detection
        pii_patterns = ["@", "phone", "ID card", "passport"]
        for pattern in pii_patterns:
            if pattern.lower() in body.lower():
                issues.append(f"May contain PII: {pattern}")
                score -= 15

        # Copyright notice
        if "copyright" not in body.lower() and "©" not in body:
            issues.append("Suggest adding copyright notice")
            score -= 5

        return {"score": max(0, score), "issues": issues}

    # ----------------------------------------
    # Multi-language
    # ----------------------------------------

    def _check_i18n(self, content_type: str, data: dict) -> dict:
        """Multi-language check"""
        issues = []
        score = 100

        translations = data.get("translations", {})
        if not translations:
            issues.append("No translation content")
            score -= 30

        return {"score": max(0, score), "issues": issues}

    # ----------------------------------------
    # Links
    # ----------------------------------------

    def _check_links(self, content_type: str, data: dict) -> dict:
        """Link check"""
        issues = []
        score = 100
        body = data.get("body", "")

        # Internal links
        import re
        internal_links = re.findall(r"\[.*?\]\((/.*?)\)", body)
        if len(internal_links) < 2:
            issues.append("Too few internal links")
            score -= 10

        # External links
        external_links = re.findall(r"\[.*?\]\((https?://.*?)\)", body)
        if not external_links:
            issues.append("No external links (suggest adding authoritative sources)")
            score -= 5

        return {"score": max(0, score), "issues": issues, "internal_count": len(internal_links), "external_count": len(external_links)}

    # ----------------------------------------
    # Images
    # ----------------------------------------

    def _check_images(self, content_type: str, data: dict) -> dict:
        """Image check"""
        issues = []
        score = 100

        images = data.get("images", [])
        body = data.get("body", "")

        import re
        body_images = re.findall(r"!\[.*?\]\((.*?)\)", body)
        all_images = images + body_images

        if not all_images:
            issues.append("No image content")
            score -= 20

        # Alt attribute check (simplified)
        images_without_alt = re.findall(r"!\[\]\((.*?)\)", body)
        if images_without_alt:
            issues.append(f"{len(images_without_alt)} images missing alt attribute")
            score -= 10

        return {"score": max(0, score), "issues": issues, "image_count": len(all_images)}

    # ----------------------------------------
    # Helpers
    # ----------------------------------------

    def _collect_issues(self, results: dict) -> list:
        all_issues = []
        for dim, result in results.items():
            for issue in result.get("issues", []):
                all_issues.append({"dimension": dim, "issue": issue})
        return all_issues
