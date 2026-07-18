"""engine/core/cache_manager.py — cache management器

SHA-256 哈希cache + 增量buildsupport. 
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .utils import dump_json, ensure_dir, load_json, sha256_bytes, sha256_file, sha256_str


class CacheManager:
    """file哈希cache management器"""

    def __init__(self, cache_dir: Path | str):
        self.cache_dir = ensure_dir(Path(cache_dir))
        self.hash_table_path = self.cache_dir / "hash_table.json"
        self.hash_table: dict[str, str] = self._load_hash_table()
        self._stats = {"hits": 0, "misses": 0, "writes": 0}

    # ----------------------------------------
    # 哈希表 IO
    # ----------------------------------------

    def _load_hash_table(self) -> dict[str, str]:
        if self.hash_table_path.exists():
            return load_json(self.hash_table_path) or {}
        return {}

    def save_hash_table(self) -> None:
        dump_json(self.hash_table, self.hash_table_path)

    # ----------------------------------------
    # file哈希
    # ----------------------------------------

    def get_file_hash(self, path: Path | str) -> str:
        return sha256_file(path)

    def is_changed(self, path: Path | str) -> bool:
        """checkfile变更"""
        p = Path(path)
        if not p.exists():
            return False
        rel = str(p)
        current = self.get_file_hash(p)
        stored = self.hash_table.get(rel)
        if stored is None:
            self._stats["misses"] += 1
            self.hash_table[rel] = current
            return True
        if stored != current:
            self._stats["misses"] += 1
            self.hash_table[rel] = current
            return True
        self._stats["hits"] += 1
        return False

    def update_hash(self, path: Path | str, hash_value: str | None = None) -> None:
        p = Path(path)
        h = hash_value or (sha256_file(p) if p.exists() else None)
        if h:
            self.hash_table[str(p)] = h
            self._stats["writes"] += 1

    def remove_hash(self, path: Path | str) -> None:
        self.hash_table.pop(str(path), None)

    # ----------------------------------------
    # content哈希(于 AI call cache)
    # ----------------------------------------

    def get_content_hash(self, content: str | dict | bytes) -> str:
        if isinstance(content, bytes):
            return sha256_bytes(content)
        if isinstance(content, dict):
            return sha256_str(json.dumps(content, sort_keys=True, ensure_ascii=False))
        return sha256_str(content)

    def get_cached_result(self, cache_key: str) -> Any | None:
        """get AI call cache结果"""
        cache_file = self.cache_dir / f"ai_{cache_key}.json"
        if cache_file.exists():
            return load_json(cache_file)
        return None

    def set_cached_result(self, cache_key: str, result: Any) -> None:
        cache_file = self.cache_dir / f"ai_{cache_key}.json"
        dump_json(result, cache_file)

    # ----------------------------------------
    # clean
    # ----------------------------------------

    def clear(self) -> None:
        """清allcache"""
        import shutil

        if self.cache_dir.exists():
            shutil.rmtree(self.cache_dir)
        self.cache_dir = ensure_dir(self.cache_dir)
        self.hash_table = {}
        self._stats = {"hits": 0, "misses": 0, "writes": 0}

    def clear_ai_cache(self) -> int:
        """only clear AI call cache"""
        count = 0
        for f in self.cache_dir.glob("ai_*.json"):
            f.unlink()
            count += 1
        return count

    # ----------------------------------------
    # statistics
    # ----------------------------------------

    def stats(self) -> dict[str, int]:
        return {
            **self._stats,
            "total_entries": len(self.hash_table),
            "hit_rate": (
                f"{self._stats['hits'] / max(1, self._stats['hits'] + self._stats['misses']) * 100:.1f}%"
            ),
        }
