"""engine/content/content_validator.py — content质量validate

ContentValidator — content质量/SEO/compliance/可读性check
"""

from __future__ import annotations

from typing import Any


class ContentValidator:
    """content validation器"""

    # validate维度
    DIMENSIONS = [
        "completeness",    # 完整性
        "seo",             # SEO
        "readability",     # 可读性
        "compliance",      # compliance
        "i18n",            # 多language
        "links",           # 链接
        "images",          # 图片
    ]

    def validate(self, content_type: str, data: dict) -> dict:
        """全面validate"""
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
    # 完整性
    # ----------------------------------------

    def _check_completeness(self, content_type: str, data: dict) -> dict:
        """完整性check"""
        required_fields = ["title", "slug", "description", "body"]
        missing = [f for f in required_fields if not data.get(f)]
        score = max(0, 100 - len(missing) * 25)
        return {
            "score": score,
            "missing_fields": missing,
            "issues": [f"缺少必填字段: {f}" for f in missing],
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
            issues.append("title过短(suggest 10-60 字符)")
            score -= 15
        if len(title) > 60:
            issues.append("title过长(suggest 10-60 字符)")
            score -= 10

        desc = data.get("description", "")
        if len(desc) < 50:
            issues.append("description过短(suggest 50-160 字符)")
            score -= 15
        if len(desc) > 160:
            issues.append("description过长(suggest 50-160 字符)")
            score -= 10

        body = data.get("body", "")
        if len(body) < 300:
            issues.append("正文content过少(suggest至少 300 字符)")
            score -= 20

        keywords = data.get("keywords", data.get("tags", []))
        if not keywords:
            issues.append("缺少keywords/标签")
            score -= 10

        return {"score": max(0, score), "issues": issues}

    # ----------------------------------------
    # 可读性
    # ----------------------------------------

    def _check_readability(self, content_type: str, data: dict) -> dict:
        """可读性check"""
        body = data.get("body", "")
        issues = []
        score = 100

        if not body:
            return {"score": 0, "issues": ["正文content"]}

        # 段落check
        paragraphs = body.split("\n\n")
        if len(paragraphs) < 3:
            issues.append("段落过少, suggest段")
            score -= 10

        # 句长度
        sentences = body.replace(". ", ".").replace("! ", "!").replace("? ", "?").split(".")
        long_sentences = [s for s in sentences if len(s.strip()) > 200]
        if long_sentences:
            issues.append(f"{len(long_sentences)} 过长句")
            score -= 15

        # title层级
        headings = [line for line in body.split("\n") if line.startswith("#")]
        if len(headings) < 2:
            issues.append("缺少title层级结构")
            score -= 10

        return {"score": max(0, score), "issues": issues}

    # ----------------------------------------
    # compliance
    # ----------------------------------------

    def _check_compliance(self, content_type: str, data: dict) -> dict:
        """compliancecheck"""
        issues = []
        score = 100
        body = data.get("body", "")

        # PII detect
        pii_patterns = ["@", "phone", "身份证", "passport"]
        for pattern in pii_patterns:
            if pattern.lower() in body.lower():
                issues.append(f"可能include PII: {pattern}")
                score -= 15

        # copyright notice
        if "copyright" not in body.lower() and "©" not in body:
            issues.append("suggestaddcopyright notice")
            score -= 5

        return {"score": max(0, score), "issues": issues}

    # ----------------------------------------
    # 多language
    # ----------------------------------------

    def _check_i18n(self, content_type: str, data: dict) -> dict:
        """多languagecheck"""
        issues = []
        score = 100

        translations = data.get("translations", {})
        if not translations:
            issues.append("translationcontent")
            score -= 30

        return {"score": max(0, score), "issues": issues}

    # ----------------------------------------
    # 链接
    # ----------------------------------------

    def _check_links(self, content_type: str, data: dict) -> dict:
        """链接check"""
        issues = []
        score = 100
        body = data.get("body", "")

        # 内部链接
        import re
        internal_links = re.findall(r"\[.*?\]\((/.*?)\)", body)
        if len(internal_links) < 2:
            issues.append("内部链接过少")
            score -= 10

        # 部链接
        external_links = re.findall(r"\[.*?\]\((https?://.*?)\)", body)
        if not external_links:
            issues.append("部链接(suggestadd权威source)")
            score -= 5

        return {"score": max(0, score), "issues": issues, "internal_count": len(internal_links), "external_count": len(external_links)}

    # ----------------------------------------
    # 图片
    # ----------------------------------------

    def _check_images(self, content_type: str, data: dict) -> dict:
        """图片check"""
        issues = []
        score = 100

        images = data.get("images", [])
        body = data.get("body", "")

        import re
        body_images = re.findall(r"!\[.*?\]\((.*?)\)", body)
        all_images = images + body_images

        if not all_images:
            issues.append("图片content")
            score -= 20

        # alt attributecheck(simplify)
        images_without_alt = re.findall(r"!\[\]\((.*?)\)", body)
        if images_without_alt:
            issues.append(f"{len(images_without_alt)} 张图片缺少 alt attribute")
            score -= 10

        return {"score": max(0, score), "issues": issues, "image_count": len(all_images)}

    # ----------------------------------------
    # helper
    # ----------------------------------------

    def _collect_issues(self, results: dict) -> list:
        all_issues = []
        for dim, result in results.items():
            for issue in result.get("issues", []):
                all_issues.append({"dimension": dim, "issue": issue})
        return all_issues
