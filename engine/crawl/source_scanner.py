"""engine/crawl/source_scanner.py — localsource码scan器

SourceScanner — localsource码directoryscan/contentextract/结构analyze
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from ..core.utils import dump_yaml, ensure_dir


class SourceScanner:
    """localsource码scan器"""

    # support的filetype
    HTML_EXTENSIONS = {".html", ".htm", ".xhtml"}
    TEMPLATE_EXTENSIONS = {".jinja", ".jinja2", ".j2", ".liquid", ".hbs", ".ejs", ".pug"}
    MARKDOWN_EXTENSIONS = {".md", ".markdown", ".mdx"}
    DATA_EXTENSIONS = {".yaml", ".yml", ".json", ".toml"}
    ASSET_EXTENSIONS = {".css", ".js", ".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".ico", ".woff", ".woff2", ".ttf", ".eot"}

    def __init__(self, source_path: str | Path):
        self.source_path = Path(source_path)
        if not self.source_path.exists():
            raise FileNotFoundError(f"source码pathnotexists: {source_path}")

    # ----------------------------------------
    # scan
    # ----------------------------------------

    def scan(self) -> dict:
        """scan整source码directory"""
        result = {
            "path": str(self.source_path),
            "scanned_at": datetime.now().isoformat(timespec="seconds"),
            "summary": {},
            "pages": [],
            "templates": [],
            "content": [],
            "data": [],
            "assets": [],
            "structure": {},
        }

        # scanallfile
        for file_path in self.source_path.rglob("*"):
            if file_path.is_dir():
                continue
            if self._is_ignored(file_path):
                continue

            ext = file_path.suffix.lower()
            relative = file_path.relative_to(self.source_path)

            if ext in self.HTML_EXTENSIONS:
                page = self._scan_html(file_path, relative)
                result["pages"].append(page)
            elif ext in self.TEMPLATE_EXTENSIONS:
                result["templates"].append(self._scan_template(file_path, relative))
            elif ext in self.MARKDOWN_EXTENSIONS:
                result["content"].append(self._scan_markdown(file_path, relative))
            elif ext in self.DATA_EXTENSIONS:
                result["data"].append(self._scan_data(file_path, relative))
            elif ext in self.ASSET_EXTENSIONS:
                result["assets"].append(self._scan_asset(file_path, relative))

        # statistics
        result["summary"] = {
            "total_files": len(result["pages"]) + len(result["templates"]) + len(result["content"]) + len(result["data"]) + len(result["assets"]),
            "pages": len(result["pages"]),
            "templates": len(result["templates"]),
            "content": len(result["content"]),
            "data": len(result["data"]),
            "assets": len(result["assets"]),
        }

        # directory结构
        result["structure"] = self._build_structure()

        return result

    def extract_content(self) -> list[dict]:
        """extractallcontent"""
        contents = []
        for file_path in self.source_path.rglob("*"):
            if file_path.is_dir() or self._is_ignored(file_path):
                continue
            ext = file_path.suffix.lower()
            relative = file_path.relative_to(self.source_path)

            if ext in self.HTML_EXTENSIONS:
                page = self._scan_html(file_path, relative)
                # extract title和正文
                content = self._extract_page_content(page)
                if content:
                    contents.append(content)
            elif ext in self.MARKDOWN_EXTENSIONS:
                md = self._scan_markdown(file_path, relative)
                contents.append({
                    "source": str(relative),
                    "type": "markdown",
                    "title": md.get("title", file_path.stem),
                    "body": md.get("content", ""),
                    "path": str(file_path),
                })
        return contents

    # ----------------------------------------
    # 单filescan
    # ----------------------------------------

    def _scan_html(self, file_path: Path, relative: Path) -> dict:
        """scan HTML file"""
        content = file_path.read_text(encoding="utf-8", errors="ignore")
        import re

        # extract title
        title_match = re.search(r'<title[^>]*>(.*?)</title>', content, re.DOTALL | re.IGNORECASE)
        title = title_match.group(1).strip() if title_match else file_path.stem

        # extract meta description
        desc_match = re.search(r'<meta\s+name=["\']description["\']\s+content=["\']([^"\']+)["\']', content, re.IGNORECASE)
        description = desc_match.group(1) if desc_match else ""

        # extract H1
        h1_match = re.search(r'<h1[^>]*>(.*?)</h1>', content, re.DOTALL | re.IGNORECASE)
        h1 = h1_match.group(1).strip() if h1_match else ""

        # extract链接
        links = re.findall(r'href=["\']([^"\']+)["\']', content)

        # extract图片
        images = re.findall(r'<img[^>]+src=["\']([^"\']+)["\']', content)

        return {
            "path": str(relative),
            "absolute_path": str(file_path),
            "title": title,
            "description": description,
            "h1": h1,
            "links_count": len(links),
            "images_count": len(images),
            "size_bytes": file_path.stat().st_size,
            "modified_at": datetime.fromtimestamp(file_path.stat().st_mtime).isoformat(timespec="seconds"),
        }

    def _scan_template(self, file_path: Path, relative: Path) -> dict:
        return {
            "path": str(relative),
            "type": file_path.suffix.lstrip("."),
            "size_bytes": file_path.stat().st_size,
        }

    def _scan_markdown(self, file_path: Path, relative: Path) -> dict:
        content = file_path.read_text(encoding="utf-8", errors="ignore")
        # extract title(第一行)
        lines = content.split("\n")
        title = ""
        for line in lines:
            line = line.strip()
            if line.startswith("#"):
                title = line.lstrip("# ").strip()
                break
            elif line:
                title = line
                break

        # extract frontmatter
        frontmatter = {}
        if content.startswith("---"):
            end = content.find("---", 3)
            if end != -1:
                fm_text = content[3:end].strip()
                for line in fm_text.split("\n"):
                    if ":" in line:
                        key, value = line.split(":", 1)
                        frontmatter[key.strip()] = value.strip()

        return {
            "path": str(relative),
            "title": frontmatter.get("title", title),
            "content": content,
            "frontmatter": frontmatter,
            "size_bytes": file_path.stat().st_size,
        }

    def _scan_data(self, file_path: Path, relative: Path) -> dict:
        return {
            "path": str(relative),
            "type": file_path.suffix.lstrip("."),
            "size_bytes": file_path.stat().st_size,
        }

    def _scan_asset(self, file_path: Path, relative: Path) -> dict:
        return {
            "path": str(relative),
            "type": file_path.suffix.lstrip("."),
            "size_bytes": file_path.stat().st_size,
        }

    def _extract_page_content(self, page_info: dict) -> dict:
        """从pageinfoextractcontent"""
        file_path = Path(page_info["absolute_path"])
        content = file_path.read_text(encoding="utf-8", errors="ignore")
        import re

        # remove script 和 style
        content = re.sub(r'<script[^>]*>.*?</script>', '', content, flags=re.DOTALL | re.IGNORECASE)
        content = re.sub(r'<style[^>]*>.*?</style>', '', content, flags=re.DOTALL | re.IGNORECASE)

        # extract body
        body_match = re.search(r'<body[^>]*>(.*?)</body>', content, re.DOTALL | re.IGNORECASE)
        body = body_match.group(1) if body_match else content

        # remove HTML 标签
        text = re.sub(r'<[^>]+>', ' ', body)
        # clean空白
        text = re.sub(r'\s+', ' ', text).strip()

        return {
            "source": page_info["path"],
            "type": "html",
            "title": page_info.get("title", ""),
            "description": page_info.get("description", ""),
            "body": text,
            "path": page_info["absolute_path"],
        }

    # ----------------------------------------
    # directory结构
    # ----------------------------------------

    def _build_structure(self) -> dict:
        """build directory结构"""
        structure = {}
        for item in self.source_path.iterdir():
            if self._is_ignored(item):
                continue
            if item.is_dir():
                structure[item.name] = {
                    "type": "directory",
                    "children": self._scan_directory(item, max_depth=3, current_depth=1),
                }
            else:
                structure[item.name] = {
                    "type": "file",
                    "size": item.stat().st_size,
                }
        return structure

    def _scan_directory(self, path: Path, max_depth: int, current_depth: int) -> dict:
        if current_depth >= max_depth:
            return {}
        result = {}
        for item in path.iterdir():
            if self._is_ignored(item):
                continue
            if item.is_dir():
                result[item.name] = {
                    "type": "directory",
                    "children": self._scan_directory(item, max_depth, current_depth + 1),
                }
            else:
                result[item.name] = {
                    "type": "file",
                    "size": item.stat().st_size,
                }
        return result

    # ----------------------------------------
    # ignore rules
    # ----------------------------------------

    def _is_ignored(self, path: Path) -> bool:
        """check应忽略"""
        ignore_dirs = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build", ".next", ".nuxt"}
        ignore_patterns = {".DS_Store", "Thumbs.db"}

        for part in path.parts:
            if part in ignore_dirs:
                return True

        if path.name in ignore_patterns:
            return True

        return False

    # ----------------------------------------
    # export
    # ----------------------------------------

    def export_report(self, output_path: str | Path) -> None:
        """exportscanreport"""
        result = self.scan()
        dump_yaml(result, output_path)
