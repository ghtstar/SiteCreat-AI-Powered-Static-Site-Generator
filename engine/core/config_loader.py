"""engine/core/config_loader.py — configurationload与校验

configuration层(从高低): 
1. command行参
2. 环境variable
3. siteconfiguration sites/<site>/config/
4. 全局configuration ~/.sitecreat/config.yaml
5. 内置default值
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from .utils import dump_yaml, engine_root, global_config_path, load_yaml, project_root, site_path


# ============================================================
# defaultconfiguration
# ============================================================

DEFAULTS: dict[str, Any] = {
    "version": "2.0.0",
    "site": {"name": "", "domain": "", "languages": ["en"], "default_language": "en"},
    "build": {
        "output_dir": "output/",
        "minify": True,
        "incremental": False,
        "parallel": True,
    },
    "ai": {
        "enabled": True,
        "provider": "anthropic",
        "model": "claude-sonnet-4-20250514",
        "api_key_env": "ANTHROPIC_API_KEY",
        "debug_placeholder": True,
    },
    "hybrid": {
        "default_level": 1,
        "daily_token_budget": 100000,
        "cache_enabled": True,
    },
    "logging": {"level": "INFO", "file": "logs/sitecreat.log"},
}


class ConfigLoader:
    """configurationload器: merge多层的configuration"""

    def __init__(self, site: str | None = None, config_path: str | None = None):
        self.site_name = site
        self.config_path = config_path
        self._config: dict[str, Any] = {}
        self._load()

    # ----------------------------------------
    # load流程
    # ----------------------------------------

    def _load(self) -> None:
        # 1. 内置default
        cfg = _deep_copy(DEFAULTS)

        # 2. 全局configuration ~/.sitecreat/config.yaml
        global_cfg = load_yaml(global_config_path())
        if global_cfg:
            cfg = _deep_merge(cfg, global_cfg)

        # 3. 指定的 --config file
        if self.config_path:
            custom = load_yaml(self.config_path)
            if custom:
                cfg = _deep_merge(cfg, custom)

        # 4. siteconfiguration
        if self.site_name:
            site_cfg_dir = site_path(self.site_name) / "config"
            if site_cfg_dir.exists():
                for yaml_file in sorted(site_cfg_dir.glob("*.yaml")):
                    site_cfg = load_yaml(yaml_file)
                    if site_cfg:
                        cfg = _deep_merge(cfg, site_cfg)

        # 5. 环境variableoverride
        cfg = self._apply_env(cfg)

        self._config = cfg

    def _apply_env(self, cfg: dict) -> dict:
        env_map = {
            "SITECREAT_SITE": ("site", "name"),
            "SITECREAT_LANG": ("site", "default_language"),
            "SITECREAT_DOMAIN": ("site", "domain"),
            "SITECREAT_DEBUG": ("_debug", None),
            "SITECREAT_NO_AI": ("ai", "enabled"),
            "SITECREAT_FORMAT": ("_format", None),
        }
        for env_key, (cfg_section, cfg_field) in env_map.items():
            env_val = os.environ.get(env_key)
            if env_val is None:
                continue
            if env_key == "SITECREAT_DEBUG":
                cfg.setdefault("_runtime", {})["debug"] = env_val.lower() in ("1", "true", "yes")
            elif env_key == "SITECREAT_NO_AI":
                cfg.setdefault("ai", {})["enabled"] = env_val.lower() not in ("1", "true", "yes")
            elif env_key == "SITECREAT_FORMAT":
                cfg.setdefault("_runtime", {})["format"] = env_val
            else:
                section = cfg.setdefault(cfg_section, {})
                if cfg_field:
                    section[cfg_field] = env_val
        return cfg

    # ----------------------------------------
    # access
    # ----------------------------------------

    def get(self, dotted_key: str, default: Any = None) -> Any:
        """通过点号pathaccessconfiguration: cfg.get('ai.model')"""
        cur = self._config
        for key in dotted_key.split("."):
            if not isinstance(cur, dict) or key not in cur:
                return default
            cur = cur[key]
        return cur

    def set(self, dotted_key: str, value: Any) -> None:
        """通过点号pathsettingsconfiguration"""
        cur = self._config
        keys = dotted_key.split(".")
        for key in keys[:-1]:
            if key not in cur or not isinstance(cur[key], dict):
                cur[key] = {}
            cur = cur[key]
        cur[keys[-1]] = value

    def all(self) -> dict[str, Any]:
        return _deep_copy(self._config)

    def save_global(self) -> None:
        """save全局config file"""
        dump_yaml(self._config, global_config_path())

    def save_site(self, site_name: str | None = None) -> None:
        """savesiteconfiguration"""
        site = site_name or self.site_name
        if not site:
            raise ValueError("指定site name")
        target = site_path(site) / "config" / "site.yaml"
        dump_yaml(self._config, target)


# ============================================================
# helper函
# ============================================================

def _deep_copy(obj: Any) -> Any:
    """深度拷贝(针对 dict/list)"""
    import copy

    return copy.deepcopy(obj)


def _deep_merge(base: dict, override: dict) -> dict:
    """深度merge: override priority于 base"""
    result = _deep_copy(base)
    for key, val in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(val, dict):
            result[key] = _deep_merge(result[key], val)
        else:
            result[key] = _deep_copy(val)
    return result


# ============================================================
# 便捷函
# ============================================================

def load_site_config(site_name: str) -> dict[str, Any]:
    """load指定site的mergeconfiguration(全局+site)"""
    loader = ConfigLoader(site=site_name)
    return loader.all()


def get_site_dir(site_name: str) -> Path:
    """returnsitedirectory, notexists则抛出"""
    p = site_path(site_name)
    if not p.exists():
        raise FileNotFoundError(f"sitenotexists: {p}")
    return p


def list_sites() -> list[str]:
    """listallsite"""
    sdir = project_root() / "sites"
    if not sdir.exists():
        return []
    return sorted([d.name for d in sdir.iterdir() if d.is_dir() and not d.name.startswith("_")])
