"""engine/browser/polyfill_injector.py — 浏览器 polyfill 注入器

PolyfillInjector — 浏览器compatible性detect/polyfill auto注入
"""

from __future__ import annotations

import re
from typing import Any


class PolyfillInjector:
    """polyfill 注入器"""

    # 常 polyfill
    POLYFILLS = {
        "Promise": "https://cdn.jsdelivr.net/npm/promise-polyfill@8.2.0/dist/polyfill.min.js",
        "fetch": "https://cdn.jsdelivr.net/npm/whatwg-fetch@3.6.2/dist/fetch.umd.min.js",
        "IntersectionObserver": "https://cdn.jsdelivr.net/npm/intersection-observer@0.12.2/intersection-observer.js",
        "ResizeObserver": "https://cdn.jsdelivr.net/npm/resize-observer-polyfill@1.5.1/dist/ResizeObserver.js",
        "URL": "https://cdn.jsdelivr.net/npm/url-polyfill@1.1.12/url-polyfill.min.js",
        "Object.assign": "https://cdn.jsdelivr.net/npm/object-assign@4.1.1/index.js",
        "Array.from": "https://cdn.jsdelivr.net/npm/array-from@2.1.1/index.js",
        "Element.closest": "https://cdn.jsdelivr.net/npm/element-closest@3.0.2/element-closest.js",
        "NodeList.forEach": "https://cdn.jsdelivr.net/npm/nodelist-foreach-polyfill@1.2.0/index.js",
        "CustomEvent": "https://cdn.jsdelivr.net/npm/custom-event-polyfill@1.0.7/custom-event-polyfill.js",
        "matchMedia": "https://cdn.jsdelivr.net/npm/matchmedia-polyfill@0.2.2/matchMedia.js",
        "requestAnimationFrame": "https://cdn.jsdelivr.net/npm/raf@3.4.1/dist/raf.min.js",
        "WeakMap": "https://cdn.jsdelivr.net/npm/weakmap-polyfill@2.0.4/weakmap-polyfill.min.js",
        "Symbol": "https://cdn.jsdelivr.net/npm/symbol-es6@0.1.2/symbol-es6.js",
        "Map": "https://cdn.jsdelivr.net/npm/es6-map@0.1.5/dist/map.js",
        "Set": "https://cdn/es6-set@0.1.5/dist/set.js",
    }

    # CSS polyfill
    CSS_POLYFILLS = {
        "css-variables": "https://cdn.jsdelivr.net/npm/css-vars-ponyfill@2.4.8/dist/css-vars-ponyfill.min.js",
        "object-fit": "https://cdn.jsdelivr.net/npm/object-fit-images@3.2.4/ofi.min.js",
        "flexbox": "https://cdn.jsdelivr.net/npm/flexibility@2.0.1/dist/flexibility.js",
    }

    # 浏览器featuresupport矩阵
    BROWSER_SUPPORT = {
        "ie11": {"Promise": False, "fetch": False, "IntersectionObserver": False, "css-variables": False, "arrow-functions": False},
        "chrome": {"Promise": True, "fetch": True, "IntersectionObserver": True, "css-variables": True},
        "firefox": {"Promise": True, "fetch": True, "IntersectionObserver": True, "css-variables": True},
        "safari": {"Promise": True, "fetch": True, "IntersectionObserver": True, "css-variables": True},
        "edge": {"Promise": True, "fetch": True, "IntersectionObserver": True, "css-variables": True},
    }

    def __init__(self, target_browsers: list[str] | None = None):
        self.target_browsers = target_browsers or ["chrome", "firefox", "safari", "edge", "ie11"]

    # ----------------------------------------
    # detect
    # ----------------------------------------

    def detect_required_polyfills(self, html: str, css: str = "", js: str = "") -> list[str]:
        """detect需要的 polyfill"""
        required = []

        # check HTML/CSS/JS use的feature
        all_content = html + css + js

        # Promise
        if "Promise" in js or "async" in js:
            required.append("Promise")

        # fetch
        if "fetch(" in js:
            required.append("fetch")

        # IntersectionObserver
        if "IntersectionObserver" in js or "loading=\"lazy\"" in html:
            required.append("IntersectionObserver")

        # ResizeObserver
        if "ResizeObserver" in js:
            required.append("ResizeObserver")

        # URL API
        if "new URL(" in js:
            required.append("URL")

        # Object.assign
        if "Object.assign" in js:
            required.append("Object.assign")

        # Array.from
        if "Array.from" in js:
            required.append("Array.from")

        # Element.closest
        if ".closest(" in js:
            required.append("Element.closest")

        # NodeList.forEach
        if "querySelectorAll" in js and "forEach" in js:
            required.append("NodeList.forEach")

        # CSS variable
        if "var(--" in css:
            required.append("css-variables")

        # object-fit
        if "object-fit" in css:
            required.append("object-fit")

        return required

    # ----------------------------------------
    # 注入
    # ----------------------------------------

    def inject(self, html: str, polyfills: list[str] | None = None) -> str:
        """注入 polyfill"""
        if polyfills is None:
            # auto-detect
            polyfills = self.detect_required_polyfills(html)

        if not polyfills:
            return html

        # generate script 标签
        scripts = []
        for polyfill in polyfills:
            url = self.POLYFILLS.get(polyfill) or self.CSS_POLYFILLS.get(polyfill)
            if url:
                scripts.append(f'<script src="{url}"></script>')

        if not scripts:
            return html

        #  </head> 前插入
        polyfill_block = "<!-- Polyfills -->\n    " + "\n    ".join(scripts)

        if "</head>" in html:
            return html.replace("</head>", f"{polyfill_block}\n</head>")
        return polyfill_block + "\n" + html

    def generate_polyfill_bundle(self, polyfills: list[str]) -> str:
        """generate polyfill bundle HTML"""
        scripts = []
        for polyfill in polyfills:
            url = self.POLYFILLS.get(polyfill)
            if url:
                scripts.append(f'<script src="{url}"></script>')
        return "\n".join(scripts)

    # ----------------------------------------
    # compatible性report
    # ----------------------------------------

    def compatibility_report(self, html: str, css: str = "", js: str = "") -> dict:
        """compatible性report"""
        required = self.detect_required_polyfills(html, css, js)

        browser_compat = {}
        for browser in self.target_browsers:
            support = self.BROWSER_SUPPORT.get(browser, {})
            missing = []
            for feature in required:
                if feature in support and not support[feature]:
                    missing.append(feature)
            browser_compat[browser] = {
                "missing_features": missing,
                "compatible": len(missing) == 0,
            }

        return {
            "required_polyfills": required,
            "browser_compatibility": browser_compat,
            "polyfill_count": len(required),
        }

    # ----------------------------------------
    # Babel conversion suggestion
    # ----------------------------------------

    def suggest_babel_config(self, js_features: list[str]) -> dict:
        """suggest Babel configuration"""
        presets = []
        plugins = []

        if "arrow-functions" in js_features:
            plugins.append("@babel/plugin-transform-arrow-functions")
        if "async-await" in js_features:
            plugins.append("@babel/plugin-transform-async-to-generator")
        if "classes" in js_features:
            plugins.append("@babel/plugin-transform-classes")
        if "destructuring" in js_features:
            plugins.append("@babel/plugin-transform-destructuring")
        if "spread" in js_features:
            plugins.append("@babel/plugin-transform-spread")

        if plugins:
            presets.append("@babel/preset-env")

        return {
            "presets": presets,
            "plugins": plugins,
            "targets": {"ie": "11"} if "ie11" in self.target_browsers else {},
        }
