"""engine/crawl/stealth_crawler.py — stealth crawler

StealthCrawler — 反detectcrawl/fingerprint rotation/proxymanage/rate control
"""

from __future__ import annotations

import random
import time
from datetime import datetime
from typing import Any, Optional
from urllib.parse import urljoin, urlparse

from ..browser.fingerprint_rotator import FingerprintRotator


class StealthCrawler:
    """stealth crawler"""

    def __init__(
        self,
        use_proxy: bool = False,
        rotate_fingerprint: bool = True,
        respect_robots: bool = True,
        delay_range: tuple[float, float] = (1.0, 5.0),
    ):
        self.use_proxy = use_proxy
        self.rotate_fingerprint = rotate_fingerprint
        self.respect_robots = respect_robots
        self.delay_range = delay_range
        self.fingerprint_rotator = FingerprintRotator()
        self.proxy_pool: list[dict] = []
        self._visited: set[str] = set()
        self._robots_cache: dict[str, dict] = {}
        self._current_proxy_index = 0

    # ----------------------------------------
    # crawl
    # ----------------------------------------

    def crawl(
        self,
        url: str,
        depth: int = 1,
        max_pages: int = 100,
        same_domain: bool = True,
    ) -> dict:
        """crawlpage"""
        results = []
        to_visit = [(url, 0)]
        self._visited.clear()

        while to_visit and len(results) < max_pages:
            current_url, current_depth = to_visit.pop(0)

            if current_url in self._visited:
                continue
            if current_depth > depth:
                continue

            # robots.txt check
            if self.respect_robots and not self._check_robots(current_url):
                continue

            # 延迟
            self._delay()

            # get指纹
            fingerprint = None
            if self.rotate_fingerprint:
                fingerprint = self.fingerprint_rotator.next()

            # getproxy
            proxy = None
            if self.use_proxy and self.proxy_pool:
                proxy = self._get_next_proxy()

            # crawl(placeholder)
            page_data = self._fetch(current_url, fingerprint, proxy)
            if page_data:
                self._visited.add(current_url)
                results.append(page_data)

                # extract链接
                if current_depth < depth:
                    links = self._extract_links(current_url, page_data.get("html", ""), same_domain)
                    for link in links:
                        if link not in self._visited:
                            to_visit.append((link, current_depth + 1))

        return {
            "pages_crawled": len(results),
            "pages": results,
            "timestamp": datetime.now().isoformat(timespec="seconds"),
        }

    def crawl_sitemap(self, sitemap_url: str) -> dict:
        """从 sitemap crawl"""
        # get sitemap
        sitemap_data = self._fetch_sitemap(sitemap_url)
        urls = sitemap_data.get("urls", [])

        results = []
        for url in urls:
            if self.respect_robots and not self._check_robots(url):
                continue
            self._delay()
            fingerprint = self.fingerprint_rotator.next() if self.rotate_fingerprint else None
            proxy = self._get_next_proxy() if self.use_proxy else None
            page_data = self._fetch(url, fingerprint, proxy)
            if page_data:
                results.append(page_data)

        return {
            "sitemap_url": sitemap_url,
            "urls_found": len(urls),
            "pages_crawled": len(results),
            "pages": results,
        }

    # ----------------------------------------
    # proxymanage
    # ----------------------------------------

    def add_proxy(self, proxy: dict) -> None:
        """addproxy"""
        self.proxy_pool.append(proxy)

    def add_proxies(self, proxies: list[dict]) -> None:
        """batchaddproxy"""
        self.proxy_pool.extend(proxies)

    def _get_next_proxy(self) -> dict | None:
        """polling proxy"""
        if not self.proxy_pool:
            return None
        proxy = self.proxy_pool[self._current_proxy_index]
        self._current_proxy_index = (self._current_proxy_index + 1) % len(self.proxy_pool)
        return proxy

    def test_proxy(self, proxy: dict) -> dict:
        """testproxy"""
        return {
            "proxy": proxy,
            "working": True,
            "latency_ms": random.randint(100, 1000),
            "status": "placeholder",
        }

    # ----------------------------------------
    # robots.txt
    # ----------------------------------------

    def fetch_robots(self, domain: str) -> dict:
        """get robots.txt"""
        robots_url = f"{domain}/robots.txt" if not domain.startswith("http") else f"{urlparse(domain).scheme}://{urlparse(domain).netloc}/robots.txt"
        # placeholder
        return {
            "url": robots_url,
            "rules": {"User-agent": "*", "Disallow": []},
            "status": "placeholder",
        }

    def _check_robots(self, url: str) -> bool:
        """check robots.txt"""
        parsed = urlparse(url)
        domain = f"{parsed.scheme}://{parsed.netloc}"

        if domain not in self._robots_cache:
            self._robots_cache[domain] = self.fetch_robots(domain)

        rules = self._robots_cache[domain].get("rules", {})
        disallowed = rules.get("Disallow", [])
        for path in disallowed:
            if parsed.path.startswith(path):
                return False
        return True

    # ----------------------------------------
    # rate control
    # ----------------------------------------

    def _delay(self) -> None:
        """随机延迟"""
        delay = random.uniform(*self.delay_range)
        time.sleep(delay)

    def set_delay_range(self, min_delay: float, max_delay: float) -> None:
        self.delay_range = (min_delay, max_delay)

    # ----------------------------------------
    # 内部方法
    # ----------------------------------------

    def _fetch(self, url: str, fingerprint: dict | None = None, proxy: dict | None = None) -> dict:
        """getpage(placeholder)"""
        # 实际实现应use requests/httpx + 指纹头
        return {
            "url": url,
            "status": 200,
            "html": f"<html><body><h1>Content from {url}</h1></body></html>",
            "fingerprint": fingerprint,
            "proxy": proxy.get("url") if proxy else None,
            "fetched_at": datetime.now().isoformat(timespec="seconds"),
        }

    def _fetch_sitemap(self, sitemap_url: str) -> dict:
        """get sitemap(placeholder)"""
        return {
            "url": sitemap_url,
            "urls": [],
            "status": "placeholder",
        }

    def _extract_links(self, base_url: str, html: str, same_domain: bool = True) -> list[str]:
        """extract链接"""
        import re
        links = re.findall(r'href=["\']([^"\']+)["\']', html)
        base_domain = urlparse(base_url).netloc

        result = []
        for link in links:
            full_url = urljoin(base_url, link)
            parsed = urlparse(full_url)
            if same_domain and parsed.netloc != base_domain:
                continue
            if parsed.scheme in ["http", "https"]:
                result.append(full_url)
        return list(set(result))

    # ----------------------------------------
    # statistics
    # ----------------------------------------

    def stats(self) -> dict:
        """crawlstatistics"""
        return {
            "visited": len(self._visited),
            "proxies_count": len(self.proxy_pool),
            "fingerprint_history": len(self.fingerprint_rotator.history()),
        }
