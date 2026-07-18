"""engine/core/hybrid_executor.py — local-AI 混合执行engine

任务 4 级级 + 智能route + cache + 预算manage. 
"""

from __future__ import annotations

import hashlib
import json
from enum import IntEnum
from pathlib import Path
from typing import Any, Callable, Optional

from .cache_manager import CacheManager


class TaskLevel(IntEnum):
    """任务执行level"""

    LEVEL_0_LOCAL_ONLY = 0  # 纯local(零 AI call)
    LEVEL_1_LOCAL_FIRST = 1  # local为主 + AI 增强
    LEVEL_2_AI_FIRST = 2  # AI 为主 + local后process
    LEVEL_3_AI_ONLY = 3  # 纯 AI


# Level 0 任务checklist(纯local, 零 AI call)
LEVEL_0_TASKS = {
    "html_generate", "css_minify", "css_prefix", "js_minify",
    "js_polyfill_inject", "image_convert", "image_compress",
    "sitemap_generate", "robots_generate", "hreflang_generate",
    "canonical_generate", "schema_generate", "rss_generate",
    "og_tag_generate", "url_redirect_generate", "link_check",
    "html_validate", "css_validate", "file_copy", "dir_structure",
    "date_format", "number_format", "currency_format",
    "color_culture_check", "holiday_color_switch",
    "browser_compat_check", "incremental_build", "deploy_upload",
}

# Level 1 任务checklist(local为主 + AI 增强)
LEVEL_1_TASKS = {
    "translate", "seo_optimize", "content_quality_check",
    "color_suggest", "browser_fix", "gsc_diagnose",
    "promo_copy_template",
}

# Level 2 任务checklist(AI 为主 + local后process)
LEVEL_2_TASKS = {
    "content_create", "promo_material", "competitor_analyze",
    "outreach_email", "push_adapt", "migrate_content_match",
}

# Level 3 任务checklist(纯 AI)
LEVEL_3_TASKS = {
    "smart_deploy", "ai_image_generate", "ai_video_generate",
    "rule_extract", "unknown_rule_discover", "brand_strategy",
    "geo_citation_analyze",
}


class HybridExecutor:
    """local-AI 混合执行engine"""

    def __init__(
        self,
        config: dict,
        cache_dir: Path,
        debug: bool = False,
        no_ai: bool = False,
    ):
        self.config = config
        self.cache = CacheManager(Path(cache_dir) / "hybrid")
        self.debug = debug
        self.no_ai = no_ai
        self.token_budget = config.get("token_budget", {})
        self.daily_spent = 0

    # ----------------------------------------
    # 任务levelroute
    # ----------------------------------------

    def get_task_level(self, task_name: str) -> TaskLevel:
        """get任务的执行level"""
        if task_name in LEVEL_0_TASKS:
            return TaskLevel.LEVEL_0_LOCAL_ONLY
        if task_name in LEVEL_1_TASKS:
            return TaskLevel.LEVEL_1_LOCAL_FIRST
        if task_name in LEVEL_2_TASKS:
            return TaskLevel.LEVEL_2_AI_FIRST
        if task_name in LEVEL_3_TASKS:
            return TaskLevel.LEVEL_3_AI_ONLY
        return TaskLevel.LEVEL_1_LOCAL_FIRST  # default Level 1

    def get_task_routing_table(self) -> dict[str, str]:
        """get完整任务route表"""
        table: dict[str, str] = {}
        for t in LEVEL_0_TASKS:
            table[t] = "L0_LOCAL_ONLY"
        for t in LEVEL_1_TASKS:
            table[t] = "L1_LOCAL_FIRST"
        for t in LEVEL_2_TASKS:
            table[t] = "L2_AI_FIRST"
        for t in LEVEL_3_TASKS:
            table[t] = "L3_AI_ONLY"
        return table

    # ----------------------------------------
    # cache
    # ----------------------------------------

    def _compute_hash(self, data: Any) -> str:
        return hashlib.sha256(
            json.dumps(data, sort_keys=True, ensure_ascii=False).encode()
        ).hexdigest()

    def _get_cache(self, cache_key: str) -> Optional[Any]:
        return self.cache.get_cached_result(cache_key)

    def _set_cache(self, cache_key: str, data: Any) -> None:
        self.cache.set_cached_result(cache_key, data)

    # ----------------------------------------
    # 执行
    # ----------------------------------------

    def execute(
        self,
        task_name: str,
        task_data: dict,
        local_fn: Callable | None = None,
        ai_fn: Callable | None = None,
    ) -> dict:
        """执行任务"""
        level = self.get_task_level(task_name)

        # debug /  AI mode: all任务走local
        if self.debug or self.no_ai:
            if local_fn:
                return local_fn(task_data)
            return {"status": "debug_placeholder", "data": task_data, "level": str(level)}

        # checkcache
        cache_key = self._compute_hash({"task": task_name, "data": task_data})
        cached = self._get_cache(cache_key)
        if cached is not None:
            return {**cached, "_cache_hit": True}

        # level执行
        if level == TaskLevel.LEVEL_0_LOCAL_ONLY:
            result = local_fn(task_data) if local_fn else {"status": "no_local_fn"}

        elif level == TaskLevel.LEVEL_1_LOCAL_FIRST:
            result = local_fn(task_data) if local_fn else {}
            if ai_fn and result.get("needs_ai_enhancement"):
                ai_result = ai_fn(task_data, result)
                result = {**result, **ai_result, "_ai_enhanced": True}

        elif level == TaskLevel.LEVEL_2_AI_FIRST:
            if ai_fn:
                result = ai_fn(task_data)
            else:
                result = {"status": "no_ai_fn"}
            if local_fn:
                post_result = local_fn(task_data, result)
                result = {**result, **post_result, "_post_processed": True}

        elif level == TaskLevel.LEVEL_3_AI_ONLY:
            if ai_fn:
                result = ai_fn(task_data)
            else:
                result = {
                    "status": "no_ai_fn",
                    "error": "此任务需要 AI 但provide AI 函",
                }

        # cache结果
        self._set_cache(cache_key, result)

        return result

    # ----------------------------------------
    # status / report
    # ----------------------------------------

    def status(self) -> dict:
        return {
            "debug": self.debug,
            "no_ai": self.no_ai,
            "daily_spent": self.daily_spent,
            "daily_budget": self.token_budget.get("daily", "unlimited"),
            "cache_stats": self.cache.stats(),
            "task_routing": {
                "L0": len(LEVEL_0_TASKS),
                "L1": len(LEVEL_1_TASKS),
                "L2": len(LEVEL_2_TASKS),
                "L3": len(LEVEL_3_TASKS),
            },
        }

    def estimate_cost(self, task_name: str | None = None) -> dict:
        """估算 token 成本"""
        # simplify估算: L0=0, L1=1k, L2=5k, L3=10k
        cost_map = {0: 0, 1: 1000, 2: 5000, 3: 10000}
        if task_name:
            level = self.get_task_level(task_name)
            return {
                "task": task_name,
                "level": str(level),
                "estimated_tokens": cost_map[level],
                "estimated_cost_usd": cost_map[level] * 0.00001,
            }
        return {
            "average_cost_per_task": sum(cost_map.values()) / 4,
            "cost_by_level": {f"L{k}": v for k, v in cost_map.items()},
        }
