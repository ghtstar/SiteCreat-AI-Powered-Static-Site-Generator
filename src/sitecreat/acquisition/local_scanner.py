"""localsource码scan器

scanlocal HTML filedirectory, extractpage contentstructured存储. 
support从现有网站source码directorybatchimportcontent. 
"""

import os
import re
from dataclasses import dataclass, field
from typing import Optional
from urllib.parse import urlparse


@dataclass
class LocalScanResult:
    """localscan结果"""
    source_dir: str
    files_scanned: int = 0
    pages: list = field(default_factory=list)
    errors: list = field(default_factory=list)
    stats: dict = field(default_factory=dict)


class LocalScanner:
    """localsource码scan器"""

    SUPPORTED_EXTENSIONS = {".html", ".htm", ".php", ".jsp", ".asp"}
    IGNORE_DIRS = {"node_modules", ".git", "__pycache__", "vendor", "dist", ".next", "cache", "tmp"}

    def scan(self, source_dir: str, base_url: str = "") -> LocalScanResult:
        """scanlocaldirectory, extractall HTML page

        Args:
            source_dir: localsource码directorypath
            base_url: website basics URL(于generatepage URL path)

        Returns:
            LocalScanResult includeallscan的page
        """
        result = LocalScanResult(source_dir=source_dir)

        if not os.path.isdir(source_dir):
            result.errors.append(f"directorynotexists: {source_dir}")
            return result

        from .content_extractor import ContentExtractor
        extractor = ContentExtractor()

        # 遍历directory
        for root, dirs, files in os.walk(source_dir):
            # filter忽略directory
            dirs[:] = [d for d in dirs if d not in self.IGNORE_DIRS]

            for filename in files:
                ext = os.path.splitext(filename)[1].lower()
                if ext not in self.SUPPORTED_EXTENSIONS:
                    continue

                filepath = os.path.join(root, filename)
                result.files_scanned += 1

                try:
                    with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
                        html = f.read()

                    if not html.strip():
                        continue

                    # calculate URL path
                    rel_path = os.path.relpath(filepath, source_dir)
                    url_path = "/" + rel_path.replace(os.sep, "/").replace("\\", "/")
                    # standardize index.html → /
                    if url_path.endswith("/index.html"):
                        url_path = url_path[:-10]
                    if not url_path.endswith("/") and url_path != "/":
                        url_path = url_path.rsplit(".", 1)[0]

                    full_url = base_url + url_path if base_url else url_path

                    # extractcontent
                    extracted = extractor.extract(html, full_url)

                    # determinepagetype
                    page_type = self._detect_page_type(url_path, extracted)

                    page = {
                        "url": full_url,
                        "path": url_path,
                        "filepath": filepath,
                        "type": page_type,
                        "title": extracted.get("title", ""),
                        "description": extracted.get("description", ""),
                        "content": extracted.get("content", ""),
                        "images": extracted.get("images", []),
                        "links": extracted.get("links", []),
                        "meta": extracted.get("meta", {}),
                        "raw_html": html,
                    }
                    result.pages.append(page)

                except Exception as e:
                    result.errors.append(f"scanfile {filepath} failed: {e}")

        # statistics
        by_type = {}
        for page in result.pages:
            by_type[page["type"]] = by_type.get(page["type"], 0) + 1

        result.stats = {
            "files_scanned": result.files_scanned,
            "pages_count": len(result.pages),
            "by_type": by_type,
            "errors_count": len(result.errors),
        }

        return result

    def _detect_page_type(self, url_path: str, extracted: dict) -> str:
        """according to URL path和content特征detectpagetype"""
        path_lower = url_path.lower()

        if "/product" in path_lower:
            return "product"
        elif "/blog" in path_lower or "/post" in path_lower or "/article" in path_lower:
            return "blog"
        elif "/solution" in path_lower or "/industry" in path_lower or "/application" in path_lower:
            return "solution"
        elif "/news" in path_lower or "/press" in path_lower:
            return "news"
        else:
            # 通过content特征判断
            content = extracted.get("content", "").lower()
            title = extracted.get("title", "").lower()
            meta = extracted.get("meta", {})

            # check Schema.org type
            schema_types = meta.get("schema_types", [])
            if any("Product" in t for t in schema_types):
                return "product"
            if any("Article" in t or "BlogPosting" in t for t in schema_types):
                return "blog"
            if any("NewsArticle" in t for t in schema_types):
                return "news"

            return "page"
