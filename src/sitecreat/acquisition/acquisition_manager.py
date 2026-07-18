"""contentgetmanage器

统一manage sitemap crawl和localscan, 将结果转换为standardcontent模型. 
"""

import os
import re
import yaml
from datetime import datetime
from typing import Optional
from urllib.parse import urlparse

from .sitemap_crawler import SitemapCrawler
from .local_scanner import LocalScanner
from .content_extractor import ContentExtractor
from ..models.content_model import TYPE_TO_DIR


class AcquisitionManager:
    """contentgetmanage器 — 统一双sourceget入口"""

    def __init__(self, site_dir: str):
        self.site_dir = site_dir
        self.content_dir = os.path.join(site_dir, "content")
        self.crawler = SitemapCrawler()
        self.scanner = LocalScanner()
        self.extractor = ContentExtractor()

    def acquire_from_sitemap(
        self,
        sitemap_url: str,
        content_types: list = None,
        extract_content: bool = True,
    ) -> dict:
        """从 sitemap_index.xml 全量crawl

        Args:
            sitemap_url: sitemap_index.xml 的 URL
            content_types: 要get的contenttypelist(None=全部)
            extract_content: extractpage正文

        Returns:
            dict: crawlstatistics和结果
        """
        print(f"[Acquisition] 开始从 sitemap crawl: {sitemap_url}")
        result = self.crawler.crawl(sitemap_url, fetch_pages=extract_content)

        stats = {
            "source": "sitemap",
            "url": sitemap_url,
            "sub_sitemaps": len(result.sub_sitemaps),
            "urls_found": len(result.urls),
            "pages_fetched": len(result.pages),
            "by_type": result.stats.get("by_type", {}),
            "errors": len(result.errors),
        }

        # save为standardcontent模型
        saved = 0
        for page in result.pages:
            ptype = page.get("type", "page")
            if content_types and ptype not in content_types:
                continue

            content = self._page_to_content_model(page)
            if content:
                self._save_content(content)
                saved += 1

        stats["saved"] = saved
        print(f"[Acquisition] completed: 发现 {stats['urls_found']} URL, "
              f"crawl {stats['pages_fetched']} , save {saved} content")

        if result.errors:
            print(f"[Acquisition] {len(result.errors)} error(前5):")
            for err in result.errors[:5]:
                print(f"  - {err}")

        return stats

    def acquire_from_local(
        self,
        source_dir: str,
        base_url: str = "",
        content_types: list = None,
    ) -> dict:
        """从localsource码directoryscangetcontent

        Args:
            source_dir: localsource码directory
            base_url: website basics URL
            content_types: 要get的contenttypelist

        Returns:
            dict: scanstatistics和结果
        """
        print(f"[Acquisition] 开始scanlocaldirectory: {source_dir}")
        result = self.scanner.scan(source_dir, base_url)

        stats = {
            "source": "local",
            "dir": source_dir,
            "files_scanned": result.files_scanned,
            "pages_found": len(result.pages),
            "by_type": result.stats.get("by_type", {}),
            "errors": len(result.errors),
        }

        # save为standardcontent模型
        saved = 0
        for page in result.pages:
            ptype = page.get("type", "page")
            if content_types and ptype not in content_types:
                continue

            content = self._page_to_content_model(page)
            if content:
                self._save_content(content)
                saved += 1

        stats["saved"] = saved
        print(f"[Acquisition] completed: scan {stats['files_scanned']} file, "
              f"发现 {stats['pages_found']} , save {saved} content")

        return stats

    def _page_to_content_model(self, page: dict) -> Optional[dict]:
        """将crawl/scan的page转换为standardcontent模型"""
        ptype = page.get("type", "page")

        # skip非contentpage(首, 关于我们等可以单独process)
        if ptype == "other":
            ptype = "page"

        # generate slug
        url_path = urlparse(page.get("url", "")).path
        slug = self._generate_slug(url_path, ptype)

        if not slug:
            return None

        # generate ID
        content_id = slug

        # buildcontent模型
        content = {
            "id": content_id,
            "slug": slug,
            "title": page.get("title", "") or slug,
            "description": page.get("description", ""),
            "content": page.get("content", ""),
            "category": self._guess_category(page, ptype),
            "tags": self._extract_tags(page),
            "status": "published",
            "published_date": page.get("lastmod") or datetime.now().strftime("%Y-%m-%d"),
            "updated_date": datetime.now().strftime("%Y-%m-%d"),
            "related_items": [],
            "metadata": {
                "source_url": page.get("url", ""),
                "source_type": page.get("type", "page"),
                "images": page.get("images", [])[:10],
                "links": page.get("links", [])[:20],
                **page.get("meta", {}),
            },
        }

        # addtype特有字段
        if ptype == "product":
            content["specs"] = self._extract_specs(page)
            content["datasheet_url"] = ""
            content["certifications"] = []
        elif ptype == "blog":
            content["author"] = ""
            content["read_time"] = self._estimate_read_time(page.get("content", ""))
            content["featured_image"] = page.get("meta", {}).get("og_image", "")
        elif ptype == "solution":
            content["industry"] = self._guess_industry(page)
            content["applications"] = []
        elif ptype == "news":
            content["source"] = ""
            content["event_date"] = ""

        content["_type"] = ptype
        return content

    def _generate_slug(self, url_path: str, ptype: str) -> str:
        """从 URL pathgenerate slug"""
        path = url_path.strip("/")

        # removefileextension名
        path = re.sub(r"\.(html?|php|jsp|asp)$", "", path, flags=re.IGNORECASE)

        # removetype前缀
        for prefix in ["products/", "product/", "blog/", "post/", "article/",
                        "solutions/", "solution/", "news/", "press/"]:
            if path.lower().startswith(prefix):
                path = path[len(prefix):]
                break

        # removelanguage前缀
        path = re.sub(r"^(en|zh|de|fr|es|ru|ar)/", "", path, flags=re.IGNORECASE)

        # remove
        path = re.sub(r"/page/\d+", "", path)

        # standardize
        path = path.strip("/")
        if not path or path == "index":
            return ""

        return path

    def _guess_category(self, page: dict, ptype: str) -> str:
        """猜测contentcategory"""
        title = page.get("title", "").lower()
        content = page.get("content", "").lower()[:500]

        categories = {
            "product": {
                "isolated": ["isolated", "isolation"],
                "non-isolated": ["non-isolated", "smd", "through-hole"],
                "dc-dc": ["dc-dc", "dc/dc", "dcdc"],
                "ac-dc": ["ac-dc", "ac/dc", "acdc"],
                "sensor": ["sensor", "transmitter", "detector"],
            },
            "blog": {
                "tutorial": ["tutorial", "how-to", "guide"],
                "review": ["review", "comparison", "vs"],
                "news": ["news", "announcement", "release"],
                "industry": ["industry", "trend", "market"],
            },
            "solution": {
                "industrial": ["industrial", "factory", "automation"],
                "automotive": ["automotive", "vehicle", "car"],
                "medical": ["medical", "healthcare", "hospital"],
                "telecom": ["telecom", "communication", "5g"],
                "iot": ["iot", "smart home", "sensor", "edge"],
            },
            "news": {
                "company": ["company", "corporate", "organization"],
                "product": ["product", "launch", "release"],
                "event": ["event", "exhibition", "trade show", "fair"],
                "award": ["award", "honor", "recognition"],
            },
        }

        for cat, keywords in categories.get(ptype, {}).items():
            if any(kw in title or kw in content for kw in keywords):
                return cat

        return "general"

    def _extract_tags(self, page: dict) -> list:
        """extract标签"""
        tags = []
        meta = page.get("meta", {})
        if "keywords" in meta:
            tags.extend(meta["keywords"][:5])

        # 从titleextract
        title = page.get("title", "")
        if title:
            words = re.findall(r"[A-Za-z0-9]+", title)
            tags.extend([w.lower() for w in words if len(w) > 2][:3])

        return list(set(tags))[:8]

    def _extract_specs(self, page: dict) -> dict:
        """从productpageextract规格参"""
        specs = {}
        content = page.get("content", "")

        # matching "参: 值"  "参: 值" mode
        spec_patterns = [
            (r"(?:Power|功率|Wattage)\s*[:: ]\s*(\d+\.?\d*\s*W)", "power"),
            (r"(?:Input\s*Voltage|输入电压)\s*[:: ]\s*([\d\-]+\s*V)", "input_voltage"),
            (r"(?:Output\s*Voltage|输出电压)\s*[:: ]\s*([\d\-]+\s*V)", "output_voltage"),
            (r"(?:Isolation|isolate)\s*[:: ]\s*(\d+\s*V)", "isolation_voltage"),
            (r"(?:Package|encapsulation)\s*[:: ]\s*(\S+)", "package"),
            (r"(?:Temperature|温度范围)\s*[:: ]\s*([-\d]+\s*°?C?\s*to\s*[-\d]+\s*°?C?)", "temperature"),
        ]

        for pattern, key in spec_patterns:
            match = re.search(pattern, content, re.IGNORECASE)
            if match:
                specs[key] = match.group(1).strip()

        return specs

    def _estimate_read_time(self, content: str) -> str:
        """估算阅读time"""
        words = len(content.split())
        minutes = max(1, words // 200)
        return f"{minutes} min"

    def _guess_industry(self, page: dict) -> str:
        """猜测行业"""
        content = (page.get("title", "") + " " + page.get("content", "")).lower()
        industries = {
            "industrial": ["industrial", "factory", "manufacturing", "automation"],
            "automotive": ["automotive", "vehicle", "car", "ev"],
            "medical": ["medical", "healthcare", "hospital"],
            "telecom": ["telecom", "communication", "5g", "base station"],
            "iot": ["iot", "smart home", "sensor", "edge"],
        }

        for industry, keywords in industries.items():
            if any(kw in content for kw in keywords):
                return industry

        return "general"

    def _save_content(self, content: dict) -> bool:
        """savecontent YAML file"""
        ptype = content.pop("_type", "page")
        dir_name = TYPE_TO_DIR.get(ptype, ptype + "s")
        content_dir = os.path.join(self.content_dir, dir_name)
        os.makedirs(content_dir, exist_ok=True)

        filename = f"{content['id']}.yaml"
        filepath = os.path.join(content_dir, filename)

        # 避免overrideexists的content(非content为空)
        if os.path.exists(filepath):
            with open(filepath, "r", encoding="utf-8") as f:
                existing = yaml.safe_load(f) or {}
            if existing.get("content") and not content.get("content"):
                return False
            # merge: keepalready have字段, update字段
            existing.update(content)
            content = existing

        with open(filepath, "w", encoding="utf-8") as f:
            yaml.dump(content, f, allow_unicode=True, default_flow_style=False, sort_keys=False)

        return True
