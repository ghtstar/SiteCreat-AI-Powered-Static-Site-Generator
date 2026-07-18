"""全天候守护进程command (V1.6) — daemon (6 command)

implementation plandocumentation 21.5 全天候守护进程的 CLI interface. 
守护进程configuration存储 config/daemon.yaml, status存储 .sitecreat/daemon/. 
"""

import os
import sys
import json
import yaml
import time
import signal
import subprocess
from datetime import datetime, timedelta
from pathlib import Path

from . import _utils

HANDLERS = {}
GLOBAL_HANDLERS = {}

# 守护进程的 9 大模块
DAEMON_MODULES = {
    "trend_radar":       {"name": "热点雷达",          "default_interval": "15min"},
    "content_creator":   {"name": "contentcreateengine",       "default_interval": "daily"},
    "promo_generator":   {"name": "推广物料generate",       "default_interval": "event_driven"},
    "distributor":       {"name": "多platform发",         "default_interval": "30min"},
    "backlink_builder":  {"name": "链建设",          "default_interval": "daily"},
    "geo_monitor":       {"name": "GEO monitoring",          "default_interval": "daily"},
    "leads_manager":     {"name": "inquiry follow-up",          "default_interval": "15min"},
    "analytics":         {"name": "dataanalyze与optimize",     "default_interval": "daily"},
    "rules_engine":      {"name": "ruleadaptive",         "default_interval": "continuous"},
}

# default守护进程configuration
DEFAULT_DAEMON_CONFIG = {
    "daemon": {
        "mode": "production",
        "auto_start": False,
        "main_loop": {
            "interval": "5min",
            "max_concurrent_tasks": 10,
            "task_timeout": "30min",
        },
        "modules": {
            "trend_radar":       {"enabled": True, "scan_interval": "15min", "auto_act_threshold": 70, "auto_publish": True},
            "content_creator":   {"enabled": True, "check_interval": "daily", "min_content_per_week": 2, "auto_publish": False},
            "promo_generator":   {"enabled": True, "trigger": "event_driven"},
            "distributor":       {"enabled": True, "check_interval": "30min", "auto_distribute": True},
            "backlink_builder":  {"enabled": True, "daily_directory_submissions": 5, "daily_outreach_emails": 10, "followup_interval": "3days"},
            "geo_monitor":       {"enabled": True, "check_interval": "daily", "auto_optimize": True},
            "leads_manager":     {"enabled": True, "check_interval": "15min", "auto_score": True, "auto_assign": True},
            "analytics":         {"enabled": True, "data_collection": "daily", "analysis": "weekly", "report": "monthly"},
            "rules_engine":      {"enabled": True, "continuous": True},
        },
        "safety": {
            "daily_budget_limit": 50,
            "monthly_budget_limit": 1000,
            "brand_check": True,
            "plagiarism_check": True,
            "sensitive_word_check": True,
            "human_review_threshold": "high_risk",
        },
        "alerts": {
            "channels": [
                {"type": "email", "to": "admin@yourdomain.com"},
            ],
            "triggers": [
                "budget_80_percent", "model_error", "platform_api_error",
                "negative_sentiment_detected", "human_review_required",
            ],
        },
        "logging": {
            "level": "INFO",
            "file": "logs/daemon.log",
            "max_size": "100MB",
            "rotation": "daily",
            "retention": "90days",
            "audit": True,
        },
    }
}


def register(subparsers):
    p = subparsers.add_parser("daemon", help="全天候守护进程(V1.6)")
    sub = p.add_subparsers(dest="daemon_cmd", metavar="<command>")

    sp = sub.add_parser("start", help="start全天候守护进程")
    sp.add_argument("--foreground", "-f", action="store_true", help="前台run(not守护进程化)")
    sp.add_argument("--module", help="只start指定模块")

    sub.add_parser("stop", help="stop守护进程")

    sub.add_parser("status", help="viewrunstatus")

    sp = sub.add_parser("log", help="viewlog")
    sp.add_argument("--tail", type=int, default=50, help="显示last N 行")
    sp.add_argument("--module", help="模块filter")
    sp.add_argument("--level", choices=["DEBUG", "INFO", "WARNING", "ERROR"], help="levelfilter")
    sp.add_argument("--follow", "-f", action="store_true", help="实时跟踪log")

    sp = sub.add_parser("config", help="configurationmanage")
    sp.add_argument("--show", action="store_true", help="显示configuration")
    sp.add_argument("--edit", action="store_true", help="编辑configuration")
    sp.add_argument("--set", nargs=2, metavar=("KEY", "VALUE"), help="settingsconfig option")
    sp.add_argument("--reset", action="store_true", help="重置为defaultconfiguration")

    sub.add_parser("restart", help="restart守护进程")

    HANDLERS["daemon"] = cmd_daemon
    GLOBAL_HANDLERS["daemon"] = cmd_daemon


# ============================================================
# pathhelper
# ============================================================

def _daemon_dir(ctx):
    """守护进程datadirectory"""
    if ctx.site_dir:
        d = os.path.join(ctx.site_dir, ".daemon")
    else:
        d = os.path.join(os.path.expanduser("~/.sitecreat"), "daemon")
    _utils.ensure_dir(d)
    return d


def _state_path(ctx):
    return os.path.join(_daemon_dir(ctx), "daemon_state.yaml")


def _log_path(ctx):
    if ctx.site_dir:
        return os.path.join(ctx.site_dir, "logs", "daemon.log")
    return os.path.join(os.path.expanduser("~/.sitecreat"), "daemon.log")


def _audit_log_path(ctx):
    return os.path.join(_daemon_dir(ctx), "audit_log.yaml")


def _config_path(ctx):
    if ctx.site_dir:
        return os.path.join(ctx.site_dir, "config", "daemon.yaml")
    return os.path.join(os.path.expanduser("~/.sitecreat"), "daemon.yaml")


def _pid_path(ctx):
    return os.path.join(_daemon_dir(ctx), "daemon.pid")


def _load_state(ctx):
    fp = _state_path(ctx)
    if os.path.exists(fp):
        with open(fp, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}
    return {
        "running": False,
        "pid": None,
        "started_at": None,
        "last_loop": None,
        "loop_count": 0,
        "modules": {},
    }


def _save_state(ctx, state):
    fp = _state_path(ctx)
    _utils.ensure_dir(os.path.dirname(fp))
    with open(fp, "w", encoding="utf-8") as f:
        yaml.dump(state, f, allow_unicode=True, default_flow_style=False, sort_keys=False)


def _load_config(ctx):
    fp = _config_path(ctx)
    if os.path.exists(fp):
        with open(fp, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}
    return dict(DEFAULT_DAEMON_CONFIG)


def _save_config(ctx, config):
    fp = _config_path(ctx)
    _utils.ensure_dir(os.path.dirname(fp))
    with open(fp, "w", encoding="utf-8") as f:
        yaml.dump(config, f, allow_unicode=True, default_flow_style=False, sort_keys=False)


def _write_log(ctx, level, module, message):
    """writelog目"""
    fp = _log_path(ctx)
    _utils.ensure_dir(os.path.dirname(fp))
    entry = f"[{datetime.now().isoformat()}] [{level}] [{module}] {message}\n"
    with open(fp, "a", encoding="utf-8") as f:
        f.write(entry)


def _write_audit(ctx, action, details=None):
    """writeaudit logs"""
    fp = _audit_log_path(ctx)
    _utils.ensure_dir(os.path.dirname(fp))
    log = []
    if os.path.exists(fp):
        with open(fp, "r", encoding="utf-8") as f:
            log = yaml.safe_load(f) or []
    log.append({
        "time": _utils.now_iso(),
        "action": action,
        "details": details or {},
    })
    # keep recent 1000 
    if len(log) > 1000:
        log = log[-1000:]
    with open(fp, "w", encoding="utf-8") as f:
        yaml.dump(log, f, allow_unicode=True, default_flow_style=False, sort_keys=False)


def _is_running(ctx):
    """check守护进程run"""
    state = _load_state(ctx)
    if not state.get("running"):
        return False
    pid = state.get("pid")
    if not pid:
        return False
    try:
        os.kill(pid, 0)
        return True
    except (ProcessLookupError, PermissionError):
        return False


# ============================================================
# main dispatcher
# ============================================================

def cmd_daemon(args, ctx):
    cmd = args.daemon_cmd
    handlers = {
        "start":   _start,
        "stop":    _stop,
        "status":  _status,
        "log":     _log,
        "config":  _config,
        "restart": _restart,
    }
    handler = handlers.get(cmd)
    if handler:
        handler(args, ctx)
    else:
        _utils.warn("no sub specifiedcommand, use 'sitecreat daemon --help' view availablecommand")


# ============================================================
# command实现
# ============================================================

def _start(args, ctx):
    """start全天候守护进程"""
    if _is_running(ctx):
        _utils.warn("守护进程already inrun")
        _status(args, ctx)
        return

    config = _load_config(ctx)
    daemon_cfg = config.get("daemon", {})

    # checkenable的模块
    modules_cfg = daemon_cfg.get("modules", {})
    enabled_modules = []
    for mid, mcfg in modules_cfg.items():
        if mcfg.get("enabled", True):
            if args.module and mid != args.module:
                continue
            enabled_modules.append(mid)

    if not enabled_modules:
        _utils.error("没有enable的模块")
        sys.exit(1)

    print(f"[Daemon Start] start全天候守护进程")
    print(f"  mode: {daemon_cfg.get('mode', 'production')}")
    print(f"  主loopinterval: {daemon_cfg.get('main_loop', {}).get('interval', '5min')}")
    print(f"  最大发: {daemon_cfg.get('main_loop', {}).get('max_concurrent_tasks', 10)}")
    print(f"\n  enable模块 ({len(enabled_modules)} ):")
    for mid in enabled_modules:
        info = DAEMON_MODULES.get(mid, {"name": mid})
        mcfg = modules_cfg.get(mid, {})
        interval = mcfg.get("scan_interval") or mcfg.get("check_interval") or info.get("default_interval", "?")
        print(f"    {mid:<20} {info.get('name', ''):<15} interval: {interval}")

    # 安全控制
    safety = daemon_cfg.get("safety", {})
    print(f"\n  安全控制:")
    print(f"    每日预算上限: {safety.get('daily_budget_limit', '?')}")
    print(f"    每月预算上限: {safety.get('monthly_budget_limit', '?')}")
    print(f"    brandcheck: {'' if safety.get('brand_check') else ''}")
    print(f"    查重check: {'' if safety.get('plagiarism_check') else ''}")

    # writestatus
    state = {
        "running": True,
        "pid": os.getpid(),
        "started_at": _utils.now_iso(),
        "last_loop": None,
        "loop_count": 0,
        "modules": {mid: {"last_run": None, "run_count": 0, "status": "idle"} for mid in enabled_modules},
        "foreground": args.foreground,
    }
    _save_state(ctx, state)

    # write PID file
    with open(_pid_path(ctx), "w") as f:
        f.write(str(os.getpid()))

    _write_log(ctx, "INFO", "daemon", f"守护进程start, PID={os.getpid()}, 模块: {', '.join(enabled_modules)}")
    _write_audit(ctx, "start", {"pid": os.getpid(), "modules": enabled_modules})

    print(f"\n[✓] 守护进程started (PID: {os.getpid()})")
    print(f"  statusfile: {_state_path(ctx)}")
    print(f"  log file: {_log_path(ctx)}")
    print(f"  use 'sitecreat daemon --status' viewstatus")
    print(f"  use 'sitecreat daemon --stop' stop")

    if args.foreground:
        print(f"\n  [前台mode] 开始主loop...")
        _run_main_loop(ctx, state, enabled_modules)
    else:
        print(f"\n  [backgroundmode] 守护进程register, 实际backgroundrun需配合system服务manage器")
        print(f"  suggestuse systemd/crontab 实现真正的backgroundrun")


def _run_main_loop(ctx, state, modules):
    """主loop(前台mode)"""
    interval_str = _load_config(ctx).get("daemon", {}).get("main_loop", {}).get("interval", "5min")
    interval_sec = _parse_interval(interval_str)

    try:
        while True:
            state["last_loop"] = _utils.now_iso()
            state["loop_count"] += 1
            for mid in modules:
                _execute_module(ctx, state, mid)
            _save_state(ctx, state)
            _write_log(ctx, "INFO", "daemon", f"loop #{state['loop_count']} completed, wait {interval_str}")
            time.sleep(min(interval_sec, 60))  # 演示: 最多等 60 秒
    except KeyboardInterrupt:
        _write_log(ctx, "INFO", "daemon", "收断信号, stop守护进程")
        state["running"] = False
        _save_state(ctx, state)
        print("\n[✓] 守护进程stopped")


def _execute_module(ctx, state, module_id):
    """执行单modules的check/任务"""
    mod_state = state["modules"].setdefault(module_id, {"last_run": None, "run_count": 0, "status": "idle"})
    mod_state["status"] = "running"
    mod_state["last_run"] = _utils.now_iso()
    mod_state["run_count"] = (mod_state.get("run_count") or 0) + 1
    _write_log(ctx, "DEBUG", module_id, f"执行模块任务 (第 {mod_state['run_count']} )")
    mod_state["status"] = "idle"


def _parse_interval(s):
    """parsetimeinterval字符串为秒"""
    s = str(s).strip().lower()
    if s.endswith("min"):
        return int(s.replace("min", "")) * 60
    if s.endswith("hour") or s.endswith("hours"):
        return int(s.replace("hours", "").replace("hour", "")) * 3600
    if s.endswith("day") or s.endswith("days"):
        return int(s.replace("days", "").replace("day", "")) * 86400
    try:
        return int(s)
    except ValueError:
        return 300


def _stop(args, ctx):
    """stop守护进程"""
    state = _load_state(ctx)
    if not state.get("running"):
        _utils.warn("守护进程run")
        # cleanstatus
        state["running"] = False
        _save_state(ctx, state)
        return

    pid = state.get("pid")
    stopped = False

    if pid:
        try:
            os.kill(pid, signal.SIGTERM)
            _write_log(ctx, "INFO", "daemon", f"send SIGTERM  PID={pid}")
            stopped = True
        except ProcessLookupError:
            _utils.warn(f"进程notexists: PID={pid}")
        except PermissionError:
            _utils.error(f"permissionstop进程: PID={pid}")

    state["running"] = False
    state["stopped_at"] = _utils.now_iso()
    _save_state(ctx, state)

    # clean PID file
    if os.path.exists(_pid_path(ctx)):
        os.remove(_pid_path(ctx))

    _write_audit(ctx, "stop", {"pid": pid})

    if stopped:
        _utils.success(f"sentstop信号守护进程 (PID: {pid})")
    else:
        _utils.success("守护进程statuscleaned")


def _status(args, ctx):
    """viewrunstatus"""
    state = _load_state(ctx)
    config = _load_config(ctx)
    daemon_cfg = config.get("daemon", {})

    running = _is_running(ctx)

    print(f"[Daemon Status] 守护进程status")
    print(f"  running: {'' if running else ''}")
    print(f"  PID: {state.get('pid', '')}")
    print(f"  starttime: {state.get('started_at', 'start')}")
    print(f"  last timeloop: {state.get('last_loop', 'never')}")
    print(f"  loop: {state.get('loop_count', 0)}")
    print(f"  stoptime: {state.get('stopped_at', '')}")

    modules_cfg = daemon_cfg.get("modules", {})
    print(f"\n  模块status:")
    print(f"    {'模块':<20} {'enable':<8} {'status':<12} {'last timerun':<25} {'run'}")
    print(f"    {'-'*20} {'-'*8} {'-'*12} {'-'*25} {'-'*10}")

    for mid, minfo in DAEMON_MODULES.items():
        mcfg = modules_cfg.get(mid, {})
        enabled = "" if mcfg.get("enabled", True) else ""
        mod_state = state.get("modules", {}).get(mid, {})
        status = mod_state.get("status", "start")
        last_run = mod_state.get("last_run", "never")
        if last_run and len(str(last_run)) > 19:
            last_run = str(last_run)[:19]
        run_count = mod_state.get("run_count", 0)
        print(f"    {mid:<20} {enabled:<8} {status:<12} {str(last_run or '-'):<25} {run_count or 0}")

    # 安全控制status
    safety = daemon_cfg.get("safety", {})
    print(f"\n  安全控制:")
    print(f"    每日预算上限: {safety.get('daily_budget_limit', '?')}")
    print(f"    每月预算上限: {safety.get('monthly_budget_limit', '?')}")
    print(f"    人工review阈值: {safety.get('human_review_threshold', 'high_risk')}")

    # 告警configuration
    alerts = daemon_cfg.get("alerts", {})
    channels = alerts.get("channels", [])
    print(f"\n  告警渠道 ({len(channels)} ):")
    for ch in channels:
        print(f"    {ch.get('type', '?')}: {ch.get('to', ch.get('webhook', '?'))}")


def _log(args, ctx):
    """viewlog"""
    fp = _log_path(ctx)
    if not os.path.exists(fp):
        _utils.info(f"logFile not found: {fp}", ctx)
        _utils.info("use 'sitecreat daemon --start' start守护进程", ctx)
        return

    # readlog
    with open(fp, "r", encoding="utf-8") as f:
        lines = f.readlines()

    # filter
    filtered = []
    for line in lines:
        # levelfilter
        if args.level and f"[{args.level}]" not in line:
            continue
        # 模块filter
        if args.module and f"[{args.module}]" not in line:
            continue
        filtered.append(line)

    # 取last N 行
    tail_count = args.tail or 50
    filtered = filtered[-tail_count:]

    print(f"[Daemon Log] log(last {len(filtered)} 行):")
    print(f"  file: {fp}")
    print(f"  filter: {'level=' + args.level if args.level else '全部'} {'模块=' + args.module if args.module else ''}")
    print()
    for line in filtered:
        # 去掉末尾换行
        print(f"  {line.rstrip()}")

    if args.follow:
        _utils.info("\n[Follow] 实时跟踪(Ctrl+C 退出)...", ctx)
        try:
            with open(fp, "r", encoding="utf-8") as f:
                f.seek(0, 2)  # 跳末尾
                while True:
                    line = f.readline()
                    if line:
                        print(f"  {line.rstrip()}")
                    else:
                        time.sleep(1)
        except KeyboardInterrupt:
            print("\n[✓] stop跟踪")


def _config(args, ctx):
    """configurationmanage"""
    if args.show:
        config = _load_config(ctx)
        print(f"[Daemon Config] currentconfiguration:")
        print(yaml.dump(config, allow_unicode=True, default_flow_style=False, sort_keys=False))
        return

    if args.edit:
        fp = _config_path(ctx)
        _utils.ensure_dir(os.path.dirname(fp))
        if not os.path.exists(fp):
            _save_config(ctx, DEFAULT_DAEMON_CONFIG)
        editor = os.environ.get("EDITOR", "nano")
        _utils.info(f"打开编辑器: {editor} {fp}", ctx)
        try:
            subprocess.call([editor, fp])
        except Exception as e:
            _utils.error(f"法start编辑器: {e}")
        return

    if args.set:
        key, value = args.set
        config = _load_config(ctx)
        # support dotted key,  daemon.mode
        parts = key.split(".")
        target = config
        for p in parts[:-1]:
            target = target.setdefault(p, {})
        # try转换值type
        try:
            value_parsed = yaml.safe_load(value)
        except yaml.YAMLError:
            value_parsed = value
        target[parts[-1]] = value_parsed
        _save_config(ctx, config)
        _write_audit(ctx, "config_set", {"key": key, "value": value})
        _utils.success(f"set: {key} = {value}")
        return

    if args.reset:
        _save_config(ctx, dict(DEFAULT_DAEMON_CONFIG))
        _write_audit(ctx, "config_reset")
        _utils.success("重置为defaultconfiguration")
        return

    # default显示configuration
    config = _load_config(ctx)
    print(f"[Daemon Config] config file: {_config_path(ctx)}")
    print(yaml.dump(config, allow_unicode=True, default_flow_style=False, sort_keys=False))


def _restart(args, ctx):
    """restart守护进程"""
    if not _is_running(ctx):
        _utils.warn("守护进程run, 直接start")
        _start(args, ctx)
        return

    print("[Daemon Restart] restart守护进程...")
    _stop(args, ctx)
    # wait进程退出
    time.sleep(1)
    # re-start
    _start(args, ctx)
