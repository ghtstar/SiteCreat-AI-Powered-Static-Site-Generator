"""engine/design/style_optimizer.py — styleoptimize器

StyleOptimizer — CSS optimize/compress/去重/performanceoptimize
"""

from __future__ import annotations

import re
from typing import Any


class StyleOptimizer:
    """styleoptimize器"""

    def __init__(self):
        pass

    # ----------------------------------------
    # compress
    # ----------------------------------------

    def minify(self, css: str) -> str:
        """compress CSS"""
        # remove注释
        css = re.sub(r'/\*.*?\*/', '', css, flags=re.DOTALL)
        # remove空白
        css = re.sub(r'\s+', ' ', css)
        # remove号前空白
        css = re.sub(r'\s*;\s*', ';', css)
        # remove冒号后空白
        css = re.sub(r':\s*', ':', css)
        # remove大括号周围空白
        css = re.sub(r'\s*{\s*', '{', css)
        css = re.sub(r'\s*}\s*', '}', css)
        # remove末尾号
        css = re.sub(r';}', '}', css)
        return css.strip()

    # ----------------------------------------
    # 去重
    # ----------------------------------------

    def deduplicate(self, css: str) -> str:
        """去重 CSS rule"""
        # extractall rules块
        rules = re.findall(r'([^{}]+)\{([^{}]+)\}', css)

        # 选择器组
        selector_map: dict[str, list[str]] = {}
        for selector, declarations in rules:
            selector = selector.strip()
            if selector not in selector_map:
                selector_map[selector] = []
            for decl in declarations.split(';'):
                decl = decl.strip()
                if decl and decl not in selector_map[selector]:
                    selector_map[selector].append(decl)

        # 重建 CSS
        result = []
        for selector, decls in selector_map.items():
            result.append(f"{selector} {{ {'; '.join(decls)}; }}")

        return "\n".join(result)

    # ----------------------------------------
    # performanceoptimize
    # ----------------------------------------

    def optimize_for_performance(self, css: str) -> dict:
        """performanceoptimize"""
        original_size = len(css)
        issues = []

        # 1. check @import(应该避免)
        imports = re.findall(r'@import\s+[\'"]([^\'"]+)[\'"]', css)
        if imports:
            issues.append({
                "severity": "high",
                "issue": f"use @import ({len(imports)} ) — 应改 <link>",
                "fix": "替换 @import 为 HTML <link> 标签",
            })

        # 2. check通配符选择器
        universal_selectors = re.findall(r'\*\s*\{', css)
        if universal_selectors:
            issues.append({
                "severity": "medium",
                "issue": f"use通配符选择器 ({len(universal_selectors)} ) — performance较差",
                "fix": "避免use * 选择器",
            })

        # 3. check过深的选择器
        deep_selectors = re.findall(r'(\S+\s+){4,}\S+\s*\{', css)
        if deep_selectors:
            issues.append({
                "severity": "medium",
                "issue": f"选择器嵌套过深 ({len(deep_selectors)} )",
                "fix": "减少选择器嵌套层级(suggestnot超过 3 层)",
            })

        # 4. check !important
        importants = css.count('!important')
        if importants > 10:
            issues.append({
                "severity": "low",
                "issue": f"过多 !important ({importants} )",
                "fix": "减少 !important use, optimize选择器特异性",
            })

        # 5. check重复attribute
        rules = re.findall(r'([^{}]+)\{([^{}]+)\}', css)
        duplicate_count = 0
        for selector, decls in rules:
            properties = re.findall(r'([\w-]+):', decls)
            if len(properties) != len(set(properties)):
                duplicate_count += 1
        if duplicate_count:
            issues.append({
                "severity": "low",
                "issue": f"{duplicate_count} rule有重复attribute",
                "fix": "remove重复的attribute声明",
            })

        # 6. check空rule
        empty_rules = re.findall(r'[^{}]+\{\s*\}', css)
        if empty_rules:
            issues.append({
                "severity": "medium",
                "issue": f"{len(empty_rules)} 空rule",
                "fix": "delete空rule",
            })

        # 7. compress
        minified = self.minify(css)
        minified_size = len(minified)
        reduction = ((original_size - minified_size) / original_size * 100) if original_size > 0 else 0

        return {
            "original_size": original_size,
            "minified_size": minified_size,
            "reduction_percent": round(reduction, 1),
            "issues": issues,
            "optimized_css": minified,
        }

    # ----------------------------------------
    # sort
    # ----------------------------------------

    def sort_properties(self, css: str) -> str:
        """sort CSS attribute"""
        # attributepriority级order
        order = [
            "position", "top", "right", "bottom", "left", "z-index",
            "display", "flex", "flex-direction", "flex-wrap", "justify-content", "align-items", "align-content", "align-self", "flex-grow", "flex-shrink", "flex-basis", "gap",
            "grid", "grid-template", "grid-template-columns", "grid-template-rows", "grid-area",
            "width", "min-width", "max-width", "height", "min-height", "max-height",
            "margin", "margin-top", "margin-right", "margin-bottom", "margin-left",
            "padding", "padding-top", "padding-right", "padding-bottom", "padding-left",
            "border", "border-radius",
            "background", "background-color", "background-image",
            "color", "font", "font-family", "font-size", "font-weight", "line-height", "text-align", "text-decoration",
            "opacity", "visibility",
            "overflow", "transform", "transition", "animation",
            "cursor",
        ]

        def get_priority(prop: str) -> int:
            if prop in order:
                return order.index(prop)
            return len(order)

        rules = re.findall(r'([^{}]+)\{([^{}]+)\}', css)
        result = []
        for selector, decls in rules:
            selector = selector.strip()
            declarations = [d.strip() for d in decls.split(';') if d.strip()]
            # sort
            declarations.sort(key=lambda d: get_priority(d.split(':')[0]))
            result.append(f"{selector} {{ {'; '.join(declarations)}; }}")

        return "\n".join(result)

    # ----------------------------------------
    # auto前缀
    # ----------------------------------------

    def add_vendor_prefixes(self, css: str) -> str:
        """add浏览器前缀"""
        prefix_map = {
            "transform": ["-webkit-transform", "-ms-transform"],
            "transition": ["-webkit-transition"],
            "animation": ["-webkit-animation"],
            "flex": ["-webkit-flex", "-ms-flex"],
            "flex-direction": ["-webkit-flex-direction"],
            "grid-template-columns": ["-ms-grid-template-columns"],
            "appearance": ["-webkit-appearance", "-moz-appearance"],
            "user-select": ["-webkit-user-select", "-moz-user-select", "-ms-user-select"],
            "backdrop-filter": ["-webkit-backdrop-filter"],
            "clip-path": ["-webkit-clip-path"],
            "text-size-adjust": ["-webkit-text-size-adjust", "-moz-text-size-adjust", "-ms-text-size-adjust"],
        }

        for prop, prefixes in prefix_map.items():
            # 为eachattributeadd前缀
            pattern = rf'(?<![-\w]){re.escape(prop)}:'
            matches = re.finditer(pattern, css)
            offset = 0
            for match in matches:
                # 找完整声明
                start = match.start() + offset
                end = css.find(';', start)
                if end == -1:
                    end = css.find('}', start)
                if end == -1:
                    continue
                declaration = css[start:end]
                # build前缀version
                prefixed = " ".join(declaration.replace(prop, p) for p in prefixes)
                css = css[:start] + prefixed + " " + css[start:]
                offset += len(prefixed) + 1

        return css

    # ----------------------------------------
    # use CSS
    # ----------------------------------------

    def find_unused(self, css: str, html: str) -> dict:
        """查找use的 CSS"""
        # extractall选择器
        rules = re.findall(r'([^{}]+)\{([^{}]+)\}', css)
        unused = []
        used = []

        for selector, _ in rules:
            selector = selector.strip()
            # simplify: 只check和 ID
            classes = re.findall(r'\.([\w-]+)', selector)
            ids = re.findall(r'#([\w-]+)', selector)

            is_used = False
            for cls in classes:
                if f'class="{cls}"' in html or f'class="{cls} ' in html or f' {cls}"' in html or f' {cls} ' in html:
                    is_used = True
                    break
            if not is_used:
                for id_name in ids:
                    if f'id="{id_name}"' in html:
                        is_used = True
                        break
            # 标签选择器
            if not is_used and not classes and not ids:
                tags = re.findall(r'^(\w+)', selector)
                for tag in tags:
                    if f'<{tag}' in html:
                        is_used = True
                        break

            if is_used:
                used.append(selector)
            else:
                unused.append(selector)

        return {
            "total": len(rules),
            "used": len(used),
            "unused": len(unused),
            "unused_selectors": unused[:20],  # 只显示前 20 
        }

    # ----------------------------------------
    # 评
    # ----------------------------------------

    def score(self, css: str) -> dict:
        """CSS 质量评"""
        result = self.optimize_for_performance(css)
        score = 100

        for issue in result["issues"]:
            if issue["severity"] == "high":
                score -= 20
            elif issue["severity"] == "medium":
                score -= 10
            else:
                score -= 5

        return {
            "score": max(0, score),
            "size": result["original_size"],
            "minified_size": result["minified_size"],
            "issues": result["issues"],
            "reduction_potential": result["reduction_percent"],
        }
