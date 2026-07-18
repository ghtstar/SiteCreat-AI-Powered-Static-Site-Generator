"""engine/accessibility/wcag_validator.py — WCAG accessibilityvalidate器

WCAGValidator — based on WCAG 2.2 standard的accessibilityvalidate
override: Perceivable, Operable, Understandable, Robust
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any


class WCAGValidator:
    """WCAG accessibilityvalidate器"""

    WCAG_LEVELS = ["A", "AA", "AAA"]

    CHECKS = {
        "images_alt": {"level": "A", "description": "图片必须有alternative文本"},
        "buttons_text": {"level": "A", "description": "钮必须有可understand的文本"},
        "links_text": {"level": "A", "description": "链接必须有可understand的文本"},
        "labels_for": {"level": "A", "description": "表单标签必须关联表单element"},
        "headings_structure": {"level": "AA", "description": "title结构必须正确"},
        "color_contrast": {"level": "AA", "description": "color对比度必须满足standard"},
        "keyboard_nav": {"level": "A", "description": "必须support键盘导航"},
        "landmarks": {"level": "A", "description": "page必须有语义化的地标element"},
        "tables_headers": {"level": "A", "description": "表格必须有表头"},
        "aria_roles": {"level": "AA", "description": "ARIA roleuse必须正确"},
        "focus_visible": {"level": "AA", "description": "焦点status必须可见"},
        "form_errors": {"level": "AA", "description": "表单error必须清晰标识"},
    }

    def __init__(self):
        self.results = {
            "summary": {"passed": 0, "failed": 0, "warnings": 0},
            "checks": {},
            "by_level": {"A": {"passed": 0, "failed": 0}, "AA": {"passed": 0, "failed": 0}, "AAA": {"passed": 0, "failed": 0}},
        }

    def validate_file(self, file_path: Path) -> dict:
        """validate单 HTML file"""
        content = file_path.read_text(encoding="utf-8")
        results = {"file": str(file_path), "issues": [], "warnings": [], "passed": []}

        checks = [
            ("images_alt", self._check_images_alt, content, results),
            ("buttons_text", self._check_buttons_text, content, results),
            ("links_text", self._check_links_text, content, results),
            ("labels_for", self._check_labels_for, content, results),
            ("headings_structure", self._check_headings_structure, content, results),
            ("landmarks", self._check_landmarks, content, results),
            ("tables_headers", self._check_tables_headers, content, results),
            ("aria_roles", self._check_aria_roles, content, results),
            ("keyboard_nav", self._check_keyboard_nav, content, results),
        ]

        for check_id, check_func, *args in checks:
            check_func(*args)

        return results

    def validate_directory(self, dir_path: Path) -> dict:
        """validatedirectory的all HTML file"""
        all_results = {"summary": {"passed": 0, "failed": 0, "warnings": 0}, "files": [], "checks": {}}

        for html_file in dir_path.rglob("*.html"):
            file_result = self.validate_file(html_file)
            all_results["files"].append(file_result)
            all_results["summary"]["passed"] += len(file_result["passed"])
            all_results["summary"]["failed"] += len(file_result["issues"])
            all_results["summary"]["warnings"] += len(file_result["warnings"])

            for issue in file_result["issues"]:
                check_id = issue.get("check")
                if check_id not in all_results["checks"]:
                    all_results["checks"][check_id] = {"failed": 0, "details": []}
                all_results["checks"][check_id]["failed"] += 1
                all_results["checks"][check_id]["details"].append(issue)

            for warning in file_result["warnings"]:
                check_id = warning.get("check")
                if check_id not in all_results["checks"]:
                    all_results["checks"][check_id] = {"warnings": 0, "details": []}
                all_results["checks"][check_id]["warnings"] = all_results["checks"][check_id].get("warnings", 0) + 1

            for passed in file_result["passed"]:
                check_id = passed.get("check")
                if check_id not in all_results["checks"]:
                    all_results["checks"][check_id] = {"passed": 0}
                all_results["checks"][check_id]["passed"] = all_results["checks"][check_id].get("passed", 0) + 1

        return all_results

    def _check_images_alt(self, content: str, results: dict):
        imgs = re.findall(r'<img[^>]+>', content, re.IGNORECASE)
        for img in imgs:
            if 'alt=' not in img.lower():
                results["issues"].append({
                    "check": "images_alt",
                    "level": "A",
                    "message": "图片缺少 alt attribute",
                    "element": img[:50] + "..." if len(img) > 50 else img,
                })
            else:
                alt_match = re.search(r'alt="([^"]*)"', img, re.IGNORECASE)
                if alt_match and alt_match.group(1).strip() == "":
                    results["warnings"].append({
                        "check": "images_alt",
                        "level": "A",
                        "message": "图片 alt attribute为空(装饰性图片)",
                    })
                else:
                    results["passed"].append({"check": "images_alt"})

    def _check_buttons_text(self, content: str, results: dict):
        buttons = re.findall(r'<button[^>]*>(.*?)</button>', content, re.IGNORECASE | re.DOTALL)
        for btn in buttons:
            btn_text = re.sub(r'<[^>]+>', '', btn).strip()
            if not btn_text:
                results["issues"].append({
                    "check": "buttons_text",
                    "level": "A",
                    "message": "钮缺少文本content",
                })
            else:
                results["passed"].append({"check": "buttons_text"})

        input_buttons = re.findall(r'<input[^>]+type=["\']button["\'][^>]*>', content, re.IGNORECASE)
        for btn in input_buttons:
            if 'value=' not in btn.lower():
                results["issues"].append({
                    "check": "buttons_text",
                    "level": "A",
                    "message": "input type=button 缺少 value attribute",
                })
            else:
                results["passed"].append({"check": "buttons_text"})

    def _check_links_text(self, content: str, results: dict):
        links = re.findall(r'<a[^>]*href=["\'][^"\']+["\'][^>]*>(.*?)</a>', content, re.IGNORECASE | re.DOTALL)
        for link in links:
            link_text = re.sub(r'<[^>]+>', '', link).strip()
            if not link_text:
                results["issues"].append({
                    "check": "links_text",
                    "level": "A",
                    "message": "链接缺少文本content",
                })
            elif link_text in ["click这里", "click", "更多", "了解更多"]:
                results["warnings"].append({
                    "check": "links_text",
                    "level": "AA",
                    "message": f"链接文本 '{link_text}' not够明确",
                })
            else:
                results["passed"].append({"check": "links_text"})

    def _check_labels_for(self, content: str, results: dict):
        labels = re.findall(r'<label[^>]*>', content, re.IGNORECASE)
        for label in labels:
            if 'for=' not in label.lower():
                results["issues"].append({
                    "check": "labels_for",
                    "level": "A",
                    "message": "label 缺少 for attribute",
                    "element": label[:50] + "..." if len(label) > 50 else label,
                })
            else:
                for_match = re.search(r'for=["\']([^"\']+)["\']', label, re.IGNORECASE)
                if for_match:
                    target_id = for_match.group(1)
                    if f'id="{target_id}"' not in content and f"id='{target_id}'" not in content:
                        results["warnings"].append({
                            "check": "labels_for",
                            "level": "A",
                            "message": f"label 的 for attribute指向notexists的element ID: {target_id}",
                        })
                    else:
                        results["passed"].append({"check": "labels_for"})

    def _check_headings_structure(self, content: str, results: dict):
        headings = re.findall(r'<h([1-6])[^>]*>', content, re.IGNORECASE)
        if not headings:
            results["warnings"].append({
                "check": "headings_structure",
                "level": "AA",
                "message": "page缺少title",
            })
            return

        levels = sorted(set(headings))
        if '1' not in headings:
            results["issues"].append({
                "check": "headings_structure",
                "level": "AA",
                "message": "page缺少 h1 title",
            })
        else:
            results["passed"].append({"check": "headings_structure"})

        prev_level = 0
        for h in headings:
            level = int(h)
            if level > prev_level + 1:
                results["warnings"].append({
                    "check": "headings_structure",
                    "level": "AA",
                    "message": f"title层级跳跃: h{prev_level} 直接跳 h{level}",
                })
            prev_level = level

    def _check_landmarks(self, content: str, results: dict):
        landmarks = re.findall(r'<(header|footer|nav|main|aside|section|article)[^>]*>', content, re.IGNORECASE)
        if 'main' not in landmarks:
            results["issues"].append({
                "check": "landmarks",
                "level": "A",
                "message": "page缺少 main 地标element",
            })
        else:
            results["passed"].append({"check": "landmarks"})

        if 'nav' not in landmarks and len(landmarks) > 0:
            results["warnings"].append({
                "check": "landmarks",
                "level": "AA",
                "message": "suggestadd nav 地标element于导航",
            })

    def _check_tables_headers(self, content: str, results: dict):
        tables = re.findall(r'<table[^>]*>(.*?)</table>', content, re.IGNORECASE | re.DOTALL)
        for table in tables:
            if '<th' not in table.lower():
                results["issues"].append({
                    "check": "tables_headers",
                    "level": "A",
                    "message": "表格缺少表头 (th)",
                })
            else:
                results["passed"].append({"check": "tables_headers"})

    def _check_aria_roles(self, content: str, results: dict):
        aria_roles = re.findall(r'role=["\']([^"\']+)["\']', content, re.IGNORECASE)
        invalid_roles = [r for r in aria_roles if r not in ['banner', 'navigation', 'main', 'contentinfo', 'search', 'complementary', 'form', 'article', 'region']]
        if invalid_roles:
            results["warnings"].append({
                "check": "aria_roles",
                "level": "AA",
                "message": f"use了not推荐的 ARIA role: {', '.join(set(invalid_roles))}",
            })
        else:
            results["passed"].append({"check": "aria_roles"})

    def _check_keyboard_nav(self, content: str, results: dict):
        if 'tabindex=' in content.lower():
            tabindex_values = re.findall(r'tabindex=["\'](-?\d+)["\']', content, re.IGNORECASE)
            for val in tabindex_values:
                if int(val) < 0 and int(val) != -1:
                    results["warnings"].append({
                        "check": "keyboard_nav",
                        "level": "A",
                        "message": f"tabindex 值 {val} 效(应为 0, -1 正)",
                    })

        if '<button' in content.lower() or '<a href=' in content.lower():
            results["passed"].append({"check": "keyboard_nav"})
        elif '<input' in content.lower():
            results["passed"].append({"check": "keyboard_nav"})