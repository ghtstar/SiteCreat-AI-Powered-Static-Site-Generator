"""Site Builder

Read content YAML files and render them into perfect static HTML pages.
"""

import os
import yaml
from datetime import datetime

from .models.content_model import DIR_TO_TYPE
from .templates.template_engine import TemplateEngine
from .crud.link_manager import LinkManager


class SiteBuilder:
    """Site Builder — Render content into static HTML"""

    def __init__(self, site_dir: str):
        self.site_dir = site_dir
        self.content_dir = os.path.join(site_dir, "content")
        self.output_dir = os.path.join(site_dir, "output")
        self.engine = TemplateEngine(site_dir)
        self.link_manager = LinkManager(site_dir)
        self.config = self._load_config()

    def build(self, clean: bool = False) -> dict:
        """Build the entire site

        Args:
            clean: Whether to clean old output

        Returns:
            Build statistics
        """
        print(f"[Build] Starting site build: {self.site_dir}")

        # Clean old output
        if clean and os.path.exists(self.output_dir):
            import shutil
            shutil.rmtree(self.output_dir)
        os.makedirs(self.output_dir, exist_ok=True)

        # Load all contents
        contents = self._load_all_contents()
        print(f"[Build] Loaded {len(contents)} content items")

        # Render all pages
        pages = self.engine.render_all(contents, self.config)
        print(f"[Build] Rendered {len(pages)} pages")

        # Write files
        written = 0
        for url_path, html in pages.items():
            filepath = self._url_to_filepath(url_path)
            os.makedirs(os.path.dirname(filepath), exist_ok=True)
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(html)
            written += 1

        # Generate sitemap.xml
        self._generate_sitemap(pages.keys())

        # Generate robots.txt
        self._generate_robots()

        stats = {
            "contents_count": len(contents),
            "pages_generated": written,
            "output_dir": self.output_dir,
            "build_time": datetime.now().isoformat(),
        }

        print(f"[Build] Build completed: {written} pages → {self.output_dir}")
        return stats

    def _load_config(self) -> dict:
        """Load site configuration"""
        config_path = os.path.join(self.site_dir, "config", "site.yaml")
        if os.path.exists(config_path):
            with open(config_path, "r", encoding="utf-8") as f:
                return yaml.safe_load(f) or {}
        return {
            "site_name": "SiteCreat",
            "site_url": "https://sitecreat.com",
            "lang": "en",
            "theme": "industrial-b2b",
        }

    def _load_all_contents(self) -> list:
        """Load all content files"""
        contents = []

        if not os.path.isdir(self.content_dir):
            return contents

        for dirname in os.listdir(self.content_dir):
            dir_path = os.path.join(self.content_dir, dirname)
            if not os.path.isdir(dir_path):
                continue

            ctype = DIR_TO_TYPE.get(dirname, dirname.rstrip("s"))

            for filename in sorted(os.listdir(dir_path)):
                if not filename.endswith((".yaml", ".yml")):
                    continue

                filepath = os.path.join(dir_path, filename)
                with open(filepath, "r", encoding="utf-8") as f:
                    data = yaml.safe_load(f) or {}

                data["_type"] = ctype
                data["_filepath"] = filepath
                contents.append(data)

        return contents

    def _url_to_filepath(self, url_path: str) -> str:
        """Convert URL path to file path"""
        path = url_path.strip("/")

        if not path:
            return os.path.join(self.output_dir, "index.html")

        # Directory path → directory/index.html
        return os.path.join(self.output_dir, path, "index.html")

    def _generate_sitemap(self, urls):
        """Generate sitemap.xml"""
        site_url = self.config.get("site_url", "")
        urls_xml = "\n".join(
            f"  <url><loc>{site_url}{url}</loc></url>"
            for url in sorted(urls)
        )

        xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
{urls_xml}
</urlset>"""

        filepath = os.path.join(self.output_dir, "sitemap.xml")
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(xml)
        print(f"[Build] Generated sitemap.xml ({len(list(urls))} URLs)")

    def _generate_robots(self):
        """Generate robots.txt"""
        site_url = self.config.get("site_url", "")
        content = f"""User-agent: *
Allow: /
Sitemap: {site_url}/sitemap.xml
"""
        filepath = os.path.join(self.output_dir, "robots.txt")
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)