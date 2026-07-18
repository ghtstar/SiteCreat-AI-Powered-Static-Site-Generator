"""engine/dev/plugin_manager.py — 插件manage器

PluginManager — 插件load/manage/Hook system
"""

from __future__ import annotations

import importlib
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Optional


class PluginManager:
    """插件manage器"""

    # Hook 点
    HOOKS = [
        "before_build",        # build前
        "after_build",         # build后
        "before_render",       # 渲染前
        "after_render",        # 渲染后
        "before_deploy",       # deploy前
        "after_deploy",        # deploy后
        "content_create",      # contentcreate
        "content_update",      # contentupdate
        "content_delete",      # contentdelete
        "template_render",     # template渲染
        "seo_optimize",        # SEO optimize
        "i18n_translate",      # translation
    ]

    def __init__(self):
        self._plugins: dict[str, dict] = {}
        self._hooks: dict[str, list[Callable]] = {hook: [] for hook in self.HOOKS}

    # ----------------------------------------
    # 插件manage
    # ----------------------------------------

    def register(self, name: str, plugin: Any, config: dict | None = None) -> dict:
        """register插件"""
        if name in self._plugins:
            return {"error": f"插件exists: {name}"}

        plugin_info = {
            "name": name,
            "plugin": plugin,
            "config": config or {},
            "registered_at": datetime.now().isoformat(timespec="seconds"),
            "active": True,
        }

        # register hooks
        if hasattr(plugin, "register_hooks"):
            plugin.register_hooks(self)

        self._plugins[name] = plugin_info
        return {"status": "registered", "name": name}

    def unregister(self, name: str) -> dict:
        """注销插件"""
        if name not in self._plugins:
            return {"error": f"插件notexists: {name}"}

        # 从 hooks remove
        plugin = self._plugins[name]["plugin"]
        for hook_name in self._hooks:
            self._hooks[hook_name] = [
                (callback, plugin_name) for callback, plugin_name in self._hooks[hook_name]
                if plugin_name != name
            ]

        del self._plugins[name]
        return {"status": "unregistered", "name": name}

    def list_plugins(self) -> list[dict]:
        """list插件"""
        return [
            {
                "name": p["name"],
                "active": p["active"],
                "registered_at": p["registered_at"],
            }
            for p in self._plugins.values()
        ]

    def enable(self, name: str) -> dict:
        """enable插件"""
        if name in self._plugins:
            self._plugins[name]["active"] = True
            return {"status": "enabled", "name": name}
        return {"error": "插件notexists"}

    def disable(self, name: str) -> dict:
        """disable插件"""
        if name in self._plugins:
            self._plugins[name]["active"] = False
            return {"status": "disabled", "name": name}
        return {"error": "插件notexists"}

    # ----------------------------------------
    # Hook system
    # ----------------------------------------

    def add_hook(self, hook_name: str, callback: Callable, plugin_name: str = "") -> None:
        """add hook"""
        if hook_name not in self._hooks:
            self._hooks[hook_name] = []
        self._hooks[hook_name].append((callback, plugin_name))

    def remove_hook(self, hook_name: str, callback: Callable) -> None:
        """remove hook"""
        if hook_name in self._hooks:
            self._hooks[hook_name] = [
                (cb, pn) for cb, pn in self._hooks[hook_name] if cb != callback
            ]

    def run_hook(self, hook_name: str, *args, **kwargs) -> list[Any]:
        """run hook"""
        results = []
        if hook_name not in self._hooks:
            return results

        for callback, plugin_name in self._hooks[hook_name]:
            # check插件活跃
            if plugin_name and plugin_name in self._plugins:
                if not self._plugins[plugin_name]["active"]:
                    continue

            try:
                result = callback(*args, **kwargs)
                results.append(result)
            except Exception as e:
                results.append({"error": str(e), "plugin": plugin_name})

        return results

    def list_hooks(self) -> dict:
        """listall hook"""
        return {
            hook: len(callbacks) for hook, callbacks in self._hooks.items()
        }

    # ----------------------------------------
    # 插件load
    # ----------------------------------------

    def load_from_file(self, file_path: str) -> dict:
        """从fileload插件"""
        path = Path(file_path)
        if not path.exists():
            return {"error": f"File not found: {file_path}"}

        try:
            # 动态import
            spec = importlib.util.spec_from_file_location(path.stem, path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)

            # 查找插件
            plugin_class = None
            for attr_name in dir(module):
                attr = getattr(module, attr_name)
                if isinstance(attr, type) and hasattr(attr, "register_hooks"):
                    plugin_class = attr
                    break

            if plugin_class:
                plugin = plugin_class()
                return self.register(path.stem, plugin)
            return {"error": "not found插件"}

        except Exception as e:
            return {"error": str(e)}

    def load_from_directory(self, dir_path: str) -> dict:
        """从directoryloadall插件"""
        path = Path(dir_path)
        if not path.exists():
            return {"error": f"directorynotexists: {dir_path}"}

        loaded = 0
        errors = 0
        for file_path in path.glob("*.py"):
            if file_path.name.startswith("_"):
                continue
            result = self.load_from_file(str(file_path))
            if "error" in result:
                errors += 1
            else:
                loaded += 1

        return {"loaded": loaded, "errors": errors}

    # ----------------------------------------
    # 插件市场
    # ----------------------------------------

    def search_marketplace(self, query: str) -> list[dict]:
        """search插件市场(placeholder)"""
        return [
            {
                "name": f"plugin-{query}",
                "description": f"插件: {query}",
                "version": "1.0.0",
                "downloads": 1000,
                "rating": 4.5,
            },
        ]

    def install_from_marketplace(self, plugin_name: str) -> dict:
        """从市场install"""
        return {
            "plugin": plugin_name,
            "status": "installed",
            "message": "placeholder implementation",
        }
