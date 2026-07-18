"""engine/design/responsive_optimizer.py — response式optimize器

ResponsiveOptimizer — movepriority/断点optimize/流体排版/触摸optimize
"""

from __future__ import annotations

import re
from typing import Any


class ResponsiveOptimizer:
    """response式optimize器"""

    # standard断点
    BREAKPOINTS = {
        "xs": 0,        # move竖屏
        "sm": 576,      # move横屏
        "md": 768,      # 平板
        "lg": 992,      # 桌面
        "xl": 1200,     # 大屏
        "xxl": 1400,    # 超大屏
    }

    # 触摸target最小尺寸(WCAG)
    MIN_TOUCH_SIZE = 44  # px

    def __init__(self):
        pass

    # ----------------------------------------
    # 断点generate
    # ----------------------------------------

    def generate_media_queries(self, rules: dict) -> str:
        """generate媒体query CSS"""
        css = []

        # mobile-first order
        for bp_name in ["xs", "sm", "md", "lg", "xl", "xxl"]:
            if bp_name in rules:
                bp_rules = rules[bp_name]
                min_width = self.BREAKPOINTS[bp_name]

                if min_width == 0:
                    # basestyle(movepriority)
                    for selector, props in bp_rules.items():
                        declarations = "; ".join(f"{k}: {v}" for k, v in props.items())
                        css.append(f"{selector} {{ {declarations}; }}")
                else:
                    # 媒体query
                    css.append(f"@media (min-width: {min_width}px) {{")
                    for selector, props in bp_rules.items():
                        declarations = "; ".join(f"{k}: {v}" for k, v in props.items())
                        css.append(f"  {selector} {{ {declarations}; }}")
                    css.append("}")

        return "\n".join(css)

    # ----------------------------------------
    # 流体排版
    # ----------------------------------------

    def generate_fluid_typography(
        self,
        min_size: float = 16,
        max_size: float = 24,
        min_viewport: int = 320,
        max_viewport: int = 1200,
    ) -> str:
        """generate流体排版 CSS(clamp)"""
        # use clamp() 实现流体字号
        return f"""html {{
    font-size: clamp({min_size}px, {min_size}px + ({max_size - min_size}) * ((100vw - {min_viewport}px) / ({max_viewport} - {min_viewport})), {max_size}px);
}}"""

    def generate_fluid_spacing(
        self,
        property_name: str = "padding",
        min_size: float = 1,
        max_size: float = 4,
        unit: str = "rem",
    ) -> str:
        """generate流体间距"""
        return f"""{property_name}: clamp({min_size}{unit}, {min_size}{unit} + {max_size - min_size}{unit} * (100vw - 320px) / 880), {max_size}{unit});"""

    # ----------------------------------------
    # 触摸optimize
    # ----------------------------------------

    def check_touch_targets(self, html: str) -> dict:
        """check触摸target尺寸"""
        # 查找钮和链接
        buttons = re.findall(r'<button[^>]*>(.*?)</button>', html, re.DOTALL)
        links = re.findall(r'<a[^>]*>(.*?)</a>', html, re.DOTALL)

        issues = []
        # simplifycheck: 查找内联style的尺寸
        for match in re.finditer(r'<(?:button|a)[^>]*style="([^"]*)"[^>]*>', html):
            style = match.group(1)
            if "width" in style or "height" in style:
                # extract size
                sizes = re.findall(r'(?:width|height):\s*(\d+)px', style)
                for size in sizes:
                    if int(size) < self.MIN_TOUCH_SIZE:
                        issues.append(f"触摸target过小: {size}px (最小 {self.MIN_TOUCH_SIZE}px)")

        return {
            "issues": issues,
            "min_size": self.MIN_TOUCH_SIZE,
            "checked_elements": len(buttons) + len(links),
        }

    def optimize_touch(self, css: str) -> str:
        """optimize触摸target"""
        # add最小触摸尺寸
        addition = f"""
/* 触摸optimize */
button, a {{
    min-width: {self.MIN_TOUCH_SIZE}px;
    min-height: {self.MIN_TOUCH_SIZE}px;
}}

@media (hover: none) and (pointer: coarse) {{
    button, a {{
        padding: 12px 16px;
    }}
    .nav__toggle {{
        display: block;
    }}
    .nav__menu {{
        display: none;
    }}
    .nav__menu--open {{
        display: flex;
    }}
}}"""
        return css + addition

    # ----------------------------------------
    # 图片response式
    # ----------------------------------------

    def generate_responsive_images_css(self) -> str:
        """generateresponse式图片 CSS"""
        return """/* response式图片 */
img {
    max-width: 100%;
    height: auto;
    display: block;
}

picture {
    display: block;
}

/* 图片懒load */
img[loading="lazy"] {
    opacity: 0;
    transition: opacity 0.3s;
}

img[loading="lazy"].loaded {
    opacity: 1;
}"""

    # ----------------------------------------
    # gridresponse式
    # ----------------------------------------

    def generate_responsive_grid(
        self,
        selector: str,
        min_column_width: int = 300,
        gap: str = "1rem",
    ) -> str:
        """generateresponse式grid(auto-fit)"""
        return f"""{selector} {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax({min_column_width}px, 1fr));
    gap: {gap};
}}

@media (max-width: {min_column_width}px) {{
    {selector} {{
        grid-template-columns: 1fr;
    }}
}}"""

    # ----------------------------------------
    # response式hide
    # ----------------------------------------

    def generate_display_utilities(self) -> str:
        """generate显示tool"""
        css = []
        for bp_name, min_width in self.BREAKPOINTS.items():
            if min_width == 0:
                continue
            css.append(f"@media (max-width: {min_width - 1}px) {{")
            css.append(f"  .hide-{bp_name}-down {{ display: none !important; }}")
            css.append("}")
            css.append(f"@media (min-width: {min_width}px) {{")
            css.append(f"  .hide-{bp_name}-up {{ display: none !important; }}")
            css.append("}")
        return "\n".join(css)

    # ----------------------------------------
    # analyze
    # ----------------------------------------

    def analyze(self, css: str, html: str) -> dict:
        """analyzeresponse式程度"""
        score = 100
        issues = []

        # check viewport meta
        if 'viewport' not in html:
            issues.append("缺少 viewport meta 标签")
            score -= 20

        # check媒体query
        media_queries = re.findall(r'@media\s+([^{\s]+)', css)
        if not media_queries:
            issues.append("媒体query")
            score -= 25
        elif len(media_queries) < 3:
            issues.append(f"媒体query过少 ({len(media_queries)})")
            score -= 10

        # check flexbox/grid
        if "flex" not in css and "grid" not in css:
            issues.append("use flexbox  grid layout")
            score -= 15

        # check相对单
        if "rem" not in css and "em" not in css and "%" not in css:
            issues.append("use相对单")
            score -= 10

        # check max-width: 100%
        if "max-width: 100%" not in css and "max-width:100%" not in css:
            issues.append("图片可能溢出(缺少 max-width: 100%)")
            score -= 10

        return {
            "score": max(0, score),
            "issues": issues,
            "media_queries_count": len(media_queries),
        }

    def optimize(self, css: str, html: str) -> dict:
        """optimizeresponse式"""
        analysis = self.analyze(css, html)
        optimized_css = css
        optimized_html = html

        # fix viewport
        if 'viewport' not in html:
            optimized_html = html.replace(
                "<head>",
                '<head>\n    <meta name="viewport" content="width=device-width, initial-scale=1.0">',
                1
            )

        # addresponse式图片
        if "max-width: 100%" not in css:
            optimized_css += "\n" + self.generate_responsive_images_css()

        # optimize触摸
        optimized_css = self.optimize_touch(optimized_css)

        return {
            "original_analysis": analysis,
            "optimized_css": optimized_css,
            "optimized_html": optimized_html,
            "fixes_applied": len(analysis["issues"]),
        }
