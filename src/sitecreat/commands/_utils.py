"""Command shared utilities"""

import os
import sys
import json
import yaml
import shutil
from datetime import datetime
from pathlib import Path


def load_site_config(site_dir: str) -> dict:
    """Load site configuration"""
    config_path = os.path.join(site_dir, "config", "site.yaml")
    if os.path.exists(config_path):
        with open(config_path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}
    return {
        "site_name": os.path.basename(site_dir),
        "site_url": f"https://{os.path.basename(site_dir)}.com",
        "lang": "en",
        "theme": "industrial-b2b",
        "languages": ["en"],
        "default_language": "en",
    }


def save_site_config(site_dir: str, config: dict):
    """Save site configuration"""
    config_path = os.path.join(site_dir, "config", "site.yaml")
    os.makedirs(os.path.dirname(config_path), exist_ok=True)
    with open(config_path, "w", encoding="utf-8") as f:
        yaml.dump(config, f, allow_unicode=True, default_flow_style=False, sort_keys=False)


def load_content_files(site_dir: str, content_type: str = None) -> list:
    """Load content files list"""
    from ..models.content_model import DIR_TO_TYPE, TYPE_TO_DIR
    content_dir = os.path.join(site_dir, "content")
    results = []

    if not os.path.isdir(content_dir):
        return results

    dirs = [TYPE_TO_DIR.get(content_type, content_type + "s")] if content_type else os.listdir(content_dir)

    for dirname in dirs:
        dir_path = os.path.join(content_dir, dirname)
        if not os.path.isdir(dir_path):
            continue
        ctype = DIR_TO_TYPE.get(dirname, dirname.rstrip("s"))
        for fn in sorted(os.listdir(dir_path)):
            if fn.endswith((".yaml", ".yml")):
                fp = os.path.join(dir_path, fn)
                with open(fp, "r", encoding="utf-8") as f:
                    data = yaml.safe_load(f) or {}
                data["_type"] = ctype
                data["_filepath"] = fp
                results.append(data)
    return results


def get_output_dir(site_dir: str) -> str:
    return os.path.join(site_dir, "output")


def ensure_dir(path: str):
    os.makedirs(path, exist_ok=True)


def write_file(path: str, content: str):
    ensure_dir(os.path.dirname(path))
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)


def read_file(path: str) -> str:
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def needs_api_key(provider: str, ctx) -> bool:
    """Check if API key is needed (skip in --no-ai mode)"""
    if ctx.no_ai:
        print(f"[Skipped] --no-ai mode: {provider} requires AI service")
        return True
    return False


def print_table(rows: list, headers: list = None):
    """Print table"""
    if not rows:
        print("(No data)")
        return
    if not headers and isinstance(rows[0], dict):
        headers = list(rows[0].keys())
    if headers:
        print("  " + " | ".join(str(h)[:20].ljust(20) for h in headers))
        print("  " + "-" * (22 * len(headers)))
    for row in rows:
        if isinstance(row, dict):
            vals = [str(row.get(h, ""))[:20] for h in headers]
        else:
            vals = [str(v)[:20] for v in row]
        print("  " + " | ".join(v.ljust(20) for v in vals))


def info(msg: str, ctx=None):
    """Info output (silent when --quiet)"""
    if not ctx or not ctx.quiet:
        print(msg)


def success(msg: str):
    print(f"[✓] {msg}")


def warn(msg: str):
    print(f"[!] {msg}")


def error(msg: str):
    print(f"[✗] {msg}", file=sys.stderr)


def now_iso() -> str:
    return datetime.now().isoformat()


def slugify(text: str) -> str:
    import re
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_-]+", "-", text)
    return text.strip("-")
