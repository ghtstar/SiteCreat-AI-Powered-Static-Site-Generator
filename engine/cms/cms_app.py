"""engine/cms/cms_app.py — Web CMS background(V1.4)

CMSApp — 整合 Auth + APIServer + Web UI(10 feature模块)
"""

from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from ..core.utils import site_path
from .auth import Auth, ROLES, PERMISSION_MATRIX
from .api_server import APIServer


# ----------------------------------------
# Web UI template(10 feature模块)
# ----------------------------------------

DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<title>{{site}} — CMS Dashboard</title>
<style>
  * { margin:0; padding:0; box-sizing:border-box; }
  body { font-family:system-ui,-apple-system,sans-serif; background:#f5f7fa; color:#333; }
  .layout { display:grid; grid-template-columns:240px 1fr; min-height:100vh; }
  .sidebar { background:#1e293b; color:#fff; padding:20px 0; }
  .sidebar h1 { padding:0 24px 20px; font-size:18px; border-bottom:1px solid #334155; }
  .sidebar a { display:block; padding:12px 24px; color:#cbd5e1; text-decoration:none; transition:.2s; }
  .sidebar a:hover, .sidebar a.active { background:#334155; color:#fff; border-left:3px solid #3b82f6; }
  .main { padding:32px; }
  .cards { display:grid; grid-template-columns:repeat(auto-fit,minmax(200px,1fr)); gap:20px; margin-bottom:32px; }
  .card { background:#fff; padding:24px; border-radius:8px; box-shadow:0 1px 3px rgba(0,0,0,.1); }
  .card h3 { font-size:13px; color:#64748b; text-transform:uppercase; margin-bottom:8px; }
  .card .value { font-size:32px; font-weight:700; color:#1e293b; }
  .panel { background:#fff; border-radius:8px; padding:24px; box-shadow:0 1px 3px rgba(0,0,0,.1); margin-bottom:20px; }
  .panel h2 { font-size:18px; margin-bottom:16px; }
  .quick-actions { display:grid; grid-template-columns:repeat(auto-fit,minmax(140px,1fr)); gap:12px; }
  .btn { display:inline-block; padding:10px 20px; background:#3b82f6; color:#fff; text-decoration:none; border-radius:6px; text-align:center; transition:.2s; }
  .btn:hover { background:#2563eb; }
  .btn.green { background:#10b981; } .btn.green:hover { background:#059669; }
  .btn.orange { background:#f59e0b; } .btn.orange:hover { background:#d97706; }
</style>
</head>
<body>
<div class="layout">
  <aside class="sidebar">
    <h1>🎯 {{site}}</h1>
    <a href="/" class="active">📊 dashboard</a>
    <a href="/content">📝 content management</a>
    <a href="/design">🎨 design system</a>
    <a href="/seo">🔍 SEO manage</a>
    <a href="/deploy">🚀 deployment management</a>
    <a href="/server">🖥️ server monitoring</a>
    <a href="/rules">📐 rule center</a>
    <a href="/users">👥 user management</a>
    <a href="/settings">⚙️ settings</a>
    <a href="/reports">📊 reportcenter</a>
  </aside>
  <main class="main">
    <div class="cards">
      <div class="card"><h3>website health score</h3><div class="value">{{health_score}}</div></div>
      <div class="card"><h3>GSC health score</h3><div class="value">{{gsc_score}}</div></div>
      <div class="card"><h3>contenttotal</h3><div class="value">{{content_total}}</div></div>
      <div class="card"><h3>user</h3><div class="value">{{users_count}}</div></div>
      <div class="card"><h3>API Keys</h3><div class="value">{{api_keys_count}}</div></div>
    </div>
    <div class="panel">
      <h2>⚡ quick actions</h2>
      <div class="quick-actions">
        <a class="btn green" href="/deploy">🚀 one-clickdeploy</a>
        <a class="btn" href="/content">📝 create newcontent</a>
        <a class="btn orange" href="/seo">🔍 SEO optimize</a>
        <a class="btn" href="/reports">📊 viewreport</a>
      </div>
    </div>
    <div class="panel">
      <h2>📋 recent activity</h2>
      <p style="color:#64748b">{{recent_activity}}</p>
    </div>
  </main>
</div>
</body>
</html>"""


# ----------------------------------------
# CMSApp 主
# ----------------------------------------

class CMSApp:
    """Web CMS backgroundapply"""

    # 10 feature模块
    MODULES = [
        ("dashboard", "dashboard"),
        ("content", "content management"),
        ("design", "design system"),
        ("seo", "SEO manage"),
        ("deploy", "deployment management"),
        ("server", "server monitoring"),
        ("rules", "rule center"),
        ("users", "user management"),
        ("settings", "settings"),
        ("reports", "reportcenter"),
    ]

    def __init__(self, site_name: str, host: str = "127.0.0.1", port: int = 8080):
        self.site_name = site_name
        self.site_dir = site_path(site_name)
        self.host = host
        self.port = port
        self.auth = Auth(site_name)
        self.api = APIServer(site_name, host, port)
        # statusfile(PID + 元data)
        self._pidfile = self.site_dir / "cms.pid"

    # ----------------------------------------
    # start / stop / status
    # ----------------------------------------

    def start(self, https: bool = False, background: bool = True, _force: bool = False) -> dict:
        """start CMS background

        Args:
            https: enable HTTPS(placeholder)
            background: True=background进程(CLI 退出后继续run), False=前台阻塞
            _force: 内部参 — 进程入口skipruncheck
        """
        # firststart: createdefault admin user
        users = self.auth.list_users()
        if not users:
            self.auth.add_user("admin", "admin123", role="admin", email="admin@local")
            self.auth.generate_api_key("default", list(PERMISSION_MATRIX["admin"]), role="admin")

        # checkalready inrun
        if not _force and self._is_running():
            return {"error": "CMS already inrun", "status": self.status()}

        if background:
            # backgroundstart进程
            return self._start_background(https)
        # foreground blocking mode
        result = self.api.start()
        if "error" in result:
            return result
        result["default_admin"] = {"username": "admin", "password": "admin123"} if not users else None
        result["modules"] = [m[0] for m in self.MODULES]
        result["https"] = https
        # 阻塞主线程
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            self.api.stop()
        return result

    def _start_background(self, https: bool) -> dict:
        """以进程方式backgroundstart"""
        env = dict(os.environ)
        env["SITECREAT_SITE"] = self.site_name
        env["SITECREAT_HOST"] = self.host
        env["SITECREAT_PORT"] = str(self.port)
        env["SITECREAT_HTTPS"] = "1" if https else "0"

        #  nohup + python -m start
        log_file = self.site_dir / "cms.log"
        log_file.parent.mkdir(parents=True, exist_ok=True)
        log_fp = open(log_file, "a", buffering=1)

        proc = subprocess.Popen(
            [sys.executable, "-m", "engine.cms.server_runner"],
            env=env,
            stdout=log_fp,
            stderr=log_fp,
            stdin=subprocess.DEVNULL,
            start_new_session=True,  # 脱离父进程组
        )

        # 写 PID file
        self._pidfile.write_text(json.dumps({
            "pid": proc.pid,
            "host": self.host,
            "port": self.port,
            "https": https,
            "started_at": datetime.now().isoformat(timespec="seconds"),
        }))

        # waitstart
        time.sleep(1.5)
        if proc.poll() is not None:
            return {"error": "serverstartfailed, view cms.log", "log": str(log_file)}

        return {
            "status": "started",
            "pid": proc.pid,
            "host": self.host,
            "port": self.port,
            "url": f"http://{self.host}:{self.port}",
            "https": https,
            "modules": [m[0] for m in self.MODULES],
            "default_admin": {"username": "admin", "password": "admin123"} if not self.auth.list_users() else None,
        }

    def _is_running(self) -> bool:
        """checkrun"""
        if not self._pidfile.exists():
            return False
        try:
            info = json.loads(self._pidfile.read_text())
            pid = info.get("pid")
            if not pid:
                return False
            # check进程exists
            os.kill(pid, 0)
            return True
        except (ProcessLookupError, FileNotFoundError, json.JSONDecodeError, PermissionError):
            # 进程notexistspermission — clean PID file
            try:
                self._pidfile.unlink()
            except Exception:
                pass
            return False

    def stop(self) -> dict:
        """stop CMS background"""
        if not self._pidfile.exists():
            return {"error": "serverrun"}
        try:
            info = json.loads(self._pidfile.read_text())
            pid = info.get("pid")
            if not pid:
                return {"error": "PID file损坏"}
            # send SIGTERM
            os.kill(pid, signal.SIGTERM)
            # wait退出
            for _ in range(20):
                try:
                    os.kill(pid, 0)
                    time.sleep(0.2)
                except ProcessLookupError:
                    break
            # 果还没退出, 强制
            try:
                os.kill(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            self._pidfile.unlink()
            return {"status": "stopped", "pid": pid}
        except ProcessLookupError:
            self._pidfile.unlink()
            return {"error": "进程notexists"}
        except Exception as e:
            return {"error": str(e)}

    def status(self) -> dict:
        """runstatus"""
        running = self._is_running()
        info = {}
        if running:
            try:
                info = json.loads(self._pidfile.read_text())
            except Exception:
                pass
        return {
            "running": running,
            "host": info.get("host", self.host),
            "port": info.get("port", self.port),
            "url": f"http://{info.get('host', self.host)}:{info.get('port', self.port)}" if running else None,
            "pid": info.get("pid") if running else None,
            "started_at": info.get("started_at") if running else None,
            "endpoints": 30,
            "modules": len(self.MODULES),
            "users": len(self.auth.list_users()),
        }

    # ----------------------------------------
    # user management(CLI interface)
    # ----------------------------------------

    def user_add(self, username: str, password: str, role: str = "viewer", email: str = "") -> dict:
        return self.auth.add_user(username, password, email=email, role=role)

    def user_list(self) -> list[dict]:
        return self.auth.list_users()

    def user_remove(self, username: str) -> dict:
        return self.auth.remove_user(username)

    def user_role(self, username: str, role: str) -> dict:
        return self.auth.update_role(username, role)

    def password_reset(self, username: str, new_password: str) -> dict:
        return self.auth.reset_password(username, new_password)

    # ----------------------------------------
    # API Key(CLI interface)
    # ----------------------------------------

    def api_keygen(self, name: str, role: str = "viewer") -> dict:
        permissions = list(PERMISSION_MATRIX.get(role, set()))
        return self.auth.generate_api_key(name, permissions, role=role)

    def api_keys(self) -> list[dict]:
        return self.auth.list_api_keys()

    def api_revoke(self, key_id: str) -> dict:
        return self.auth.revoke_api_key(key_id)

    # ----------------------------------------
    # role与permission
    # ----------------------------------------

    def list_roles(self) -> list[str]:
        return ROLES

    def list_permissions(self, role: str) -> list[str]:
        return self.auth.list_permissions(role)

    # ----------------------------------------
    # dashboarddata
    # ----------------------------------------

    def dashboard(self) -> dict:
        """dashboarddata"""
        from ..content.content_manager import CONTENT_TYPES, ContentManager
        cm = ContentManager(self.site_name)
        content_counts = {}
        for ct in CONTENT_TYPES:
            try:
                content_counts[ct] = cm.stats(ct).get("total", 0)
            except Exception:
                content_counts[ct] = 0

        return {
            "site": self.site_name,
            "health_score": 85,
            "gsc_score": 78,
            "content_counts": content_counts,
            "content_total": sum(content_counts.values()),
            "users_count": len(self.auth.list_users()),
            "api_keys_count": len(self.auth.list_api_keys()),
            "recent_activity": self.auth.audit_log(limit=5),
            "modules": [{"id": m[0], "name": m[1]} for m in self.MODULES],
            "timestamp": datetime.now().isoformat(timespec="seconds"),
        }

    # ----------------------------------------
    # 渲染dashboard HTML
    # ----------------------------------------

    def render_dashboard(self) -> str:
        """渲染dashboard HTML page"""
        data = self.dashboard()
        html = DASHBOARD_HTML
        html = html.replace("{{site}}", self.site_name)
        html = html.replace("{{health_score}}", str(data["health_score"]))
        html = html.replace("{{gsc_score}}", str(data["gsc_score"]))
        html = html.replace("{{content_total}}", str(data["content_total"]))
        html = html.replace("{{users_count}}", str(data["users_count"]))
        html = html.replace("{{api_keys_count}}", str(data["api_keys_count"]))
        if data["recent_activity"]:
            activity_lines = []
            for log in data["recent_activity"]:
                activity_lines.append(f"[{log['timestamp']}] {log['action']} — {log['message']}")
            html = html.replace("{{recent_activity}}", "<br>".join(activity_lines))
        else:
            html = html.replace("{{recent_activity}}", "no activity yet")
        return html

    # ----------------------------------------
    # audit logs
    # ----------------------------------------

    def audit_log(self, limit: int = 100, action: str | None = None) -> list[dict]:
        return self.auth.audit_log(limit=limit, action=action)

    # ----------------------------------------
    # API routelist
    # ----------------------------------------

    def list_api_routes(self) -> list[dict]:
        return self.api.list_routes()
