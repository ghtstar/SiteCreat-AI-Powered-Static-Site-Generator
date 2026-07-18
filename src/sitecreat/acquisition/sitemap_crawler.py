"""sitemap_index.xml 全量crawlengine

从target网站的 sitemap_index.xml 出发, 递归parseall sitemap, 
extract全量page URL, 逐crawlextract正文content. 
"""

import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from typing import Optional
from urllib.parse import urlparse, urljoin

import requests


@dataclass
class SitemapURL:
    """sitemap 的 URL 目"""
    loc: str
    lastmod: Optional[str] = None
    changefreq: Optional[str] = None
    priority: Optional[float] = None
    sitemap_source: str = ""


@dataclass
class CrawlResult:
    """crawl结果"""
    sitemap_index_url: str
    sub_sitemaps: list = field(default_factory=list)
    urls: list = field(default_factory=list)
    pages: list = field(default_factory=list)
    errors: list = field(default_factory=list)
    stats: dict = field(default_factory=dict)


class SitemapCrawler:
    """sitemap_index.xml 全量crawl器"""

    NAMESPACES = {
        "sm": "http://www.sitemaps.org/schemas/sitemap/0.9",
        "xhtml": "http://www.w3.org/1999/xhtml",
    }

    def __init__(self, timeout: int = 30, max_retries: int = 3, delay: float = 0.5):
        self.timeout = timeout
        self.max_retries = max_retries
        self.delay = delay
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (compatible; SiteCreatCrawler/2.0; +https://sitecreat.dev/crawler)"
        })

    def crawl(self, sitemap_index_url: str, fetch_pages: bool = True) -> CrawlResult:
        """从 sitemap_index.xml 开始全量crawl

        Args:
            sitemap_index_url: sitemap_index.xml 的 URL
            fetch_pages: crawlpage content(True=crawl正文, False=仅收集URL)

        Returns:
            CrawlResult includeall发现的 URL 和crawl的page
        """
        result = CrawlResult(sitemap_index_url=sitemap_index_url)

        # 1. get sitemap_index.xml
        try:
            xml_content = self._fetch_url(sitemap_index_url)
            if xml_content is None:
                result.errors.append(f"法get sitemap_index: {sitemap_index_url}")
                return result
        except Exception as e:
            result.errors.append(f"get sitemap_index failed: {e}")
            return result

        # 2. parse sitemap_index, extract sitemap
        sub_sitemaps = self._parse_sitemap_index(xml_content, sitemap_index_url)
        result.sub_sitemaps = sub_sitemaps

        # 3. 逐parse sub sitemap, 收集all URL
        all_urls = []
        for sm_url in sub_sitemaps:
            try:
                sm_content = self._fetch_url(sm_url.loc)
                if sm_content:
                    urls = self._parse_sitemap(sm_content, sm_url.loc)
                    all_urls.extend(urls)
            except Exception as e:
                result.errors.append(f"parse sub sitemap {sm_url.loc} failed: {e}")

        # 果 sitemap_index 本身就普通 sitemap(include URL 而非 sitemap)
        if not all_urls:
            urls = self._parse_sitemap(xml_content, sitemap_index_url)
            all_urls.extend(urls)

        result.urls = all_urls

        # 4. pagetypecategory
        categorized = self._categorize_urls(all_urls)

        # 5. 可选: crawlpage content
        if fetch_pages:
            from .content_extractor import ContentExtractor
            extractor = ContentExtractor()
            for url_entry in all_urls:
                try:
                    page = self._fetch_and_extract(url_entry, extractor, categorized)
                    if page:
                        result.pages.append(page)
                except Exception as e:
                    result.errors.append(f"crawlpage {url_entry.loc} failed: {e}")

        # 6. statistical information
        result.stats = {
            "sub_sitemaps_count": len(sub_sitemaps),
            "urls_count": len(all_urls),
            "pages_count": len(result.pages),
            "by_type": {k: len(v) for k, v in categorized.items()},
            "errors_count": len(result.errors),
        }

        return result

    def _fetch_url(self, url: str) -> Optional[str]:
        """get URL content"""
        import time
        for attempt in range(self.max_retries):
            try:
                resp = self.session.get(url, timeout=self.timeout)
                if resp.status_code == 200:
                    return resp.text
                elif resp.status_code == 404:
                    return None
            except requests.RequestException:
                if attempt < self.max_retries - 1:
                    time.sleep(self.delay * (attempt + 1))
        return None

    def _parse_sitemap_index(self, xml_content: str, source_url: str) -> list:
        """parse sitemap_index.xml, extract sitemap URL"""
        sitemaps = []
        try:
            root = ET.fromstring(xml_content)
            # process命名空间
            tag = root.tag
            if "}" in tag:
                ns_prefix = tag.split("}")[0] + "}"
            else:
                ns_prefix = ""

            for sitemap in root.findall(f"{ns_prefix}sitemap"):
                loc_elem = sitemap.find(f"{ns_prefix}loc")
                lastmod_elem = sitemap.find(f"{ns_prefix}lastmod")
                if loc_elem is not None and loc_elem.text:
                    sm = SitemapURL(
                        loc=loc_elem.text.strip(),
                        lastmod=lastmod_elem.text.strip() if lastmod_elem is not None else None,
                        sitemap_source=source_url,
                    )
                    sitemaps.append(sm)
        except ET.ParseError as e:
            # 果parsefailed, 可能本身就一普通 sitemap
            pass

        return sitemaps

    def _parse_sitemap(self, xml_content: str, source_url: str) -> list:
        """parse regular sitemap.xml, extract URL list"""
        urls = []
        try:
            root = ET.fromstring(xml_content)
            tag = root.tag
            if "}" in tag:
                ns_prefix = tag.split("}")[0] + "}"
            else:
                ns_prefix = ""

            for url_elem in root.findall(f"{ns_prefix}url"):
                loc_elem = url_elem.find(f"{ns_prefix}loc")
                lastmod_elem = url_elem.find(f"{ns_prefix}lastmod")
                changefreq_elem = url_elem.find(f"{ns_prefix}changefreq")
                priority_elem = url_elem.find(f"{ns_prefix}priority")

                if loc_elem is not None and loc_elem.text:
                    url = SitemapURL(
                        loc=loc_elem.text.strip(),
                        lastmod=lastmod_elem.text.strip() if lastmod_elem is not None else None,
                        changefreq=changefreq_elem.text.strip() if changefreq_elem is not None else None,
                        priority=float(priority_elem.text) if priority_elem is not None else None,
                        sitemap_source=source_url,
                    )
                    urls.append(url)
        except ET.ParseError:
            pass

        return urls

    def _categorize_urls(self, urls: list) -> dict:
        """pagetypecategory URL

        according to URL pathmodeautocategory: 
        - /products/ → product
        - /blog/ → blog
        - /solutions/ → solution
        - /news/ → news
        - /about/, /contact/ → page
        - 他 → other
        """
        categories = {
            "product": [],
            "blog": [],
            "solution": [],
            "news": [],
            "page": [],
            "other": [],
        }

        for url_entry in urls:
            path = urlparse(url_entry.loc).path.lower()

            if "/product" in path:
                categories["product"].append(url_entry)
            elif "/blog" in path or "/post" in path or "/article" in path:
                categories["blog"].append(url_entry)
            elif "/solution" in path or "/industry" in path or "/application" in path:
                categories["solution"].append(url_entry)
            elif "/news" in path or "/press" in path or "/update" in path:
                categories["news"].append(url_entry)
            elif any(k in path for k in ["/about", "/contact", "/privacy", "/terms", "/faq"]):
                categories["page"].append(url_entry)
            else:
                # 根path首
                if path == "/" or path == "":
                    categories["page"].append(url_entry)
                else:
                    categories["other"].append(url_entry)

        return categories

    def _fetch_and_extract(self, url_entry: SitemapURL, extractor, categorized: dict) -> Optional[dict]:
        """crawlextract单page content"""
        import time

        # determinepagetype
        page_type = "page"
        for ptype, urls in categorized.items():
            if url_entry in urls:
                page_type = ptype
                break

        # get HTML
        html = self._fetch_url(url_entry.loc)
        if html is None:
            return None

        time.sleep(self.delay)

        # extractcontent
        extracted = extractor.extract(html, url_entry.loc)

        return {
            "url": url_entry.loc,
            "type": page_type,
            "title": extracted.get("title", ""),
            "description": extracted.get("description", ""),
            "content": extracted.get("content", ""),
            "images": extracted.get("images", []),
            "links": extracted.get("links", []),
            "meta": extracted.get("meta", {}),
            "lastmod": url_entry.lastmod,
            "raw_html": html,
        }
