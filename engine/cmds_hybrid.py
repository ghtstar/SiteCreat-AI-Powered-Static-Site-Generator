"""engine/cmds_hybrid.py — hybrid command group

Implemented according to plan document command list.
"""

from __future__ import annotations

from datetime import datetime

import click

from .cmds_base import emit, make_group, require_site
from .core.utils import load_yaml, dump_yaml, site_path


def _hybrid_config_path(ctx):
    return site_path(ctx.site) / ".sitecreat" / "hybrid.yaml"


def register(cli, Ctx, pass_ctx):
    group = make_group(cli, "hybrid", "Local-AI hybrid execution")

    @group.command(name="status", help="Show local-AI hybrid execution status")
    @click.pass_obj
    def status(ctx):
        require_site(ctx)
        cfg = load_yaml(_hybrid_config_path(ctx)) or {}
        result = {
            "action": "hybrid_status",
            "enabled": cfg.get("enabled", True),
            "cache_enabled": cfg.get("cache_enabled", True),
            "local_first": cfg.get("local_first", True),
            "ai_fallback": cfg.get("ai_fallback", True),
            "total_tasks": cfg.get("total_tasks", 0),
            "local_tasks": cfg.get("local_tasks", 0),
            "ai_tasks": cfg.get("ai_tasks", 0),
            "cache_hits": cfg.get("cache_hits", 0),
            "last_sync": cfg.get("last_sync"),
        }
        emit(ctx, result)

    @group.command(name="route", help="Task routing")
    @click.option("--show", is_flag=True)
    @click.option("--set", "set_", nargs=2)
    @click.pass_obj
    def route(ctx, show, set_):
        require_site(ctx)
        cfg = load_yaml(_hybrid_config_path(ctx)) or {}
        routes = cfg.get("routes", {})

        if set_:
            task_type, handler = set_
            routes[task_type] = handler
            cfg["routes"] = routes
            dump_yaml(cfg, _hybrid_config_path(ctx))
            emit(ctx, {"action": "hybrid_route", "status": "updated", "task_type": task_type, "handler": handler})
            return

        if show:
            emit(ctx, {"action": "hybrid_route", "status": "show", "routes": routes})
            return

        emit(ctx, {"action": "hybrid_route", "status": "show", "routes": routes})

    @group.command(name="cost", help="Token cost")
    @click.option("--estimate", is_flag=True)
    @click.option("--report", is_flag=True)
    @click.option("--task")
    @click.option("--period")
    @click.pass_obj
    def cost(ctx, estimate, report, task, period):
        require_site(ctx)
        cfg = load_yaml(_hybrid_config_path(ctx)) or {}
        usage = cfg.get("usage", {})

        if estimate and task:
            estimate_tokens = len(task) * 2
            estimate_cost = estimate_tokens * 0.000002
            result = {
                "action": "hybrid_cost",
                "mode": "estimate",
                "task": task[:50] + "..." if len(task) > 50 else task,
                "estimated_tokens": estimate_tokens,
                "estimated_cost_usd": estimate_cost,
            }
            emit(ctx, result)
            return

        if report:
            total_tokens = usage.get("total_tokens", 0)
            total_cost = usage.get("total_cost_usd", 0)
            result = {
                "action": "hybrid_cost",
                "mode": "report",
                "period": period or "all",
                "total_tokens": total_tokens,
                "total_cost_usd": total_cost,
                "average_cost_per_task": total_cost / max(1, usage.get("total_tasks", 1)),
                "usage_by_model": usage.get("by_model", {}),
            }
            emit(ctx, result)
            return

        emit(ctx, {"action": "hybrid_cost", "status": "summary", "usage": usage})

    @group.command(name="budget", help="Budget")
    @click.option("--set", "set_", nargs=2)
    @click.pass_obj
    def budget(ctx, set_):
        require_site(ctx)
        cfg = load_yaml(_hybrid_config_path(ctx)) or {}

        if set_:
            key, value = set_
            try:
                value = float(value)
            except ValueError:
                pass
            cfg["budget"] = cfg.get("budget", {})
            cfg["budget"][key] = value
            dump_yaml(cfg, _hybrid_config_path(ctx))
            emit(ctx, {"action": "hybrid_budget", "status": "updated", "key": key, "value": value})
            return

        emit(ctx, {"action": "hybrid_budget", "status": "show", "budget": cfg.get("budget", {})})

    @group.command(name="cache", help="Cache")
    @click.option("--stats", is_flag=True)
    @click.pass_obj
    def cache(ctx, stats):
        require_site(ctx)
        cfg = load_yaml(_hybrid_config_path(ctx)) or {}
        cache_stats = cfg.get("cache_stats", {})

        if stats:
            result = {
                "action": "hybrid_cache",
                "mode": "stats",
                "total_entries": cache_stats.get("total_entries", 0),
                "hits": cache_stats.get("hits", 0),
                "misses": cache_stats.get("misses", 0),
                "hit_rate": round(cache_stats.get("hits", 0) / max(1, cache_stats.get("hits", 0) + cache_stats.get("misses", 0)) * 100, 2),
                "size_bytes": cache_stats.get("size_bytes", 0),
                "last_cleanup": cache_stats.get("last_cleanup"),
            }
            emit(ctx, result)
            return

        emit(ctx, {"action": "hybrid_cache", "status": "summary", "cache_stats": cache_stats})

    @group.command(name="cost-estimate", help="Cost estimate")
    @click.option("--task")
    @click.pass_obj
    def cost_estimate(ctx, task):
        require_site(ctx)
        if task:
            estimate_tokens = len(task) * 2
            estimate_cost = estimate_tokens * 0.000002
            result = {
                "action": "hybrid_cost_estimate",
                "task": task[:50] + "..." if len(task) > 50 else task,
                "estimated_tokens": estimate_tokens,
                "estimated_cost_usd": estimate_cost,
                "breakdown": {
                    "input_tokens": estimate_tokens // 2,
                    "output_tokens": estimate_tokens // 2,
                    "model": "gpt-4o-mini",
                    "rate_per_1k_tokens": 0.002,
                },
            }
        else:
            result = {
                "action": "hybrid_cost_estimate",
                "error": "Please provide --task parameter",
            }
        emit(ctx, result)