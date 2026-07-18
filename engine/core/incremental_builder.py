"""engine/core/incremental_builder.py — Incremental Build Engine

Content hash caching + change detection + dependency tracking + incremental rebuild.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Set

from .cache_manager import CacheManager
from .utils import dump_json


class IncrementalBuilder:
    """Incremental build engine"""

    # Default supported languages
    DEFAULT_LANGS = ["en", "zh", "de", "fr", "es", "ru", "ar"]

    def __init__(self, cache_dir: Path | str, languages: list[str] | None = None):
        self.cache = CacheManager(Path(cache_dir) / "incremental")
        self.languages = languages or self.DEFAULT_LANGS

    # ----------------------------------------
    # Change Detection
    # ----------------------------------------

    def detect_changes(self, content_dir: Path) -> dict:
        """Detect changed files"""
        current_files = set()
        changes = {"added": [], "modified": [], "deleted": [], "unchanged": []}

        if not content_dir.exists():
            return changes

        # Scan current files
        for filepath in content_dir.rglob("*"):
            if filepath.is_file() and not filepath.name.startswith("."):
                rel_path = str(filepath.relative_to(content_dir))
                current_files.add(rel_path)
                current_hash = self.cache.get_file_hash(filepath)
                stored_hash = self.cache.hash_table.get(rel_path)

                if stored_hash is None:
                    changes["added"].append(rel_path)
                elif stored_hash != current_hash:
                    changes["modified"].append(rel_path)
                else:
                    changes["unchanged"].append(rel_path)

                self.cache.hash_table[rel_path] = current_hash

        # Detect deleted files
        for stored_path in list(self.cache.hash_table.keys()):
            if stored_path not in current_files and not Path(stored_path).is_absolute():
                changes["deleted"].append(stored_path)
                del self.cache.hash_table[stored_path]

        self.cache.save_hash_table()
        return changes

    # ----------------------------------------
    # Dependency Tracking
    # ----------------------------------------

    def get_affected_outputs(self, changes: dict) -> Set[str]:
        """Get affected output files based on changed files"""
        affected: set[str] = set()

        for filepath in changes["added"] + changes["modified"]:
            if filepath.startswith("products/"):
                product_slug = Path(filepath).stem
                for lang in self.languages:
                    affected.add(f"{lang}/products/{product_slug}/index.html")
            elif filepath.startswith("blog/"):
                blog_slug = Path(filepath).stem
                for lang in self.languages:
                    affected.add(f"{lang}/blog/{blog_slug}/index.html")
                    affected.add(f"{lang}/blog/index.html")
            elif filepath.startswith("news/"):
                news_slug = Path(filepath).stem
                for lang in self.languages:
                    affected.add(f"{lang}/news/{news_slug}/index.html")
                    affected.add(f"{lang}/news/index.html")
            elif filepath.startswith("solutions/"):
                sol_slug = Path(filepath).stem
                for lang in self.languages:
                    affected.add(f"{lang}/solutions/{sol_slug}/index.html")
                    affected.add(f"{lang}/solutions/index.html")
            elif filepath.startswith("templates/"):
                affected.add("*")
                break
            elif filepath.startswith("translations/"):
                lang = Path(filepath).stem
                affected.add(f"{lang}/*")
            elif filepath.endswith((".css", ".scss")):
                affected.add("assets/css/style.min.css")
            elif filepath.endswith((".yaml", ".yml")) and filepath.startswith("config"):
                affected.add("*")
                break

        # Deleted files → corresponding outputs also deleted
        for filepath in changes["deleted"]:
            if filepath.startswith("products/"):
                product_slug = Path(filepath).stem
                for lang in self.languages:
                    affected.add(f"DELETE:{lang}/products/{product_slug}/index.html")
            elif filepath.startswith("blog/"):
                blog_slug = Path(filepath).stem
                for lang in self.languages:
                    affected.add(f"DELETE:{lang}/blog/{blog_slug}/index.html")

        return affected

    # ----------------------------------------
    # report
    # ----------------------------------------

    def build_report(self, changes: dict, affected: Set[str]) -> dict:
        total_changed = (
            len(changes["added"]) + len(changes["modified"]) + len(changes["deleted"])
        )
        total_unchanged = len(changes["unchanged"])
        total = total_changed + total_unchanged

        return {
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "total_files": total,
            "changed_files": total_changed,
            "unchanged_files": total_unchanged,
            "added": changes["added"],
            "modified": changes["modified"],
            "deleted": changes["deleted"],
            "affected_outputs": sorted(affected),
            "skipped": total_unchanged,
            "efficiency": (
                f"{total_unchanged / total * 100:.1f}% files skipped" if total > 0 else "N/A"
            ),
            "cache_hit": total_unchanged > 0,
        }

    def save_report(self, report: dict, path: Path | str) -> None:
        dump_json(report, path)
