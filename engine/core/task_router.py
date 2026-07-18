"""engine/core/task_router.py — 任务route

based on 4 级级的智能任务route. 
"""

from __future__ import annotations

from typing import Any

from .hybrid_executor import (
    LEVEL_0_TASKS,
    LEVEL_1_TASKS,
    LEVEL_2_TASKS,
    LEVEL_3_TASKS,
    HybridExecutor,
    TaskLevel,
)


class TaskRouter:
    """任务route器"""

    def __init__(self, executor: HybridExecutor):
        self.executor = executor
        self.custom_routes: dict[str, TaskLevel] = {}

    def set_route(self, task_name: str, level: int) -> None:
        """manualsettings任务level"""
        self.custom_routes[task_name] = TaskLevel(level)

    def get_route(self, task_name: str) -> TaskLevel:
        """get任务的routelevel(自定义priority)"""
        if task_name in self.custom_routes:
            return self.custom_routes[task_name]
        return self.executor.get_task_level(task_name)

    def show_routes(self) -> dict[str, dict[str, str]]:
        """显示完整route表"""
        all_tasks = (
            LEVEL_0_TASKS | LEVEL_1_TASKS | LEVEL_2_TASKS | LEVEL_3_TASKS
        )
        result: dict[str, dict[str, str]] = {}
        for task in sorted(all_tasks):
            level = self.get_route(task)
            result[task] = {
                "level": str(level),
                "description": _task_description(task),
                "custom": "" if task in self.custom_routes else "",
            }
        return result

    def categorize(self) -> dict[str, list[str]]:
        """level组all任务"""
        return {
            "L0_LOCAL_ONLY": sorted(LEVEL_0_TASKS),
            "L1_LOCAL_FIRST": sorted(LEVEL_1_TASKS),
            "L2_AI_FIRST": sorted(LEVEL_2_TASKS),
            "L3_AI_ONLY": sorted(LEVEL_3_TASKS),
        }


def _task_description(task_name: str) -> str:
    descriptions = {
        "html_generate": "generate HTML",
        "css_minify": "CSS compress",
        "translate": "translation",
        "seo_optimize": "SEO optimize",
        "content_create": "contentcreate",
        "smart_deploy": "智能deploy",
        "ai_image_generate": "AI 图片generate",
    }
    return descriptions.get(task_name, task_name)
