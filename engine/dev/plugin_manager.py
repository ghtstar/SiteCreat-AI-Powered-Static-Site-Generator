"""engine/dev/plugin_manager.py — Plugin Manager

PluginManager — Plugin load/manage/Hook system
"""

from __future__ import annotations

import importlib
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Optional


class PluginManager:
    """Plugin Manager"""

    HOOKS = [
        "before_build",        # before build
        "after_build",         # after build
        "before_render",       # before render
        "after_render",        # after render
        "before_deploy",       # before deploy
        "after_deploy",        # after deploy
        "content_create",      # content create
        "content_update",      # content update
        "content_delete",      # content delete
        "template_render",     # template render
        "seo_optimize",        # SEO optimize
        "i18n_translate",      # translation
    ]

    def __init__(self):
        self._plugins: dict[str, dict] = {}
        self._hooks: dict[str, list[Callable]] = {hook: [] for hook in self.HOOKS}

    def register(self, name: str, plugin: Any, config: dict | None = None) -> dict:
        """Register plugin"""
        if name in self._plugins:
            return {"error": f"Plugin exists: {name}"}

        plugin_info = {
            "name": name,
            "plugin": plugin,
            "config": config or {},
            "registered_at": datetime.now().isoformat(timespec="seconds"),
            "active": True,
        }

        if hasattr(plugin, "register_hooks"):
            plugin.register_hooks(self)

        self._plugins[name] = plugin_info
        return {"status": "registered", "name": name}

    def unregister(self, name: str) -> dict:
        """Unregister plugin"""
        if name not in self._plugins:
            return {"error": f"Plugin not exists: {name}"}

        plugin = self._plugins[name]["plugin"]
        for hook_name in self._hooks:
            self._hooks[hook_name] = [
                (callback, plugin_name) for callback, plugin_name in self._hooks[hook_name]
                if plugin_name != name
            ]

        del self._plugins[name]
        return {"status": "unregistered", "name": name}

    def list_plugins(self) -> list[dict]:
        """List plugins"""
        return [
            {
                "name": p["name"],
                "active": p["active"],
                "registered_at": p["registered_at"],
            }
            for p in self._plugins.values()
        ]

    def enable(self, name: str) -> dict:
        """Enable plugin"""
        if name in self._plugins:
            self._plugins[name]["active"] = True
            return {"status": "enabled", "name": name}
        return {"error": "Plugin not exists"}

    def disable(self, name: str) -> dict:
        """Disable plugin"""
        if name in self._plugins:
            self._plugins[name]["active"] = False
            return {"status": "disabled", "name": name}
        return {"error": "Plugin not exists"}

    def add_hook(self, hook_name: str, callback: Callable, plugin_name: str = "") -> None:
        """Add hook"""
        if hook_name not in self._hooks:
            self._hooks[hook_name] = []
        self._hooks[hook_name].append((callback, plugin_name))

    def remove_hook(self, hook_name: str, callback: Callable) -> None:
        """Remove hook"""
        if hook_name in self._hooks:
            self._hooks[hook_name] = [
                (cb, pn) for cb, pn in self._hooks[hook_name] if cb != callback
            ]

    def run_hook(self, hook_name: str, *args, **kwargs) -> list[Any]:
        """Run hook"""
        results = []
        if hook_name not in self._hooks:
            return results

        for callback, plugin_name in self._hooks[hook_name]:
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
        """List all hooks"""
        return {
            hook: len(callbacks) for hook, callbacks in self._hooks.items()
        }

    def load_from_file(self, file_path: str) -> dict:
        """Load plugin from file"""
        path = Path(file_path)
        if not path.exists():
            return {"error": f"File not found: {file_path}"}

        try:
            spec = importlib.util.spec_from_file_location(path.stem, path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)

            plugin_class = None
            for attr_name in dir(module):
                attr = getattr(module, attr_name)
                if isinstance(attr, type) and hasattr(attr, "register_hooks"):
                    plugin_class = attr
                    break

            if plugin_class:
                plugin = plugin_class()
                return self.register(path.stem, plugin)
            return {"error": "Plugin not found"}

        except Exception as e:
            return {"error": str(e)}

    def load_from_directory(self, dir_path: str) -> dict:
        """Load all plugins from directory"""
        path = Path(dir_path)
        if not path.exists():
            return {"error": f"Directory not exists: {dir_path}"}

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

    def search_marketplace(self, query: str) -> list[dict]:
        """Search plugin marketplace (placeholder)"""
        return [
            {
                "name": f"plugin-{query}",
                "description": f"Plugin: {query}",
                "version": "1.0.0",
                "downloads": 1000,
                "rating": 4.5,
            },
        ]

    def install_from_marketplace(self, plugin_name: str) -> dict:
        """Install from marketplace"""
        return {
            "plugin": plugin_name,
            "status": "installed",
            "message": "placeholder implementation",
        }
