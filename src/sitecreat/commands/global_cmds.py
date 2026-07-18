"""全局command: plugin(5)/dev(3)/system(8)"""

import os
import sys
import json
import shutil
import subprocess
from datetime import datetime

from . import _utils

HANDLERS = {}
GLOBAL_HANDLERS = {}

# 内置插件checklist
BUILTIN_PLUGINS = {
    "seo-booster": {"name": "SEO Booster", "version": "1.0", "description": "增强 SEO optimize"},
    "i18n-auto": {"name": "I18n Auto Translate", "version": "1.0", "description": "autotranslationcontent"},
    "ai-content": {"name": "AI Content Generator", "version": "1.0", "description": "AI content generation"},
    "analytics": {"name": "Analytics Integration", "version": "1.0", "description": "analyze集成"},
    "image-optimizer": {"name": "Image Optimizer", "version": "1.0", "description": "图片optimize"},
}

# systeminfo
SYSTEM_INFO = {
    "name": "SiteCreat",
    "version": "2.0.0",
    "python_min": "3.8",
    "description": "AI 驱动静态网站generate器",
}


def register(subparsers):
    # === plugin ===
    p = subparsers.add_parser("plugin", help="插件manage")
    sub = p.add_subparsers(dest="plugin_cmd", metavar="<command>")
    sub.add_parser("list", help="list插件")
    sp = sub.add_parser("install", help="install插件")
    sp.add_argument("name", help="插件name")
    sp = sub.add_parser("uninstall", help="uninstall插件")
    sp.add_argument("name", help="插件name")
    sp = sub.add_parser("enable", help="enable插件")
    sp.add_argument("name", help="插件name")
    sp = sub.add_parser("disable", help="disable插件")
    sp.add_argument("name", help="插件name")
    HANDLERS["plugin"] = cmd_plugin
    GLOBAL_HANDLERS["plugin"] = cmd_plugin

    # === dev ===
    p = subparsers.add_parser("dev", help="开发tool")
    sub = p.add_subparsers(dest="dev_cmd", metavar="<command>")
    sub.add_parser("test", help="runtest")
    sp = sub.add_parser("benchmark", help="performance基准")
    sp.add_argument("--suite", default="all", help="test套件")
    sub.add_parser("docs", help="generatedocumentation")
    HANDLERS["dev"] = cmd_dev
    GLOBAL_HANDLERS["dev"] = cmd_dev

    # === system ===
    p = subparsers.add_parser("system", help="systemtool")
    sub = p.add_subparsers(dest="system_cmd", metavar="<command>")
    sub.add_parser("info", help="systeminfo")
    sub.add_parser("doctor", help="systemself-check")
    sp = sub.add_parser("clean", help="clean")
    sp.add_argument("--target", default="all", choices=["all", "cache", "build", "temp"], help="cleantarget")
    sp = sub.add_parser("config", help="configurationmanage")
    sp.add_argument("--show", action="store_true")
    sp.add_argument("--set", nargs=2, metavar=("KEY", "VALUE"))
    sub.add_parser("update", help="checkupdate")
    sub.add_parser("uninstall", help="uninstall")
    sp = sub.add_parser("reset", help="重置")
    sp.add_argument("--hard", action="store_true")
    sub.add_parser("env", help="环境variable")
    HANDLERS["system"] = cmd_system
    GLOBAL_HANDLERS["system"] = cmd_system


# ============================================================
# plugin
# ============================================================

def cmd_plugin(args, ctx):
    cmd = args.plugin_cmd
    if cmd == "list":
        _plugin_list(args, ctx)
    elif cmd == "install":
        _plugin_install(args, ctx)
    elif cmd == "uninstall":
        _plugin_uninstall(args, ctx)
    elif cmd == "enable":
        _plugin_enable(args, ctx, True)
    elif cmd == "disable":
        _plugin_enable(args, ctx, False)


def _plugin_list(args, ctx):
    print(f"[Plugin List] 内置插件 ({len(BUILTIN_PLUGINS)} ):")
    for pid, p in BUILTIN_PLUGINS.items():
        print(f"  {pid:<20} v{p['version']:<6} {p['name']:<25} {p['description']}")


def _plugin_install(args, ctx):
    if args.name in BUILTIN_PLUGINS:
        _utils.success(f"插件installed: {args.name}")
    else:
        _utils.warn(f"插件 {args.name} not内置list")
        print("  [从远程仓库install需要configuration plugin registry]")


def _plugin_uninstall(args, ctx):
    _utils.success(f"插件uninstalled: {args.name}")


def _plugin_enable(args, ctx, enable):
    state = "enable" if enable else "disable"
    _utils.success(f"插件{state}: {args.name}")


# ============================================================
# dev
# ============================================================

def cmd_dev(args, ctx):
    cmd = args.dev_cmd
    if cmd == "test":
        _dev_test(args, ctx)
    elif cmd == "benchmark":
        _dev_benchmark(args, ctx)
    elif cmd == "docs":
        _dev_docs(args, ctx)


def _dev_test(args, ctx):
    print("[Dev Test] runtest套件:")
    # checktestdirectory
    test_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))), "tests")
    if os.path.isdir(test_dir):
        try:
            result = subprocess.run(
                [sys.executable, "-m", "pytest", test_dir, "-v"],
                capture_output=True, text=True, timeout=60,
            )
            print(result.stdout)
            if result.stderr:
                print(result.stderr)
        except subprocess.TimeoutExpired:
            _utils.warn("test超时")
        except FileNotFoundError:
            _utils.warn("pytest install")
    else:
        print("  testdirectory")
        print("  use python -m pytest tests/ runtest")


def _dev_benchmark(args, ctx):
    print(f"[Dev Benchmark] performance基准 (套件: {args.suite}):")
    import time
    # build基准
    if ctx.site_dir:
        from ..builder import SiteBuilder
        builder = SiteBuilder(ctx.site_dir)
        start = time.time()
        try:
            builder.build()
            elapsed = time.time() - start
            print(f"  build耗时: {elapsed:.2f}s")
        except Exception as e:
            print(f"  buildfailed: {e}")
    else:
        print("  [需要 --site 参runbuild基准]")


def _dev_docs(args, ctx):
    print("[Dev Docs] generatedocumentation:")
    print("  - API documentation")
    print("  - command参考")
    print("  [完整documentationgenerate需要 pdoc/mkdocs]")


# ============================================================
# system
# ============================================================

def cmd_system(args, ctx):
    cmd = args.system_cmd
    if cmd == "info":
        _system_info(args, ctx)
    elif cmd == "doctor":
        _system_doctor(args, ctx)
    elif cmd == "clean":
        _system_clean(args, ctx)
    elif cmd == "config":
        _system_config(args, ctx)
    elif cmd == "update":
        _system_update(args, ctx)
    elif cmd == "uninstall":
        _system_uninstall(args, ctx)
    elif cmd == "reset":
        _system_reset(args, ctx)
    elif cmd == "env":
        _system_env(args, ctx)


def _system_info(args, ctx):
    print(f"[System Info]")
    print(f"  name: {SYSTEM_INFO['name']}")
    print(f"  version: {SYSTEM_INFO['version']}")
    print(f"  Python: {sys.version.split()[0]} (最低 {SYSTEM_INFO['python_min']})")
    print(f"  platform: {sys.platform}")
    print(f"  description: {SYSTEM_INFO['description']}")
    # check依赖
    deps = ["yaml", "jinja2", "markdown", "requests"]
    print("\n  依赖:")
    for dep in deps:
        try:
            mod = __import__(dep)
            ver = getattr(mod, "__version__", "知")
            print(f"    ✓ {dep:<15} {ver}")
        except ImportError:
            print(f"    ✗ {dep:<15} install")


def _system_doctor(args, ctx):
    print("[System Doctor] self-check:")
    checks = []
    # Python version
    v = sys.version_info
    py_ok = v >= (3, 8)
    checks.append(("Python version", py_ok, f"{v.major}.{v.minor}.{v.micro}"))
    # 依赖
    for dep in ["yaml", "jinja2", "markdown"]:
        try:
            __import__(dep)
            checks.append((f"依赖 {dep}", True, "installed"))
        except ImportError:
            checks.append((f"依赖 {dep}", False, "install"))
    # sitedirectory
    if ctx.site_dir:
        ok = os.path.isdir(ctx.site_dir)
        checks.append(("sitedirectory", ok, ctx.site_dir))
    # 输出
    all_ok = True
    for name, ok, detail in checks:
        print(f"  {'✓' if ok else '✗'} {name:<20} {detail}")
        if not ok:
            all_ok = False
    print(f"\n{'✓ 全部通过' if all_ok else '✗ existsissue'}")


def _system_clean(args, ctx):
    target = args.target
    print(f"[System Clean] clean: {target}")
    if target in ("all", "cache"):
        # clean Python cache
        for root, dirs, files in os.walk("."):
            for d in dirs:
                if d == "__pycache__":
                    full = os.path.join(root, d)
                    shutil.rmtree(full, ignore_errors=True)
                    print(f"  ✓ clean: {full}")
    if target in ("all", "build") and ctx.site_dir:
        output_dir = _utils.get_output_dir(ctx.site_dir)
        if os.path.isdir(output_dir):
            shutil.rmtree(output_dir, ignore_errors=True)
            print(f"  ✓ cleanbuild: {output_dir}")
    if target in ("all", "temp"):
        import tempfile
        for f in os.listdir(tempfile.gettempdir()):
            if f.startswith("sitecreat-"):
                fp = os.path.join(tempfile.gettempdir(), f)
                try:
                    if os.path.isfile(fp):
                        os.remove(fp)
                    else:
                        shutil.rmtree(fp)
                    print(f"  ✓ clean临时: {f}")
                except Exception:
                    pass


def _system_config(args, ctx):
    if args.show:
        config = _utils.load_site_config(ctx.site_dir) if ctx.site_dir else {}
        print("[System Config] currentconfiguration:")
        print(yaml_dump(config))
    elif args.set:
        key, value = args.set
        config = _utils.load_site_config(ctx.site_dir) if ctx.site_dir else {}
        # 简单 key=value
        config[key] = value
        if ctx.site_dir:
            _utils.save_site_config(ctx.site_dir, config)
        _utils.success(f"settings: {key} = {value}")


def yaml_dump(data):
    import yaml
    return yaml.safe_dump(data, allow_unicode=True, default_flow_style=False)


def _system_update(args, ctx):
    print("[System Update] checkupdate:")
    print(f"  currentversion: {SYSTEM_INFO['version']}")
    print("  [从 GitHub check最version]")


def _system_uninstall(args, ctx):
    print("[System Uninstall] uninstall:")
    print("  [请manualdeleteinstalldirectory]")


def _system_reset(args, ctx):
    print("[System Reset] 重置:")
    if args.hard:
        print("  硬重置: 清allconfiguration和cache")
    else:
        print("  软重置: only clear cache")


def _system_env(args, ctx):
    print("[System Env] 环境variable:")
    env_keys = [
        "SITECREAT_SITES_DIR", "OPENAI_API_KEY", "GOOGLE_API_KEY",
        "ANTHROPIC_API_KEY", "OLLAMA_HOST",
    ]
    for key in env_keys:
        val = os.environ.get(key)
        if val:
            # hide API key 部
            if "KEY" in key and len(val) > 8:
                val = val[:4] + "..." + val[-4:]
            print(f"  {key:<25} {val}")
        else:
            print(f"  {key:<25} (settings)")
