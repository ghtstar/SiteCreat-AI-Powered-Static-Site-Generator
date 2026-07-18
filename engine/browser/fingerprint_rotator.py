"""engine/browser/fingerprint_rotator.py — 浏览器fingerprint rotation

FingerprintRotator — UA rotate/fingerprint spoofing/反detect
"""

from __future__ import annotations

import random
from typing import Any


class FingerprintRotator:
    """浏览器fingerprint rotation器"""

    # UA 库
    USER_AGENTS = {
        "chrome_windows": [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
        ],
        "chrome_mac": [
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
        ],
        "firefox_windows": [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:122.0) Gecko/20100101 Firefox/122.0",
        ],
        "firefox_mac": [
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:121.0) Gecko/20100101 Firefox/121.0",
        ],
        "safari_mac": [
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.3 Safari/605.1.15",
        ],
        "edge_windows": [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 Edg/120.0.0.0",
        ],
        "mobile_ios": [
            "Mozilla/5.0 (iPhone; CPU iPhone OS 17_2 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Mobile/15E148 Safari/604.1",
        ],
        "mobile_android": [
            "Mozilla/5.0 (Linux; Android 14; SM-S918B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36",
        ],
    }

    # 屏幕辨率
    SCREEN_RESOLUTIONS = [
        (1920, 1080), (1366, 768), (1536, 864), (1440, 900),
        (1280, 720), (1600, 900), (2560, 1440), (3840, 2160),
        (1280, 800), (1680, 1050),
    ]

    # language
    LANGUAGES = ["en-US", "en-GB", "zh-CN", "ja-JP", "de-DE", "fr-FR", "es-ES", "ko-KR"]

    # 时区
    TIMEZONES = ["America/New_York", "America/Chicago", "America/Los_Angeles", "Europe/London", "Europe/Paris", "Asia/Tokyo", "Asia/Shanghai"]

    # Web GL 渲染器
    WEBGL_RENDERERS = [
        "ANGLE (NVIDIA GeForce RTX 3060 Direct3D11 vs_5_0 ps_5_0)",
        "ANGLE (Intel(R) UHD Graphics 630 Direct3D11 vs_5_0 ps_5_0)",
        "ANGLE (AMD Radeon RX 580 Direct3D11 vs_5_0 ps_5_0)",
        "Apple GPU",
    ]

    def __init__(self, strategy: str = "random"):
        self.strategy = strategy  # random/round-robin/weighted
        self._index = 0
        self._history: list[dict] = []

    # ----------------------------------------
    # generate指纹
    # ----------------------------------------

    def generate(self) -> dict:
        """generate完整指纹"""
        ua_category = random.choice(list(self.USER_AGENTS.keys()))
        user_agent = random.choice(self.USER_AGENTS[ua_category])
        screen = random.choice(self.SCREEN_RESOLUTIONS)
        language = random.choice(self.LANGUAGES)
        timezone = random.choice(self.TIMEZONES)
        webgl = random.choice(self.WEBGL_RENDERERS)

        fingerprint = {
            "user_agent": user_agent,
            "ua_category": ua_category,
            "screen_width": screen[0],
            "screen_height": screen[1],
            "color_depth": random.choice([24, 30, 32]),
            "pixel_ratio": random.choice([1, 1.25, 1.5, 2]),
            "language": language,
            "languages": [language, "en"],
            "timezone": timezone,
            "platform": self._extract_platform(user_agent),
            "hardware_concurrency": random.choice([4, 8, 12, 16]),
            "device_memory": random.choice([4, 8, 16, 32]),
            "webgl_renderer": webgl,
            "webgl_vendor": "Google Inc. (NVIDIA)" if "NVIDIA" in webgl else "Google Inc. (Intel)",
            "canvas_fingerprint": self._gen_canvas_hash(),
            "webgl_fingerprint": self._gen_webgl_hash(),
            "audio_fingerprint": self._gen_audio_hash(),
            "fonts": self._gen_font_list(),
            "plugins": self._gen_plugin_list(),
        }

        self._history.append(fingerprint)
        return fingerprint

    def get_headers(self, fingerprint: dict | None = None) -> dict:
        """get HTTP 头"""
        fp = fingerprint or self.generate()
        return {
            "User-Agent": fp["user_agent"],
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": f"{fp['language']},en;q=0.5",
            "Accept-Encoding": "gzip, deflate, br",
            "DNT": "1",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "none",
            "Sec-Fetch-User": "?1",
            "Cache-Control": "max-age=0",
        }

    # ----------------------------------------
    # strategy
    # ----------------------------------------

    def next(self) -> dict:
        """according tostrategyget下一指纹"""
        if self.strategy == "round-robin":
            # simplify polling
            all_uas = []
            for uas in self.USER_AGENTS.values():
                all_uas.extend(uas)
            ua = all_uas[self._index % len(all_uas)]
            self._index += 1
            fp = self.generate()
            fp["user_agent"] = ua
            return fp
        return self.generate()

    # ----------------------------------------
    # history
    # ----------------------------------------

    def history(self) -> list[dict]:
        """getusehistory"""
        return self._history

    def clear_history(self) -> None:
        self._history.clear()

    # ----------------------------------------
    # helper
    # ----------------------------------------

    def _extract_platform(self, ua: str) -> str:
        if "Windows" in ua:
            return "Win32"
        if "Macintosh" in ua:
            return "MacIntel"
        if "Linux" in ua:
            return "Linux x86_64"
        if "iPhone" in ua or "iPad" in ua:
            return "iPhone"
        if "Android" in ua:
            return "Linux armv8l"
        return "Win32"

    def _gen_canvas_hash(self) -> str:
        import hashlib
        seed = str(random.random()).encode()
        return hashlib.sha256(seed).hexdigest()[:32]

    def _gen_webgl_hash(self) -> str:
        import hashlib
        seed = str(random.random()).encode()
        return hashlib.sha256(seed).hexdigest()[:32]

    def _gen_audio_hash(self) -> str:
        import hashlib
        seed = str(random.random()).encode()
        return hashlib.sha256(seed).hexdigest()[:32]

    def _gen_font_list(self) -> list[str]:
        all_fonts = [
            "Arial", "Helvetica", "Times New Roman", "Courier New", "Verdana",
            "Georgia", "Palatino", "Garamond", "Comic Sans MS", "Trebuchet MS",
            "Calibri", "Cambria", "Consolas", "Segoe UI", "Roboto",
        ]
        return random.sample(all_fonts, random.randint(8, 14))

    def _gen_plugin_list(self) -> list[str]:
        plugins = [
            "PDF Viewer", "Chrome PDF Viewer", "Chromium PDF Viewer",
            "Microsoft Edge PDF Viewer", "WebKit built-in PDF",
        ]
        return random.sample(plugins, random.randint(2, 5))
