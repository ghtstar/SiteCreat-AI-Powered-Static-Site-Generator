"""engine/core/utils.py — Utility function collection

Provides path, IO, YAML, string, terminal output and other basic utilities.
All engine submodules get shared tools through this module.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable

import yaml


# ============================================================
# Path utilities
# ============================================================

def project_root() -> Path:
    """Return project root directory (parent of engine/)"""
    return Path(__file__).resolve().parents[2]


def engine_root() -> Path:
    """Return engine/ directory"""
    return Path(__file__).resolve().parents[1]


def data_dir() -> Path:
    """Return data/ directory"""
    return project_root() / "data"


def shared_dir() -> Path:
    """Return shared/ directory"""
    return project_root() / "shared"


def sites_dir() -> Path:
    """Return sites/ directory"""
    env = os.environ.get("SITECREAT_SITES_DIR")
    return Path(env) if env else project_root() / "sites"


def site_path(site_name: str) -> Path:
    """Return specified site directory"""
    return sites_dir() / site_name


def global_config_path() -> Path:
    """Return global config path ~/.sitecreat/config.yaml"""
    return Path.home() / ".sitecreat" / "config.yaml"


# ============================================================
# YAML / JSON IO
# ============================================================

def load_yaml(path: Path | str) -> Any:
    """Load YAML file, return empty dict if not exists"""
    p = Path(path)
    if not p.exists():
        return {}
    try:
        with open(p, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}
    except yaml.YAMLError as e:
        print(f"⚠️  YAML parsing error ({p}): {e}", file=sys.stderr)
        return {}


def dump_yaml(data: Any, path: Path | str) -> None:
    """Write YAML file"""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        yaml.dump(data, f, allow_unicode=True, default_flow_style=False, sort_keys=False)


def load_json(path: Path | str) -> Any:
    p = Path(path)
    if not p.exists():
        return {}
    with open(p, "r", encoding="utf-8") as f:
        return json.load(f)


def dump_json(data: Any, path: Path | str, indent: int = 2) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=indent, default=str)


# ============================================================
# Hash / Cache
# ============================================================

def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path | str) -> str:
    return sha256_bytes(Path(path).read_bytes())


def sha256_str(text: str) -> str:
    return sha256_bytes(text.encode("utf-8"))


def sha256_dict(data: dict) -> str:
    return sha256_str(json.dumps(data, sort_keys=True, ensure_ascii=False))


# ============================================================
# String / Slug
# ============================================================

_SLUG_RE = re.compile(r"[^a-z0-9-]+")
_MULTIPLE_DASH_RE = re.compile(r"-+")


def slugify(text: str, separator: str = "-") -> str:
    """Generate URL-friendly slug"""
    text = text.lower().strip()
    text = text.replace(" ", separator)
    text = _SLUG_RE.sub(separator, text)
    text = _MULTIPLE_DASH_RE.sub(separator, text)
    return text.strip(separator)


def truncate(text: str, length: int = 80, suffix: str = "...") -> str:
    if len(text) <= length:
        return text
    return text[: length - len(suffix)] + suffix


# ============================================================
# Terminal Output
# ============================================================

def echo(msg: Any = "", **kwargs):
    """Alternative to click.echo (available without click dependency)"""
    try:
        import click

        click.echo(msg, **kwargs)
    except ImportError:
        print(msg, **kwargs)


def success(msg: str):
    echo(f"✅ {msg}")


def warn(msg: str):
    echo(f"⚠️  {msg}", err=True)


def error(msg: str):
    echo(f"❌ {msg}", err=True)


def info(msg: str):
    echo(f"ℹ️  {msg}")


def header(title: str):
    echo("")
    echo(f"═══ {title} ═══")


def table(rows: list[dict], columns: list[str] | None = None):
    """Simple table output"""
    if not rows:
        echo("(No data)")
        return
    columns = columns or list(rows[0].keys())
    widths = [max(len(str(c)), max(len(str(r.get(c, ""))) for r in rows)) for c in columns]
    fmt = "  ".join(f"{{:<{w}}}" for w in widths)
    echo(fmt.format(*columns))
    echo(fmt.format(*["-" * w for w in widths]))
    for r in rows:
        echo(fmt.format(*[str(r.get(c, "")) for c in columns]))


# ============================================================
# File Operations
# ============================================================

def ensure_dir(path: Path | str) -> Path:
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def copy_tree(src: Path | str, dst: Path | str, overwrite: bool = False) -> int:
    """Copy directory tree, return file count"""
    src_p, dst_p = Path(src), Path(dst)
    count = 0
    if not src_p.exists():
        return 0
    for item in src_p.rglob("*"):
        if item.is_file():
            rel = item.relative_to(src_p)
            target = dst_p / rel
            if target.exists() and not overwrite:
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(item, target)
            count += 1
    return count


def clean_dir(path: Path | str) -> int:
    """Clean all contents in directory (keep directory itself)"""
    p = Path(path)
    if not p.exists():
        return 0
    count = 0
    for item in p.iterdir():
        if item.is_dir():
            shutil.rmtree(item)
        else:
            item.unlink()
        count += 1
    return count


# ============================================================
# Time / Formatting
# ============================================================

def now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def now_timestamp() -> str:
    return datetime.now().strftime("%Y%m%d-%H%M%S")


def format_number(n: int | float, thousands: str = ",") -> str:
    return f"{n:,}".replace(",", thousands)


# ============================================================
# Command Execution
# ============================================================

def run_cmd(cmd: str | list[str], cwd: str | Path | None = None, capture: bool = False):
    """Run shell command, return (returncode, output)"""
    import subprocess

    if isinstance(cmd, str):
        shell_args = cmd
        shell_flag = True
    else:
        shell_args = cmd
        shell_flag = False

    result = subprocess.run(
        shell_args,
        shell=shell_flag,
        cwd=str(cwd) if cwd else None,
        capture_output=capture,
        text=True,
    )
    return result.returncode, result.stdout if capture else ""


# ============================================================
# Iteration Utilities
# ============================================================

def chunked(iterable: Iterable, size: int):
    """Chunked iteration"""
    chunk = []
    for item in iterable:
        chunk.append(item)
        if len(chunk) >= size:
            yield chunk
            chunk = []
    if chunk:
        yield chunk
