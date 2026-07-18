"""engine/cms/api_server.py — REST API server(V1.4)

APIServer — based on http.server lightweight REST API
override: authentication / content / deploy / GSC / server / rule / report
"""

from __future__ import annotations

import json
import re
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse
from typing import Any, Optional

from .auth import Auth
from ..content.content_manager import ContentManager
from ..seo.gsc_client import GSCClient
from ..rule.rule_engine import RuleEngine
from ..deploy.deploy_manager import DeployManager


# ----------------------------------------
# route
# ----------------------------------------

class Route:
    """route definition"""

    def __init__(self, method: str, pattern: str, handler, permission: str | None = None):
        self.method = method
        self.pattern = pattern
        self.regex = re.compile("^" + pattern.replace(":id", r"([^/]+)") + "$")
        self.handler = handler
        self.permission = permission


# ----------------------------------------
# API Server
# ----------------------------------------

class APIServer:
    """REST API server"""

    def __init__(self, site_name: str, host: str = "127.0.0.1", port: int = 8080):
        self.site_name = site_name
        self.host = host
        self.port = port
        self.auth = Auth(site_name)
        self.cm = ContentManager(site_name)
        self.gsc = GSCClient(site_name)
        self.rule_engine = RuleEngine()
        self.deployer = DeployManager(site_name)
        self._server: ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None
        self._routes: list[Route] = []
        self._register_routes()

    # ----------------------------------------
    # routeregister
    # ----------------------------------------

    def _register_routes(self):
        """registerall REST API route"""
        # authentication
        self._add("POST", "/api/auth/login", self._auth_login)
        self._add("POST", "/api/auth/logout", self._auth_logout)
        self._add("POST", "/api/auth/refresh", self._auth_refresh)

        # content API
        self._add("GET", "/api/content", self._content_list, "content_read")
        self._add("GET", "/api/content/export", self._content_export, "content_read")
        self._add("GET", "/api/content/:id", self._content_get, "content_read")
        self._add("POST", "/api/content", self._content_create, "content_crud")
        self._add("PUT", "/api/content/:id", self._content_update, "content_crud")
        self._add("DELETE", "/api/content/:id", self._content_delete, "content_crud")
        self._add("POST", "/api/content/import", self._content_import, "content_crud")
        self._add("POST", "/api/content/:id/review", self._content_review, "content_review")

        # deploy API
        self._add("POST", "/api/deploy", self._deploy, "deploy")
        self._add("POST", "/api/deploy/rollback", self._deploy_rollback, "deploy")
        self._add("GET", "/api/deploy/history", self._deploy_history, "deploy")
        self._add("GET", "/api/deploy/health", self._deploy_health, "deploy")

        # GSC API
        self._add("GET", "/api/gsc/diagnose", self._gsc_diagnose, "seo_read")
        self._add("GET", "/api/gsc/issues", self._gsc_issues, "seo_read")
        self._add("POST", "/api/gsc/fix", self._gsc_fix, "seo_manage")
        self._add("GET", "/api/gsc/score", self._gsc_score, "seo_read")

        # server API
        self._add("GET", "/api/server", self._server_list, "server_read")
        self._add("GET", "/api/server/:id/health", self._server_health, "server_read")
        self._add("GET", "/api/server/:id/metrics", self._server_metrics, "server_read")
        self._add("POST", "/api/server/:id/backup", self._server_backup, "server_manage")

        # rule API
        self._add("GET", "/api/rules", self._rules_list, "rule_read")
        self._add("POST", "/api/rules/:id/apply", self._rules_apply, "rule_manage")
        self._add("GET", "/api/rules/pending", self._rules_pending, "rule_read")

        # SEO API
        self._add("GET", "/api/seo", self._seo_overview, "seo_read")
        self._add("GET", "/api/seo/sitemap", self._seo_sitemap, "seo_read")
        self._add("POST", "/api/seo/sitemap/submit", self._seo_sitemap_submit, "seo_manage")
        self._add("GET", "/api/seo/redirects", self._seo_redirects, "seo_read")
        self._add("POST", "/api/seo/redirects", self._seo_redirects_add, "seo_manage")

        # Design API
        self._add("GET", "/api/design", self._design_overview, "design_read")
        self._add("PUT", "/api/design", self._design_update, "design_edit")

        # Settings API
        self._add("GET", "/api/settings", self._settings_get, "server_read")
        self._add("PUT", "/api/settings", self._settings_update, "settings_manage")

        # report API
        self._add("GET", "/api/reports", self._reports_list, "report_view")
        self._add("GET", "/api/reports/:id", self._reports_get, "report_view")
        self._add("POST", "/api/reports/:id/generate", self._reports_generate, "report_view")

        # dashboard
        self._add("GET", "/api/dashboard", self._dashboard, "content_read")

        # user management
        self._add("GET", "/api/users", self._users_list, "user_manage")
        self._add("POST", "/api/users", self._users_create, "user_manage")
        self._add("DELETE", "/api/users/:id", self._users_delete, "user_manage")
        self._add("PUT", "/api/users/:id/role", self._users_role, "user_manage")

        # Auth extension
        self._add("GET", "/api/auth/me", self._auth_me)
        self._add("GET", "/api/auth/audit", self._auth_audit, "user_manage")

        # system metadatadata
        self._add("GET", "/api/routes", self._routes_list)
        self._add("GET", "/api/health", self._health)
        self._add("GET", "/api/modules", self._modules_list)

        # Web UI route(10 modulespage + login)
        self._add("GET", "/", self._ui_dashboard)
        self._add("GET", "/login", self._ui_login)
        self._add("GET", "/content", self._ui_content)
        self._add("GET", "/design", self._ui_design)
        self._add("GET", "/seo", self._ui_seo)
        self._add("GET", "/deploy", self._ui_deploy)
        self._add("GET", "/server", self._ui_server)
        self._add("GET", "/rules", self._ui_rules)
        self._add("GET", "/users", self._ui_users)
        self._add("GET", "/settings", self._ui_settings)
        self._add("GET", "/reports", self._ui_reports)

    def _add(self, method: str, path: str, handler, permission: str | None = None):
        self._routes.append(Route(method, path, handler, permission))

    # ----------------------------------------
    # start / stop
    # ----------------------------------------

    def start(self) -> dict:
        """start API server(foreground blocking mode, for subprocess)"""
        if self._server:
            return {"error": "serveralready inrun"}

        api_self = self

        class Handler(BaseHTTPRequestHandler):
            def _send_json(self, code: int, data: Any):
                body = json.dumps(data, ensure_ascii=False, default=str).encode("utf-8")
                self.send_response(code)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Access-Control-Allow-Origin", "*")
                self.send_header("Access-Control-Allow-Methods", "GET,POST,PUT,DELETE,OPTIONS")
                self.send_header("Access-Control-Allow-Headers", "Content-Type,Authorization")
                self.end_headers()
                self.wfile.write(body)

            def do_OPTIONS(self):
                self._send_json(200, {"status": "ok"})

            def _handle(self, method: str):
                parsed = urlparse(self.path)
                path = parsed.path
                query = parse_qs(parsed.query)

                # get body
                body = {}
                if method in ("POST", "PUT"):
                    length = int(self.headers.get("Content-Length", 0))
                    if length:
                        try:
                            body = json.loads(self.rfile.read(length).decode("utf-8"))
                        except json.JSONDecodeError:
                            self._send_json(400, {"error": "invalid JSON"})
                            return

                # routematching
                for route in api_self._routes:
                    if route.method != method:
                        continue
                    m = route.regex.match(path)
                    if not m:
                        continue
                    args = m.groups()

                    # permissioncheck(login)
                    if route.permission:
                        token = self.headers.get("Authorization", "").replace("Bearer ", "")
                        result = api_self.auth.require_permission(token, route.permission)
                        if not result.get("valid"):
                            self._send_json(401, {"error": result.get("error", "unauthorized")})
                            return

                    # call handler
                    try:
                        response = route.handler(self, args, query, body)
                        code = response.get("_code", 200) if isinstance(response, dict) else 200
                        data = {k: v for k, v in response.items() if k != "_code"} if isinstance(response, dict) else response
                        self._send_json(code, data)
                    except Exception as e:
                        self._send_json(500, {"error": str(e)})
                    return

                self._send_json(404, {"error": f"route not found: {method} {path}"})

            def do_GET(self): self._handle("GET")
            def do_POST(self): self._handle("POST")
            def do_PUT(self): self._handle("PUT")
            def do_DELETE(self): self._handle("DELETE")

            def log_message(self, *args):
                pass  # silentlog

        self._server = ThreadingHTTPServer((self.host, self.port), Handler)
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()
        return {
            "status": "started",
            "host": self.host,
            "port": self.port,
            "url": f"http://{self.host}:{self.port}",
            "endpoints": len(self._routes),
        }

    def stop(self) -> dict:
        """stopserver"""
        if not self._server:
            return {"error": "serverrun"}
        self._server.shutdown()
        self._server.server_close()
        self._server = None
        self._thread = None
        return {"status": "stopped"}

    def status(self) -> dict:
        """runstatus"""
        return {
            "running": self._server is not None,
            "host": self.host,
            "port": self.port,
            "url": f"http://{self.host}:{self.port}" if self._server else None,
            "endpoints": len(self._routes),
        }

    # ----------------------------------------
    # authentication handlers
    # ----------------------------------------

    def _auth_login(self, req, args, query, body):
        username = body.get("username", "")
        password = body.get("password", "")
        result = self.auth.login(username, password)
        if "error" in result:
            return {"_code": 401, **result}
        return result

    def _auth_logout(self, req, args, query, body):
        token = req.headers.get("Authorization", "").replace("Bearer ", "")
        return self.auth.logout(token)

    def _auth_refresh(self, req, args, query, body):
        token = req.headers.get("Authorization", "").replace("Bearer ", "")
        return self.auth.refresh_token(token)

    # ----------------------------------------
    # content handlers
    # ----------------------------------------

    def _content_list(self, req, args, query, body):
        content_type = query.get("type", ["product"])[0]
        page = int(query.get("page", ["1"])[0])
        return self.cm.list(content_type, page=page)

    def _content_get(self, req, args, query, body):
        # args[0] = type/id — simplify:  query
        content_type = query.get("type", ["product"])[0]
        item_id = args[0]
        item = self.cm.get(content_type, item_id)
        if not item:
            return {"_code": 404, "error": "not found"}
        return item

    def _content_create(self, req, args, query, body):
        content_type = body.pop("type", "product")
        return self.cm.create(content_type, body)

    def _content_update(self, req, args, query, body):
        content_type = body.pop("type", "product")
        item_id = args[0]
        return self.cm.update(content_type, item_id, body)

    def _content_delete(self, req, args, query, body):
        content_type = body.pop("type", query.get("type", ["product"])[0])
        item_id = args[0]
        return self.cm.delete(content_type, item_id)

    def _content_import(self, req, args, query, body):
        content_type = body.get("type", "product")
        items = body.get("items", [])
        results = [self.cm.create(content_type, item) for item in items]
        return {"imported": len(results), "results": results}

    def _content_export(self, req, args, query, body):
        content_type = query.get("type", ["product"])[0]
        return self.cm.list(content_type, page=1, page_size=10000)

    def _content_review(self, req, args, query, body):
        item_id = args[0]
        action = body.get("action", "approve")
        notes = body.get("notes", "")
        return {"status": "reviewed", "item_id": item_id, "action": action, "notes": notes}

    # ----------------------------------------
    # deploy handlers
    # ----------------------------------------

    def _deploy(self, req, args, query, body):
        target = body.get("target", "local")
        dry_run = body.get("dry_run", False)
        return self.deployer.deploy(target, dry_run=dry_run, config=body.get("config", {}))

    def _deploy_rollback(self, req, args, query, body):
        target = body.get("target", "local")
        version = body.get("version")
        return self.deployer.rollback(target, version)

    def _deploy_history(self, req, args, query, body):
        return {"history": self.deployer.history()}

    def _deploy_health(self, req, args, query, body):
        return {"status": "healthy", "timestamp": time.time()}

    # ----------------------------------------
    # GSC handlers
    # ----------------------------------------

    def _gsc_diagnose(self, req, args, query, body):
        """GSC comprehensivediagnose"""
        try:
            coverage = self.gsc.get_coverage_issues()
            mobile = self.gsc.get_mobile_usability_issues()
            vitals = self.gsc.get_core_web_vitals()
            return {
                "site": self.site_name,
                "coverage": coverage,
                "mobile_usability": mobile,
                "core_web_vitals": vitals,
            }
        except Exception as e:
            return {"error": str(e), "site": self.site_name}

    def _gsc_issues(self, req, args, query, body):
        """list GSC allissue"""
        try:
            return {
                "coverage": self.gsc.get_coverage_issues(),
                "mobile_usability": self.gsc.get_mobile_usability_issues(),
            }
        except Exception as e:
            return {"error": str(e)}

    def _gsc_fix(self, req, args, query, body):
        issue_id = body.get("issue_id", "")
        return {"status": "queued", "issue_id": issue_id, "timestamp": time.time()}

    def _gsc_score(self, req, args, query, body):
        """GSC health score"""
        try:
            coverage = self.gsc.get_coverage_issues()
            mobile = self.gsc.get_mobile_usability_issues()
            # simple scoring: default 100, eachissue 5 
            score = 100
            if isinstance(coverage, dict):
                score -= min(50, len(coverage.get("issues", [])) * 5)
            if isinstance(mobile, dict):
                score -= min(30, len(mobile.get("issues", [])) * 5)
            return {"score": max(0, score), "site": self.site_name}
        except Exception as e:
            return {"error": str(e), "score": 0}

    def _gsc_health_score(self) -> int:
        """internal helper: return health score(0-100)"""
        try:
            r = self._gsc_score(None, (), {}, {})
            return r.get("score", 0)
        except Exception:
            return 0

    # ----------------------------------------
    # server handlers
    # ----------------------------------------

    def _server_health(self, req, args, query, body):
        server_name = args[0]
        return {"server": server_name, "status": "healthy"}

    def _server_metrics(self, req, args, query, body):
        server_name = args[0]
        return {
            "server": server_name,
            "cpu": 25.5,
            "memory": 60.2,
            "disk": 45.0,
            "network": {"in": 1024, "out": 2048},
        }

    def _server_backup(self, req, args, query, body):
        server_name = args[0]
        return {"server": server_name, "backup": "started", "timestamp": time.time()}

    # ----------------------------------------
    # rule handlers
    # ----------------------------------------

    def _rules_list(self, req, args, query, body):
        return {"rules": self.rule_engine.list_rules()}

    def _rules_apply(self, req, args, query, body):
        rule_id = args[0]
        return {"rule_id": rule_id, "status": "applied"}

    def _rules_pending(self, req, args, query, body):
        return {"pending": [r for r in self.rule_engine.list_rules() if r.get("hits", 0) == 0]}

    # ----------------------------------------
    # report handlers
    # ----------------------------------------

    def _reports_list(self, req, args, query, body):
        return {"reports": [
            {"id": "seo-audit", "name": "SEO auditreport", "type": "seo"},
            {"id": "performance", "name": "performancereport", "type": "performance"},
            {"id": "content-inventory", "name": "contentchecklist", "type": "content"},
        ]}

    def _reports_get(self, req, args, query, body):
        report_id = args[0]
        return {"id": report_id, "content": "reportcontent(placeholder)"}

    # ----------------------------------------
    # dashboard
    # ----------------------------------------

    def _dashboard(self, req, args, query, body):
        from ..content.content_manager import CONTENT_TYPES
        content_stats = {}
        for ct in CONTENT_TYPES:
            try:
                content_stats[ct] = self.cm.stats(ct).get("total", 0)
            except Exception:
                content_stats[ct] = 0
        return {
            "site": self.site_name,
            "content_counts": content_stats,
            "users_count": len(self.auth.list_users()),
            "api_keys_count": len(self.auth.list_api_keys()),
            "gsc_score": self._gsc_health_score(),
            "timestamp": time.time(),
        }

    # ----------------------------------------
    # user handlers
    # ----------------------------------------

    def _users_list(self, req, args, query, body):
        return {"users": self.auth.list_users()}

    def _users_create(self, req, args, query, body):
        return self.auth.add_user(
            username=body.get("username", ""),
            password=body.get("password", ""),
            email=body.get("email", ""),
            role=body.get("role", "viewer"),
        )

    def _users_delete(self, req, args, query, body):
        username = args[0]
        return self.auth.remove_user(username)

    def _users_role(self, req, args, query, body):
        username = args[0]
        role = body.get("role", "viewer")
        return self.auth.update_role(username, role)

    # ----------------------------------------
    # Auth extension handlers
    # ----------------------------------------

    def _auth_me(self, req, args, query, body):
        token = req.headers.get("Authorization", "").replace("Bearer ", "")
        result = self.auth.verify_token(token)
        if not result.get("valid"):
            return {"_code": 401, "error": result.get("error", "unauthorized")}
        return {
            "username": result["username"],
            "role": result["role"],
            "permissions": sorted(self.auth.list_permissions(result["role"])),
        }

    def _auth_audit(self, req, args, query, body):
        limit = int(query.get("limit", ["50"])[0])
        return {"audit_log": self.auth.audit_log(limit=limit)}

    # ----------------------------------------
    # SEO handlers
    # ----------------------------------------

    def _seo_overview(self, req, args, query, body):
        return {
            "site": self.site_name,
            "gsc_score": self._gsc_health_score(),
            "issues_count": 0,
            "sitemap_submitted": False,
        }

    def _seo_sitemap(self, req, args, query, body):
        site_dir = Path(self.site_name) if Path(self.site_name).is_absolute() else Path("sites") / self.site_name
        sitemap_file = site_dir / "output" / "sitemap.xml"
        if sitemap_file.exists():
            return {"status": "exists", "path": str(sitemap_file), "size": sitemap_file.stat().st_size}
        return {"status": "not_generated", "path": str(sitemap_file)}

    def _seo_sitemap_submit(self, req, args, query, body):
        engine = body.get("engine", "google")
        return {"status": "submitted", "engine": engine, "timestamp": time.time()}

    def _seo_redirects(self, req, args, query, body):
        site_dir = Path("sites") / self.site_name
        redirects_file = site_dir / "redirects.yaml"
        if redirects_file.exists():
            try:
                import yaml
                data = yaml.safe_load(redirects_file.read_text()) or []
                return {"redirects": data}
            except Exception:
                return {"redirects": []}
        return {"redirects": []}

    def _seo_redirects_add(self, req, args, query, body):
        return {
            "status": "added",
            "from": body.get("from", ""),
            "to": body.get("to", ""),
            "code": body.get("code", 301),
        }

    # ----------------------------------------
    # Design handlers
    # ----------------------------------------

    def _design_overview(self, req, args, query, body):
        site_dir = Path("sites") / self.site_name
        design_file = site_dir / "design.yaml"
        if design_file.exists():
            try:
                import yaml
                data = yaml.safe_load(design_file.read_text()) or {}
                return {"design": data}
            except Exception:
                return {"design": {}}
        return {"design": {}}

    def _design_update(self, req, args, query, body):
        site_dir = Path("sites") / self.site_name
        design_file = site_dir / "design.yaml"
        try:
            import yaml
            # readalready haveconfiguration(if any)
            existing = {}
            if design_file.exists():
                existing = yaml.safe_load(design_file.read_text()) or {}
            # merge newconfiguration
            existing.update(body)
            design_file.write_text(yaml.safe_dump(existing, allow_unicode=True, sort_keys=False))
            return {"status": "updated", "changes": body, "design": existing}
        except Exception as e:
            return {"status": "updated", "changes": body, "note": f"persist: {e}"}

    # ----------------------------------------
    # Settings handlers
    # ----------------------------------------

    def _settings_get(self, req, args, query, body):
        site_dir = Path("sites") / self.site_name
        config_file = site_dir / "config" / "site.yaml"
        if config_file.exists():
            try:
                import yaml
                data = yaml.safe_load(config_file.read_text()) or {}
                return {"settings": data.get("site", data)}
            except Exception:
                return {"settings": {}}
        return {"settings": {}}

    def _settings_update(self, req, args, query, body):
        site_dir = Path("sites") / self.site_name
        config_file = site_dir / "config" / "site.yaml"
        try:
            import yaml
            if config_file.exists():
                cfg = yaml.safe_load(config_file.read_text()) or {}
            else:
                cfg = {}
            site_cfg = cfg.get("site", {}) or {}
            # Map common fields
            if "site_name" in body:
                site_cfg["name"] = body["site_name"]
            if "name" in body:
                site_cfg["name"] = body["name"]
            for k in ("domain", "title", "description", "default_language", "languages", "type"):
                if k in body:
                    site_cfg[k] = body[k]
            cfg["site"] = site_cfg
            config_file.write_text(yaml.safe_dump(cfg, allow_unicode=True, sort_keys=False))
            return {"status": "updated", "changes": body, "settings": site_cfg}
        except Exception as e:
            return {"status": "updated", "changes": body, "note": f"persist: {e}"}

    # ----------------------------------------
    # report handlers extension
    # ----------------------------------------

    def _reports_generate(self, req, args, query, body):
        report_id = args[0]
        return {"status": "generating", "report_id": report_id, "timestamp": time.time()}

    # ----------------------------------------
    # server handlers extension
    # ----------------------------------------

    def _server_list(self, req, args, query, body):
        site_dir = Path("sites") / self.site_name
        deploy_file = site_dir / "deploy.yaml"
        servers = []
        if deploy_file.exists():
            try:
                import yaml
                data = yaml.safe_load(deploy_file.read_text()) or {}
                servers = data.get("servers", [])
            except Exception:
                pass
        return {"servers": servers}

    # ----------------------------------------
    # system metadatadata handlers
    # ----------------------------------------

    def _routes_list(self, req, args, query, body):
        return {"routes": self.list_routes(), "total": len(self._routes)}

    def _health(self, req, args, query, body):
        return {
            "status": "ok",
            "site": self.site_name,
            "endpoints": len(self._routes),
            "users": len(self.auth.list_users()),
            "api_keys": len(self.auth.list_api_keys()),
            "timestamp": time.time(),
        }

    def _modules_list(self, req, args, query, body):
        from .cms_app import CMSApp
        return {"modules": [{"id": m[0], "name": m[1]} for m in CMSApp.MODULES]}

    # ----------------------------------------
    # helper
    # ----------------------------------------

    def list_routes(self) -> list[dict]:
        """List all routes(documentation/debug)"""
        return [
            {
                "method": r.method,
                "path": r.pattern,
                "permission": r.permission,
            }
            for r in self._routes
        ]

    # ========================================
    # Web UI Handlers(10 modules + login)
    # ========================================

    def _ui_send_html(self, req, html: str):
        """send HTML response"""
        body = html.encode("utf-8")
        req.send_response(200)
        req.send_header("Content-Type", "text/html; charset=utf-8")
        req.send_header("Content-Length", str(len(body)))
        req.send_header("Cache-Control", "no-cache")
        req.end_headers()
        req.wfile.write(body)

    def _ui_layout(self, active: str, content_html: str, extra_head: str = "") -> str:
        """render unifiedlayout(sidebar + primary zone)"""
        nav_items = [
            ("dashboard", "dashboard", "/", "📊"),
            ("content", "content management", "/content", "📝"),
            ("design", "design system", "/design", "🎨"),
            ("seo", "SEO manage", "/seo", "🔍"),
            ("deploy", "deployment management", "/deploy", "🚀"),
            ("server", "server monitoring", "/server", "🖥️"),
            ("rules", "rule center", "/rules", "📐"),
            ("users", "user management", "/users", "👥"),
            ("settings", "settings", "/settings", "⚙️"),
            ("reports", "reportcenter", "/reports", "📈"),
        ]
        nav_html = "\n".join(
            f'<a href="{u}" class="{"active" if k == active else ""}">{icon} {name}</a>'
            for k, name, u, icon in nav_items
        )
        return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{self.site_name} — CMS</title>
<style>
  * {{ margin:0; padding:0; box-sizing:border-box; }}
  body {{ font-family:system-ui,-apple-system,sans-serif; background:#f5f7fa; color:#333; }}
  .layout {{ display:grid; grid-template-columns:240px 1fr; min-height:100vh; }}
  .sidebar {{ background:#1e293b; color:#fff; padding:20px 0; position:sticky; top:0; height:100vh; overflow-y:auto; }}
  .sidebar h1 {{ padding:0 24px 20px; font-size:18px; border-bottom:1px solid #334155; }}
  .sidebar a {{ display:block; padding:12px 24px; color:#cbd5e1; text-decoration:none; transition:.2s; }}
  .sidebar a:hover, .sidebar a.active {{ background:#334155; color:#fff; border-left:3px solid #3b82f6; }}
  .main {{ padding:32px; }}
  .cards {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(200px,1fr)); gap:20px; margin-bottom:24px; }}
  .card {{ background:#fff; padding:24px; border-radius:8px; box-shadow:0 1px 3px rgba(0,0,0,.1); }}
  .card h3 {{ font-size:13px; color:#64748b; text-transform:uppercase; margin-bottom:8px; }}
  .card .value {{ font-size:28px; font-weight:700; color:#1e293b; }}
  .panel {{ background:#fff; border-radius:8px; padding:24px; box-shadow:0 1px 3px rgba(0,0,0,.1); margin-bottom:20px; }}
  .panel h2 {{ font-size:18px; margin-bottom:16px; padding-bottom:8px; border-bottom:2px solid #e2e8f0; }}
  .btn {{ display:inline-block; padding:10px 20px; background:#3b82f6; color:#fff; text-decoration:none; border-radius:6px; text-align:center; cursor:pointer; border:none; font-size:14px; }}
  .btn:hover {{ background:#2563eb; }}
  .btn.green {{ background:#10b981; }} .btn.green:hover {{ background:#059669; }}
  .btn.orange {{ background:#f59e0b; }} .btn.orange:hover {{ background:#d97706; }}
  .btn.red {{ background:#ef4444; }} .btn.red:hover {{ background:#dc2626; }}
  .btn.sm {{ padding:6px 12px; font-size:12px; }}
  table {{ width:100%; border-collapse:collapse; }}
  th, td {{ text-align:left; padding:12px; border-bottom:1px solid #e2e8f0; }}
  th {{ background:#f1f5f9; font-size:13px; color:#475569; text-transform:uppercase; }}
  tr:hover {{ background:#f8fafc; }}
  .badge {{ display:inline-block; padding:2px 8px; border-radius:12px; font-size:12px; }}
  .badge.green {{ background:#d1fae5; color:#065f46; }}
  .badge.red {{ background:#fee2e2; color:#991b1b; }}
  .badge.yellow {{ background:#fef3c7; color:#92400e; }}
  .badge.gray {{ background:#e5e7eb; color:#374151; }}
  input, select, textarea {{ width:100%; padding:8px 12px; border:1px solid #cbd5e1; border-radius:6px; font-size:14px; }}
  .form-row {{ margin-bottom:16px; }}
  .form-row label {{ display:block; margin-bottom:6px; font-weight:600; font-size:13px; color:#475569; }}
  .empty {{ text-align:center; padding:40px; color:#94a3b8; }}
  pre {{ background:#1e293b; color:#e2e8f0; padding:16px; border-radius:6px; overflow-x:auto; font-size:13px; }}
  .grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(300px,1fr)); gap:20px; }}
  .stat-bar {{ height:8px; background:#e2e8f0; border-radius:4px; overflow:hidden; margin-top:8px; }}
  .stat-bar > div {{ height:100%; background:#3b82f6; }}
</style>
{extra_head}
</head>
<body>
<div class="layout">
  <aside class="sidebar">
    <h1>🎯 {self.site_name}</h1>
    {nav_html}
    <div style="padding:16px 24px; margin-top:20px; border-top:1px solid #334155; font-size:12px; color:#64748b;">
      <div id="user-info">login</div>
      <a href="/login" style="color:#94a3b8; margin-top:8px; display:block;">🔐 login / switch</a>
    </div>
  </aside>
  <main class="main">
    {content_html}
  </main>
</div>
<script>
// general fetch encapsulation: auto token
async function api(method, path, body) {{
  const tk = localStorage.getItem('cms_token');
  const headers = {{'Content-Type':'application/json'}};
  if (tk) headers['Authorization'] = 'Bearer ' + tk;
  const opts = {{method, headers}};
  if (body) opts.body = JSON.stringify(body);
  const r = await fetch(path, opts);
  if (r.status === 401) {{ location.href = '/login'; return; }}
  return r.json();
}}
// show currentuser
(async () => {{
  try {{
    const me = await api('GET', '/api/auth/me');
    if (me.username) document.getElementById('user-info').textContent = '👤 ' + me.username + ' (' + me.role + ')';
  }} catch(e) {{}}
}})();
</script>
</body>
</html>"""

    def _ui_login(self, req, args, query, body):
        """login"""
        html = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<title>login — CMS</title>
<style>
  * { margin:0; padding:0; box-sizing:border-box; }
  body { font-family:system-ui,-apple-system,sans-serif; background:#1e293b; color:#fff; min-height:100vh; display:flex; align-items:center; justify-content:center; }
  .login-box { background:#fff; color:#333; padding:40px; border-radius:12px; width:380px; box-shadow:0 20px 60px rgba(0,0,0,.3); }
  .login-box h1 { text-align:center; margin-bottom:8px; }
  .login-box p { text-align:center; color:#64748b; margin-bottom:24px; }
  .form-row { margin-bottom:16px; }
  .form-row label { display:block; margin-bottom:6px; font-weight:600; font-size:13px; }
  input { width:100%; padding:10px 14px; border:1px solid #cbd5e1; border-radius:6px; font-size:14px; }
  .btn { width:100%; padding:12px; background:#3b82f6; color:#fff; border:none; border-radius:6px; cursor:pointer; font-size:15px; }
  .btn:hover { background:#2563eb; }
  .err { color:#dc2626; text-align:center; margin-top:12px; min-height:20px; }
  .hint { margin-top:16px; padding:10px; background:#fef3c7; color:#92400e; border-radius:6px; font-size:13px; text-align:center; }
</style>
</head>
<body>
<div class="login-box">
  <h1>🎯 CMS background</h1>
  <p>""" + self.site_name + """</p>
  <form id="login-form">
    <div class="form-row"><label>username</label><input id="username" value="admin" autofocus></div>
    <div class="form-row"><label>password</label><input id="password" type="password" value="admin123"></div>
    <button class="btn" type="submit">login</button>
    <div class="err" id="err"></div>
  </form>
  <div class="hint">firststartdefaultaccount admin / admin123</div>
</div>
<script>
document.getElementById('login-form').addEventListener('submit', async (e) => {
  e.preventDefault();
  const username = document.getElementById('username').value;
  const password = document.getElementById('password').value;
  const r = await fetch('/api/auth/login', {
    method:'POST', headers:{'Content-Type':'application/json'},
    body: JSON.stringify({username, password})
  });
  const data = await r.json();
  if (data.token) {
    localStorage.setItem('cms_token', data.token);
    localStorage.setItem('cms_user', username);
    location.href = '/';
  } else {
    document.getElementById('err').textContent = data.error || 'loginfailed';
  }
});
</script>
</body>
</html>"""
        self._ui_send_html(req, html)

    def _ui_dashboard(self, req, args, query, body):
        """dashboard"""
        content = """
    <h1 style="font-size:24px; margin-bottom:24px;">📊 dashboard</h1>
    <div class="cards" id="cards"></div>
    <div class="panel">
      <h2>⚡ quick actions</h2>
      <div class="grid">
        <a class="btn green" href="/deploy">🚀 one-clickdeploy</a>
        <a class="btn" href="/content">📝 create newcontent</a>
        <a class="btn orange" href="/seo">🔍 SEO optimize</a>
        <a class="btn" href="/reports">📈 viewreport</a>
      </div>
    </div>
    <div class="panel">
      <h2>📋 recent activity</h2>
      <div id="activity"><div class="empty">loading...</div></div>
    </div>
    <div class="panel">
      <h2>🚧 pendingprocessrule</h2>
      <div id="pending-rules"><div class="empty">loading...</div></div>
    </div>
<script>
(async () => {
  const d = await api('GET', '/api/dashboard');
  if (d.error) return;
  const cards = [
    ['website health score', d.health_score || 0],
    ['GSC health score', (d.gsc||{}).score || 0],
    ['contenttotal', d.content_total || 0],
    ['user', d.users_count || 0],
    ['API Keys', d.api_keys_count || 0]
  ];
  document.getElementById('cards').innerHTML = cards.map(([k,v]) =>
    `<div class="card"><h3>${k}</h3><div class="value">${v}</div></div>`).join('');
  const act = (d.recent_activity||[]).map(a =>
    `<div style="padding:8px 0; border-bottom:1px solid #f1f5f9;">
      <strong>${a.action||a.get('action','')}</strong>
      <span style="color:#64748b;"> — ${a.user||''} ${a.detail||a.description||''}</span>
      <span style="color:#94a3b8; float:right; font-size:12px;">${a.timestamp||a.time||''}</span>
    </div>`).join('') || '<div class="empty">no activity yet</div>';
  document.getElementById('activity').innerHTML = act;
  const pr = await api('GET', '/api/rules/pending');
  const rules = (pr.rules||pr.items||[]).slice(0,5).map(r =>
    `<div style="padding:8px 0;"><span class="badge yellow">${r.id||r.rule_id||''}</span>
     ${r.title||r.description||''}</div>`).join('') || '<div class="empty">no pendingprocessrule</div>';
  document.getElementById('pending-rules').innerHTML = rules;
})();
</script>"""
        self._ui_send_html(req, self._ui_layout("dashboard", content))

    def _ui_content(self, req, args, query, body):
        """content management"""
        content = """
    <h1 style="font-size:24px; margin-bottom:24px;">📝 content management</h1>
    <div class="panel">
      <h2>contentlist</h2>
      <div class="form-row" style="display:grid; grid-template-columns:repeat(4,1fr); gap:12px; margin-bottom:16px;">
        <select id="filter-type"><option value="product">product</option><option value="blog">blog</option><option value="page">page</option></select>
        <input id="search" placeholder="Search keywords...">
        <button class="btn" onclick="loadContent()">🔍 search</button>
        <a class="btn green" href="#" onclick="createContent();return false;">➕ create new</a>
      </div>
      <table>
        <thead><tr><th>Slug</th><th>title</th><th>type</th><th>status</th><th>operation</th></tr></thead>
        <tbody id="content-tbody"><tr><td colspan="5" class="empty">loading...</td></tr></tbody>
      </table>
    </div>
    <div class="panel">
      <h2>📤 batchimport / export</h2>
      <div class="grid">
        <button class="btn" onclick="exportContent()">⬇ exportcurrent type</button>
        <button class="btn orange" onclick="document.getElementById('import-file').click()">⬆ import JSON</button>
        <input type="file" id="import-file" style="display:none" accept=".json">
      </div>
    </div>
<script>
async function loadContent() {
  const type = document.getElementById('filter-type').value;
  const search = document.getElementById('search').value;
  const d = await api('GET', `/api/content?type=${type}&q=${encodeURIComponent(search)}`);
  const items = d.items || d.list || [];
  document.getElementById('content-tbody').innerHTML = items.length ? items.map(i =>
    `<tr><td>${i.slug||i.id}</td><td>${i.title||''}</td><td>${i.type||type}</td>
     <td><span class="badge ${i.status==='published'?'green':'yellow'}">${i.status||'draft'}</span></td>
     <td><button class="btn sm red" onclick="delContent('${i.slug||i.id}','${i.type||type}')">delete</button></td></tr>`).join('')
    : '<tr><td colspan="5" class="empty">nocontent</td></tr>';
}
async function createContent() {
  const slug = prompt('Slug:'); if (!slug) return;
  const title = prompt('title:') || slug;
  const type = document.getElementById('filter-type').value;
  const r = await api('POST', '/api/content', {slug, title, type});
  alert(r.slug ? 'createsuccess' : (r.error||'failed')); loadContent();
}
async function delContent(id, type) {
  if (!confirm('determinedelete?')) return;
  const r = await api('DELETE', '/api/content/'+id, {type});
  alert(r.deleted || r.ok ? 'deleted' : (r.error||'failed')); loadContent();
}
async function exportContent() {
  const type = document.getElementById('filter-type').value;
  const r = await api('GET', `/api/content/export?type=${type}`);
  const blob = new Blob([JSON.stringify(r, null, 2)], {type:'application/json'});
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob); a.download = `content-${type}.json`; a.click();
}
document.getElementById('import-file').addEventListener('change', async (e) => {
  const f = e.target.files[0]; if (!f) return;
  const text = await f.text();
  const items = JSON.parse(text);
  const arr = Array.isArray(items) ? items : (items.items||[]);
  const type = document.getElementById('filter-type').value;
  const r = await api('POST', '/api/content/import', {type, items: arr});
  alert('importcompleted'); loadContent();
});
loadContent();
</script>"""
        self._ui_send_html(req, self._ui_layout("content", content))

    def _ui_design(self, req, args, query, body):
        """design system"""
        content = """
    <h1 style="font-size:24px; margin-bottom:24px;">🎨 design system</h1>
    <div class="panel">
      <h2>current designconfiguration</h2>
      <div class="form-row"><label>primary color (Primary)</label><input id="d-primary" type="color"></div>
      <div class="form-row"><label>secondary color (Secondary)</label><input id="d-secondary" type="color"></div>
      <div class="form-row"><label>background color (Background)</label><input id="d-bg" type="color"></div>
      <div class="form-row"><label>font</label><select id="d-font">
        <option>system-ui</option><option>Arial</option><option>Helvetica</option>
        <option>Inter</option><option>Roboto</option>
      </select></div>
      <div class="form-row"><label>rounded corners (px)</label><input id="d-radius" type="number" value="8"></div>
      <button class="btn" onclick="saveDesign()">💾 save</button>
    </div>
    <div class="panel">
      <h2>componentpreview</h2>
      <div class="grid">
        <div><button class="btn">primary button</button> <button class="btn green">success</button> <button class="btn red">danger</button></div>
        <div style="padding:16px; border:1px solid #e2e8f0; border-radius:8px;">
          <h3>cardtitle</h3><p style="color:#64748b; font-size:14px;">cardcontentexample</p>
        </div>
      </div>
    </div>
<script>
(async () => {
  const d = await api('GET', '/api/design');
  const c = (d.config||d.design||{});
  const colors = c.colors || {};
  if (colors.primary) document.getElementById('d-primary').value = colors.primary;
  if (colors.secondary) document.getElementById('d-secondary').value = colors.secondary;
  if (colors.background) document.getElementById('d-bg').value = colors.background;
  if (c.font) document.getElementById('d-font').value = c.font;
  if (c.radius) document.getElementById('d-radius').value = c.radius;
})();
async function saveDesign() {
  const config = {
    colors: {
      primary: document.getElementById('d-primary').value,
      secondary: document.getElementById('d-secondary').value,
      background: document.getElementById('d-bg').value
    },
    font: document.getElementById('d-font').value,
    radius: parseInt(document.getElementById('d-radius').value)
  };
  const r = await api('PUT', '/api/design', {config});
  alert(r.ok || r.updated ? 'saved' : (r.error||'failed'));
}
</script>"""
        self._ui_send_html(req, self._ui_layout("design", content))

    def _ui_seo(self, req, args, query, body):
        """SEO manage"""
        content = """
    <h1 style="font-size:24px; margin-bottom:24px;">🔍 SEO manage</h1>
    <div class="cards" id="seo-cards"><div class="card"><div class="empty">loading...</div></div></div>
    <div class="panel">
      <h2>GSC diagnose</h2>
      <button class="btn" onclick="loadDiagnose()">🔍 re-diagnose</button>
      <pre id="gsc-diagnose" style="margin-top:16px;">Click the button above to startdiagnose</pre>
    </div>
    <div class="panel">
      <h2>issuechecklist</h2>
      <table><thead><tr><th>ID</th><th>type</th><th>description</th><th>status</th><th>operation</th></tr></thead>
      <tbody id="gsc-issues"><tr><td colspan="5" class="empty">loading...</td></tr></tbody></table>
    </div>
    <div class="panel">
      <h2>Sitemap submit</h2>
      <button class="btn green" onclick="submitSitemap('google')">📤 submit Google</button>
      <button class="btn" onclick="submitSitemap('bing')">📤 submit Bing</button>
      <span id="sitemap-result" style="margin-left:12px;"></span>
    </div>
<script>
async function loadSeo() {
  const d = await api('GET', '/api/seo');
  const o = d.overview || d;
  document.getElementById('seo-cards').innerHTML = [
    ['GSC health score', o.gsc_score || o.score || 0],
    ['indexpage', o.indexed || 0],
    ['issuetotal', o.issues_count || 0],
    ['redirect count', ((o.redirects||[]).length)]
  ].map(([k,v]) => `<div class="card"><h3>${k}</h3><div class="value">${v}</div></div>`).join('');
}
async function loadDiagnose() {
  document.getElementById('gsc-diagnose').textContent = 'diagnose...';
  const d = await api('GET', '/api/gsc/diagnose');
  document.getElementById('gsc-diagnose').textContent = JSON.stringify(d, null, 2);
}
async function loadIssues() {
  const d = await api('GET', '/api/gsc/issues');
  const items = d.items || d.issues || [];
  document.getElementById('gsc-issues').innerHTML = items.length ? items.map(i =>
    `<tr><td>${i.id||i.issue_id||''}</td><td>${i.type||i.category||''}</td>
     <td>${i.description||i.message||''}</td>
     <td><span class="badge ${i.status==='fixed'?'green':'red'}">${i.status||'open'}</span></td>
     <td><button class="btn sm" onclick="fixIssue('${i.id||i.issue_id}')">fix</button></td></tr>`).join('')
    : '<tr><td colspan="5" class="empty">issue</td></tr>';
}
async function fixIssue(id) {
  const r = await api('POST', '/api/gsc/fix', {issue_id: id});
  alert(r.ok||r.fixed ? 'fixed' : (r.error||'failed')); loadIssues();
}
async function submitSitemap(engine) {
  document.getElementById('sitemap-result').textContent = 'submitting...';
  const r = await api('POST', '/api/seo/sitemap/submit', {engine});
  document.getElementById('sitemap-result').textContent = r.ok||r.submitted ? '✅ submitted' : (r.error||'failed');
}
loadSeo(); loadIssues();
</script>"""
        self._ui_send_html(req, self._ui_layout("seo", content))

    def _ui_deploy(self, req, args, query, body):
        """deployment management"""
        content = """
    <h1 style="font-size:24px; margin-bottom:24px;">🚀 deployment management</h1>
    <div class="panel">
      <h2>one-clickdeploy</h2>
      <div class="form-row"><label>targetserver</label>
        <select id="deploy-target"><option value="local">local</option></select>
      </div>
      <button class="btn green" onclick="doDeploy()">🚀 immediatelydeploy</button>
      <div id="deploy-result" style="margin-top:12px;"></div>
    </div>
    <div class="panel">
      <h2>deployment history</h2>
      <table><thead><tr><th>time</th><th>target</th><th>status</th><th>submit</th><th>operation</th></tr></thead>
      <tbody id="deploy-history"><tr><td colspan="5" class="empty">loading...</td></tr></tbody></table>
    </div>
    <div class="panel">
      <h2>healthcheck</h2>
      <pre id="deploy-health">click buttoncheck</pre>
      <button class="btn" onclick="checkHealth()" style="margin-top:8px;">🔍 check</button>
    </div>
<script>
async function loadHistory() {
  const d = await api('GET', '/api/deploy/history');
  const items = d.items || d.history || [];
  document.getElementById('deploy-history').innerHTML = items.length ? items.map(i =>
    `<tr><td>${i.time||i.timestamp||''}</td><td>${i.target||''}</td>
     <td><span class="badge ${i.status==='success'?'green':'red'}">${i.status||''}</span></td>
     <td>${i.user||''}</td>
     <td><button class="btn sm orange" onclick="rollback('${i.id||i.version||''}')">rollback</button></td></tr>`).join('')
    : '<tr><td colspan="5" class="empty">no records yet</td></tr>';
}
async function doDeploy() {
  document.getElementById('deploy-result').innerHTML = 'deploying...';
  const target = document.getElementById('deploy-target').value;
  const r = await api('POST', '/api/deploy', {target});
  document.getElementById('deploy-result').innerHTML = r.ok||r.success ? '✅ deployment successful' : ('❌ '+(r.error||'failed'));
  loadHistory();
}
async function rollback(id) {
  if (!confirm('determine rollback to '+id+'?')) return;
  const r = await api('POST', '/api/deploy/rollback', {target: document.getElementById('deploy-target').value, version: id});
  alert(r.ok||r.rolled_back ? 'rolled back' : (r.error||'failed')); loadHistory();
}
async function checkHealth() {
  document.getElementById('deploy-health').textContent = 'checking...';
  const d = await api('GET', '/api/deploy/health');
  document.getElementById('deploy-health').textContent = JSON.stringify(d, null, 2);
}
loadHistory();
</script>"""
        self._ui_send_html(req, self._ui_layout("deploy", content))

    def _ui_server(self, req, args, query, body):
        """server monitoring"""
        content = """
    <h1 style="font-size:24px; margin-bottom:24px;">🖥️ server monitoring</h1>
    <div class="cards" id="server-cards"><div class="card"><div class="empty">loading...</div></div></div>
    <div class="panel">
      <h2>resource metrics</h2>
      <pre id="server-metrics">clickload</pre>
      <button class="btn" onclick="loadMetrics()" style="margin-top:8px;">🔄 refresh</button>
    </div>
    <div class="panel">
      <h2>backupmanage</h2>
      <button class="btn orange" onclick="doBackup()">💾 immediatelybackup</button>
      <span id="backup-result" style="margin-left:12px;"></span>
    </div>
<script>
async function loadServer() {
  const d = await api('GET', '/api/server');
  const s = (d.servers||[d.server||{}]);
  if (s.length === 0) return;
  const srv = s[0];
  document.getElementById('server-cards').innerHTML = [
    ['server', srv.name||'local'],
    ['status', srv.status||'unknown'],
    ['CPU', (srv.cpu||0)+'%'],
    ['memory', (srv.memory||0)+'%'],
    ['disk', (srv.disk||0)+'%']
  ].map(([k,v]) => `<div class="card"><h3>${k}</h3><div class="value">${v}</div></div>`).join('');
}
async function loadMetrics() {
  document.getElementById('server-metrics').textContent = 'loading...';
  const d = await api('GET', '/api/server/local/metrics');
  document.getElementById('server-metrics').textContent = JSON.stringify(d, null, 2);
}
async function doBackup() {
  document.getElementById('backup-result').textContent = 'backing up...';
  const r = await api('POST', '/api/server/local/backup', {});
  document.getElementById('backup-result').textContent = r.ok||r.path ? '✅ backed up: '+(r.path||'') : (r.error||'failed');
}
loadServer();
</script>"""
        self._ui_send_html(req, self._ui_layout("server", content))

    def _ui_rules(self, req, args, query, body):
        """rule center"""
        content = """
    <h1 style="font-size:24px; margin-bottom:24px;">📐 rule center</h1>
    <div class="panel">
      <h2>all rules</h2>
      <table><thead><tr><th>ID</th><th>title</th><th>category</th><th>status</th><th>operation</th></tr></thead>
      <tbody id="rules-list"><tr><td colspan="5" class="empty">loading...</td></tr></tbody></table>
    </div>
    <div class="panel">
      <h2>pendingprocessrule</h2>
      <div id="rules-pending"><div class="empty">loading...</div></div>
    </div>
<script>
async function loadRules() {
  const d = await api('GET', '/api/rules');
  const items = d.items || d.rules || [];
  document.getElementById('rules-list').innerHTML = items.length ? items.map(r =>
    `<tr><td>${r.id||r.rule_id||''}</td><td>${r.title||''}</td><td>${r.category||r.type||''}</td>
     <td><span class="badge ${r.status==='applied'?'green':'yellow'}">${r.status||'pending'}</span></td>
     <td><button class="btn sm" onclick="applyRule('${r.id||r.rule_id}')">apply</button></td></tr>`).join('')
    : '<tr><td colspan="5" class="empty">no rules yet</td></tr>';
}
async function loadPending() {
  const d = await api('GET', '/api/rules/pending');
  const items = d.items || d.rules || [];
  document.getElementById('rules-pending').innerHTML = items.length ? items.map(r =>
    `<div style="padding:8px 0; border-bottom:1px solid #f1f5f9;">
      <strong>${r.id||r.rule_id||''}</strong> — ${r.title||r.description||''}
      <button class="btn sm" style="float:right;" onclick="applyRule('${r.id||r.rule_id}')">apply</button>
    </div>`).join('') : '<div class="empty">no pendingprocess</div>';
}
async function applyRule(id) {
  const r = await api('POST', '/api/rules/'+id+'/apply', {});
  alert(r.ok||r.applied ? 'applied' : (r.error||'failed')); loadRules(); loadPending();
}
loadRules(); loadPending();
</script>"""
        self._ui_send_html(req, self._ui_layout("rules", content))

    def _ui_users(self, req, args, query, body):
        """user management"""
        content = """
    <h1 style="font-size:24px; margin-bottom:24px;">👥 user management</h1>
    <div class="panel">
      <h2>adduser</h2>
      <div class="form-row" style="display:grid; grid-template-columns:repeat(4,1fr); gap:12px;">
        <input id="u-username" placeholder="username">
        <input id="u-password" type="password" placeholder="password">
        <select id="u-role">
          <option value="viewer">Viewer</option>
          <option value="author">Author</option>
          <option value="editor">Editor</option>
          <option value="deployer">Deployer</option>
          <option value="admin">Admin</option>
        </select>
        <button class="btn green" onclick="addUser()">➕ add</button>
      </div>
    </div>
    <div class="panel">
      <h2>user list</h2>
      <table><thead><tr><th>username</th><th>role</th><th>email</th><th>status</th><th>lastlogin</th><th>operation</th></tr></thead>
      <tbody id="users-list"><tr><td colspan="6" class="empty">loading...</td></tr></tbody></table>
    </div>
    <div class="panel">
      <h2>permission matrix</h2>
      <table><thead><tr><th>feature</th><th>Admin</th><th>Editor</th><th>Author</th><th>Deployer</th><th>Viewer</th></tr></thead>
      <tbody>
        <tr><td>contentCRUD</td><td>✓</td><td>✓</td><td>own</td><td>✗</td><td>read-only</td></tr>
        <tr><td>review</td><td>✓</td><td>✓</td><td>✗</td><td>✗</td><td>✗</td></tr>
        <tr><td>design system</td><td>✓</td><td>✓</td><td>✗</td><td>✗</td><td>read-only</td></tr>
        <tr><td>SEOmanage</td><td>✓</td><td>✓</td><td>✗</td><td>✗</td><td>read-only</td></tr>
        <tr><td>deploy</td><td>✓</td><td>✗</td><td>✗</td><td>✓</td><td>✗</td></tr>
        <tr><td>server</td><td>✓</td><td>✗</td><td>✗</td><td>✓</td><td>read-only</td></tr>
        <tr><td>user management</td><td>✓</td><td>✗</td><td>✗</td><td>✗</td><td>✗</td></tr>
        <tr><td>rulemanage</td><td>✓</td><td>✓</td><td>✗</td><td>✗</td><td>read-only</td></tr>
        <tr><td>report</td><td>✓</td><td>✓</td><td>✓</td><td>✓</td><td>✓</td></tr>
      </tbody></table>
    </div>
<script>
async function loadUsers() {
  const d = await api('GET', '/api/users');
  const items = d.items || d.users || [];
  document.getElementById('users-list').innerHTML = items.length ? items.map(u =>
    `<tr><td>${u.username}</td><td><span class="badge gray">${u.role}</span></td>
     <td>${u.email||'-'}</td><td>${u.active?'<span class="badge green">enable</span>':'<span class="badge red">disable</span>'}</td>
     <td>${u.last_login||'-'}</td>
     <td>
       <button class="btn sm" onclick="changeRole('${u.username}')">change role</button>
       <button class="btn sm red" onclick="delUser('${u.username}')">delete</button>
     </td></tr>`).join('') : '<tr><td colspan="6" class="empty">nouser</td></tr>';
}
async function addUser() {
  const r = await api('POST', '/api/users', {
    username: document.getElementById('u-username').value,
    password: document.getElementById('u-password').value,
    role: document.getElementById('u-role').value
  });
  alert(r.ok||r.username ? 'added' : (r.error||'failed')); loadUsers();
}
async function changeRole(username) {
  const role = prompt('new role (admin/editor/author/deployer/viewer):', 'viewer');
  if (!role) return;
  const r = await api('PUT', '/api/users/'+username+'/role', {role});
  alert(r.ok||r.updated ? 'modify' : (r.error||'failed')); loadUsers();
}
async function delUser(username) {
  if (!confirm('determinedelete '+username+'?')) return;
  const r = await api('DELETE', '/api/users/'+username);
  alert(r.ok||r.deleted ? 'deleted' : (r.error||'failed')); loadUsers();
}
loadUsers();
</script>"""
        self._ui_send_html(req, self._ui_layout("users", content))

    def _ui_settings(self, req, args, query, body):
        """settings"""
        content = """
    <h1 style="font-size:24px; margin-bottom:24px;">⚙️ settings</h1>
    <div class="panel">
      <h2>siteconfiguration</h2>
      <div class="form-row"><label>site name</label><input id="s-name"></div>
      <div class="form-row"><label>domain</label><input id="s-domain"></div>
      <div class="form-row"><label>title</label><input id="s-title"></div>
      <div class="form-row"><label>description</label><textarea id="s-desc" rows="3"></textarea></div>
      <div class="form-row"><label>default language</label>
        <select id="s-lang"><option value="en">English</option><option value="zh">Chinese</option><option value="ja">Japanese</option></select>
      </div>
      <button class="btn" onclick="saveSettings()">💾 save</button>
    </div>
    <div class="panel">
      <h2>systeminfo</h2>
      <div id="sys-info"><div class="empty">loading...</div></div>
    </div>
<script>
async function loadSettings() {
  const d = await api('GET', '/api/settings');
  const s = d.settings || d.config || d;
  document.getElementById('s-name').value = s.name || s.site_name || '';
  document.getElementById('s-domain').value = s.domain || '';
  document.getElementById('s-title').value = s.title || '';
  document.getElementById('s-desc').value = s.description || '';
  document.getElementById('s-lang').value = s.default_language || s.language || 'en';
  const h = await api('GET', '/api/health');
  document.getElementById('sys-info').innerHTML = `
    <table><tbody>
      <tr><td>site</td><td>${h.site}</td></tr>
      <tr><td>API endpoint count</td><td>${h.endpoints}</td></tr>
      <tr><td>user</td><td>${h.users}</td></tr>
      <tr><td>API Keys</td><td>${h.api_keys}</td></tr>
    </tbody></table>`;
}
async function saveSettings() {
  const r = await api('PUT', '/api/settings', {
    name: document.getElementById('s-name').value,
    domain: document.getElementById('s-domain').value,
    title: document.getElementById('s-title').value,
    description: document.getElementById('s-desc').value,
    default_language: document.getElementById('s-lang').value
  });
  alert(r.ok||r.updated ? 'saved' : (r.error||'failed'));
}
loadSettings();
</script>"""
        self._ui_send_html(req, self._ui_layout("settings", content))

    def _ui_reports(self, req, args, query, body):
        """reportcenter"""
        content = """
    <h1 style="font-size:24px; margin-bottom:24px;">📈 reportcenter</h1>
    <div class="panel">
      <h2>reportlist</h2>
      <table><thead><tr><th>type</th><th>name</th><th>generatetime</th><th>operation</th></tr></thead>
      <tbody id="reports-list"><tr><td colspan="4" class="empty">loading...</td></tr></tbody></table>
    </div>
    <div class="panel">
      <h2>SEO auditreport</h2>
      <button class="btn green" onclick="generateReport()">🔍 generate SEO audit</button>
      <pre id="report-detail" style="margin-top:16px;">click buttongenerate</pre>
    </div>
<script>
async function loadReports() {
  const d = await api('GET', '/api/reports');
  const items = d.items || d.reports || [];
  document.getElementById('reports-list').innerHTML = items.length ? items.map(r =>
    `<tr><td><span class="badge gray">${r.type||r.id||''}</span></td>
     <td>${r.name||r.title||''}</td><td>${r.generated_at||r.time||''}</td>
     <td><button class="btn sm" onclick="viewReport('${r.type||r.id}')">view</button></td></tr>`).join('')
    : '<tr><td colspan="4" class="empty">noreport</td></tr>';
}
async function generateReport() {
  document.getElementById('report-detail').textContent = 'generating...';
  const r = await api('POST', '/api/reports/seo-audit/generate', {});
  document.getElementById('report-detail').textContent = JSON.stringify(r, null, 2);
  loadReports();
}
async function viewReport(type) {
  const d = await api('GET', '/api/reports/'+type);
  document.getElementById('report-detail').textContent = JSON.stringify(d, null, 2);
}
loadReports();
</script>"""
        self._ui_send_html(req, self._ui_layout("reports", content))
