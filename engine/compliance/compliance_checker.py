"""engine/compliance/compliance_checker.py — compliancecheck器

ComplianceChecker — GDPR/CCPA/PIPL compliance + PII scan
"""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any, Optional


class ComplianceChecker:
    """compliancecheck器"""

    # 法规
    REGULATIONS = {
        "gdpr": {"name": "GDPR", "region": "EU", "requires_consent": True, "right_to_erasure": True},
        "ccpa": {"name": "California Consumer Privacy Act", "region": "US-CA", "requires_consent": False, "right_to_erasure": True},
        "pipl": {"name": "人infoprotect法", "region": "CN", "requires_consent": True, "right_to_erasure": True},
        "lgpd": {"name": "Lei Geral de Proteção de Dados", "region": "BR", "requires_consent": True, "right_to_erasure": True},
        "apa": {"name": "Act on Protection of Personal Information", "region": "JP", "requires_consent": True, "right_to_erasure": True},
    }

    # PII mode
    PII_PATTERNS = {
        "email": r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
        "phone_us": r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b',
        "phone_intl": r'\+\d{1,3}[-.\s]?\d{1,14}',
        "ssn_us": r'\b\d{3}-\d{2}-\d{4}\b',
        "passport": r'\b[A-Z]\d{8}\b',
        "credit_card": r'\b(?:\d[ -]*?){13,16}\b',
        "ip_address": r'\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b',
        "chinese_id": r'\b\d{17}[\dXx]\b',
        "zipcode_us": r'\b\d{5}(?:-\d{4})?\b',
    }

    def __init__(self, target_regulations: list[str] | None = None):
        self.target_regulations = target_regulations or ["gdpr", "ccpa", "pipl"]

    # ----------------------------------------
    # compliancescan
    # ----------------------------------------

    def scan(self, content: str, content_type: str = "page") -> dict:
        """compliancescan"""
        results = {
            "content_type": content_type,
            "scanned_at": datetime.now().isoformat(timespec="seconds"),
            "pii_detected": [],
            "compliance_issues": [],
            "regulations": {},
        }

        # PII scan
        pii_results = self.scan_pii(content)
        results["pii_detected"] = pii_results

        # 各法规check
        for reg in self.target_regulations:
            reg_info = self.REGULATIONS.get(reg)
            if reg_info:
                results["regulations"][reg] = self._check_regulation(content, reg, reg_info, pii_results)

        # comprehensivecompliance
        results["compliance_score"] = self._calculate_score(results)
        results["compliant"] = results["compliance_score"] >= 80 and len(pii_results) == 0

        return results

    def scan_pii(self, content: str) -> list[dict]:
        """scan PII"""
        detected = []
        for pii_type, pattern in self.PII_PATTERNS.items():
            matches = re.finditer(pattern, content)
            for match in matches:
                detected.append({
                    "type": pii_type,
                    "value": match.group(),
                    "position": match.start(),
                    "severity": self._pii_severity(pii_type),
                })
        return detected

    def _check_regulation(self, content: str, reg: str, reg_info: dict, pii: list) -> dict:
        """check单法规compliance"""
        issues = []

        # 同意机制
        if reg_info["requires_consent"]:
            if "cookie consent" not in content.lower() and "consent" not in content.lower():
                issues.append("缺少同意机制(cookie consent)")

        # 隐私政策链接
        if "privacy policy" not in content.lower() and "privacy" not in content.lower():
            issues.append("缺少隐私政策链接")

        # data主体权利
        if reg_info["right_to_erasure"]:
            if "delete" not in content.lower() and "erasure" not in content.lower():
                issues.append("声明datadelete权利")

        # PII process
        if pii:
            issues.append(f"detect {len(pii)}  PII — 需要明确告知")

        # 法规特定check
        if reg == "gdpr":
            if "lawful basis" not in content.lower():
                issues.append("缺少 GDPR 合法base声明")
        if reg == "ccpa":
            if "do not sell" not in content.lower():
                issues.append("缺少 CCPA 'Do Not Sell' 链接")
        if reg == "pipl":
            if "人info" not in content:
                issues.append("缺少Chinese人infoprotect声明")

        return {
            "regulation": reg,
            "name": reg_info["name"],
            "region": reg_info["region"],
            "compliant": len(issues) == 0,
            "issues": issues,
        }

    # ----------------------------------------
    # Cookie 同意
    # ----------------------------------------

    def generate_cookie_consent(self, regulation: str = "gdpr") -> dict:
        """generate cookie 同意configuration"""
        return {
            "regulation": regulation,
            "position": "bottom",
            "layout": "banner",
            "options": {
                "necessary": {"required": True, "description": "必要的 cookie"},
                "analytics": {"required": False, "description": "analyze cookie"},
                "marketing": {"required": False, "description": "营销 cookie"},
            },
            "text": {
                "title": "We value your privacy",
                "message": "We use cookies to enhance your browsing experience, serve personalized content, and analyze our traffic.",
                "accept": "Accept all",
                "reject": "Reject all",
                "customize": "Customize",
            },
            "policy_url": "/privacy-policy",
        }

    # ----------------------------------------
    # 隐私政策generate
    # ----------------------------------------

    def generate_privacy_policy(self, regulation: str = "gdpr", company_name: str = "Company") -> str:
        """generate隐私政策"""
        templates = {
            "gdpr": f"""# Privacy Policy

**Last updated:** {datetime.now().strftime('%Y-%m-%d')}

## 1. Introduction
{company_name} ("we", "us", or "our") is committed to protecting your personal data...

## 2. Data We Collect
- Personal identifiers (name, email)
- Usage data (IP address, browser type)
- Cookie data

## 3. Lawful Basis for Processing (GDPR)
We process your personal data under the following lawful bases:
- Consent
- Contractual necessity
- Legitimate interests

## 4. Your Rights (GDPR)
- Right to access
- Right to rectification
- Right to erasure
- Right to restrict processing
- Right to data portability
- Right to object

## 5. Contact
For privacy inquiries: privacy@{company_name.lower()}.com
""",
            "ccpa": f"""# Privacy Policy (California)

**Last updated:** {datetime.now().strftime('%Y-%m-%d')}

## California Consumer Privacy Act (CCPA) Notice

## 1. Information We Collect
...

## 2. Your California Privacy Rights
- Right to know
- Right to delete
- Right to opt-out of sale
- Right to non-discrimination

## 3. Do Not Sell My Personal Information
We do not sell your personal information.

## 4. Contact
1-800-xxx-xxxx
""",
            "pipl": f"""# 隐私政策

**lastupdate: ** {datetime.now().strftime('%Y-%m-%d')}

## 一, 引言
{company_name}(以下简称"我们")致力于protect您的人info...

## 二, 我们收集的info
- 人身份info(姓名, electronics邮件)
- usedata(IP 地址, 浏览器type)

## 三, 人infoprocess目的
- provide service
- 改进user体验
- 履行法律义务

## 四, 您的权利
- query, copy权
- 更正, 补充权
- delete权
- 撤回同意权

## 五, 联系我们
privacy@{company_name.lower()}.com
""",
        }
        return templates.get(regulation, templates["gdpr"])

    # ----------------------------------------
    # helper
    # ----------------------------------------

    def _pii_severity(self, pii_type: str) -> str:
        severities = {
            "ssn_us": "critical",
            "credit_card": "critical",
            "chinese_id": "critical",
            "passport": "high",
            "email": "medium",
            "phone_us": "medium",
            "phone_intl": "medium",
            "ip_address": "low",
            "zipcode_us": "low",
        }
        return severities.get(pii_type, "medium")

    def _calculate_score(self, results: dict) -> int:
        """calculatecompliance"""
        score = 100
        # PII 
        for pii in results["pii_detected"]:
            if pii["severity"] == "critical":
                score -= 30
            elif pii["severity"] == "high":
                score -= 20
            elif pii["severity"] == "medium":
                score -= 10
            else:
                score -= 5

        # 法规issue
        for reg, data in results["regulations"].items():
            for issue in data.get("issues", []):
                score -= 5

        return max(0, score)

    def list_regulations(self) -> dict:
        """listsupport的法规"""
        return self.REGULATIONS
