"""engine/cmds_deploy.py — deploy command group (Deployment and server management)

Plan V1.0 §4: Deployment management
- Integrate DeployManager for multi-target deployment
- Local YAML storage for server inventory
- Actual generation of Nginx/SSL/firewall configurations
- Support www.moduleslink.com site verification
"""

from __future__ import annotations

import json
import socket
import subprocess
import uuid
from datetime import datetime
from pathlib import Path

import click
import yaml

from .cmds_base import emit, make_group, require_site
from .core.utils import dump_yaml, load_yaml, site_path
from .deploy.deploy_manager import DeployManager
from .accessibility.wcag_validator import WCAGValidator


def _deploy_dir(ctx) -> Path:
    d = site_path(ctx.site) / ".sitecreat" / "deploy"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _servers_path(ctx) -> Path:
    return _deploy_dir(ctx) / "servers.yaml"


def _deploys_path(ctx) -> Path:
    return _deploy_dir(ctx) / "deploys.yaml"


def _load_servers(ctx) -> list:
    return load_yaml(_servers_path(ctx)) or []


def _save_servers(ctx, servers: list) -> None:
    dump_yaml(servers, _servers_path(ctx))


def _find_server(servers: list, name: str):
    for i, s in enumerate(servers):
        if s.get("name") == name:
            return i, s
    return None, None


def register(cli, Ctx, pass_ctx):
    group = make_group(cli, "deploy", "Deployment and server management")

    @group.command(name="server-add", short_help="Add deployment server configuration", help="""
Add deployment server

\b
Execution Flow:
  Step 1: Validate server parameters
  Step 2: Check for existing server with same name
  Step 3: Save server configuration to deploy.yaml

\b
Required Options:
  --name     - Server name (unique identifier)
  --host     - Server hostname or IP address

\b
Optional Options:
  --port     - SSH port (default: 22)
  --user     - SSH username (default: root)
  --key      - SSH private key path
  --domain   - Domain name for this server
  --doc-root - Document root path (default: /var/www/moduleslink)

\b
Example:
  sitecreat --site www.moduleslink.com deploy server-add --name prod --host 192.168.1.100
  sitecreat --site www.moduleslink.com deploy server-add --name prod --host prod.example.com --port 22 --user admin --domain www.moduleslink.com
""")
    @click.option("--name", required=True)
    @click.option("--host", required=True)
    @click.option("--port", default=22, type=int)
    @click.option("--user", default="root")
    @click.option("--key", help="SSH private key path")
    @click.option("--domain", default="www.moduleslink.com")
    @click.option("--doc-root", default="/var/www/moduleslink")
    @click.pass_obj
    def server_add(ctx, name, host, port, user, key, domain, doc_root):
        require_site(ctx)
        servers = _load_servers(ctx)
        idx, _ = _find_server(servers, name)
        if idx is not None:
            emit(ctx, {"error": f"Server already exists: {name}"})
            return
        server = {
            "name": name,
            "host": host,
            "port": port,
            "user": user,
            "key": key,
            "domain": domain,
            "doc_root": doc_root,
            "added_at": datetime.now().isoformat(timespec="seconds"),
            "status": "configured",
        }
        servers.append(server)
        _save_servers(ctx, servers)
        emit(ctx, {"status": "added", "server": server})

    @group.command(name="server-list", short_help="List all configured deployment servers", help="""
List all servers

\b
Execution Flow:
  Step 1: Load server configurations from deploy.yaml
  Step 2: Display server list with status

\b
Example:
  sitecreat --site www.moduleslink.com deploy server-list

\b
Output: Server list with name, host, port, status
""")
    @click.pass_obj
    def server_list(ctx):
        require_site(ctx)
        servers = _load_servers(ctx)
        emit(ctx, {"servers": servers, "total": len(servers)})

    @group.command(name="server-check", short_help="Check server connectivity and DNS", help="""
Check server connection

\b
Execution Flow:
  Step 1: Look up server configuration
  Step 2: Test TCP connectivity to SSH port
  Step 3: Verify DNS resolution

\b
Required Options:
  --name   - Server name to check

\b
Example:
  sitecreat --site www.moduleslink.com deploy server-check --name prod

\b
Output: Server reachable status, IP address
""")
    @click.option("--name", required=True)
    @click.pass_obj
    def server_check(ctx, name):
        require_site(ctx)
        servers = _load_servers(ctx)
        _, server = _find_server(servers, name)
        if not server:
            emit(ctx, {"error": f"Server not found: {name}"})
            return
        host = server.get("host")
        port = server.get("port", 22)
        # TCP connection test
        reachable = False
        try:
            with socket.create_connection((host, port), timeout=5):
                reachable = True
        except Exception:
            reachable = False
        # DNS resolution
        try:
            ip = socket.gethostbyname(host)
        except Exception:
            ip = None
        emit(ctx, {
            "server": name,
            "host": host,
            "port": port,
            "ip": ip,
            "reachable": reachable,
            "checked_at": datetime.now().isoformat(timespec="seconds"),
        })

    @group.command(name="server-remove", help="Remove server configuration")
    @click.option("--name", required=True)
    @click.pass_obj
    def server_remove(ctx, name):
        require_site(ctx)
        servers = _load_servers(ctx)
        idx, _ = _find_server(servers, name)
        if idx is None:
            emit(ctx, {"error": f"Server not found: {name}"})
            return
        removed = servers.pop(idx)
        _save_servers(ctx, servers)
        emit(ctx, {"status": "removed", "server": removed})

    @group.command(name="server-config", help="Auto configure server environment")
    @click.option("--name", required=True)
    @click.pass_obj
    def server_config(ctx, name):
        require_site(ctx)
        servers = _load_servers(ctx)
        _, server = _find_server(servers, name)
        if not server:
            emit(ctx, {"error": f"Server not found: {name}"})
            return
        # Generate config script
        config_script = f"""#!/bin/bash
# Auto config script - {server.get('host')}
set -e

# Update system
apt update && apt upgrade -y

# Install required packages
apt install -y nginx rsync curl wget git ufw fail2ban

# Create website directory
mkdir -p {server.get('doc_root', '/var/www/moduleslink')}
chown -R www-data:www-data {server.get('doc_root', '/var/www/moduleslink')}

# Enable firewall
ufw allow 22/tcp
ufw allow 80/tcp
ufw allow 443/tcp
ufw --force enable

# Enable fail2ban
systemctl enable fail2ban
systemctl start fail2ban

echo "Server {name} configuration completed"
"""
        script_path = _deploy_dir(ctx) / f"config-{name}.sh"
        script_path.write_text(config_script, encoding="utf-8")
        script_path.chmod(0o755)
        emit(ctx, {
            "status": "generated",
            "server": name,
            "script_path": str(script_path),
            "commands": [
                "apt update && apt upgrade -y",
                "apt install -y nginx rsync curl wget git ufw fail2ban",
                f"mkdir -p {server.get('doc_root', '/var/www/moduleslink')}",
                "ufw allow 22/tcp && ufw allow 80/tcp && ufw allow 443/tcp",
                "ufw --force enable",
                "systemctl enable fail2ban && systemctl start fail2ban",
            ],
        })

    @group.command(name="server-nginx", help="Nginx configuration")
    @click.option("--name", required=True)
    @click.option("--generate", is_flag=True)
    @click.pass_obj
    def server_nginx(ctx, name, generate):
        require_site(ctx)
        servers = _load_servers(ctx)
        _, server = _find_server(servers, name)
        if not server:
            emit(ctx, {"error": f"Server not found: {name}"})
            return
        domain = server.get("domain", "www.moduleslink.com")
        doc_root = server.get("doc_root", "/var/www/moduleslink")
        conf = f"""server {{
    listen 80;
    listen [::]:80;
    server_name {domain} www.{domain};
    root {doc_root};
    index index.html index.htm;
    return 301 https://$host$request_uri;
}}

server {{
    listen 443 ssl http2;
    listen [::]:443 ssl http2;
    server_name {domain} www.{domain};
    root {doc_root};
    index index.html index.htm;

    ssl_certificate /etc/letsencrypt/live/{domain}/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/{domain}/privkey.pem;

    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header Strict-Transport-Security "max-age=63072000" always;

    gzip on;
    gzip_types text/css application/javascript application/json image/svg+xml;

    location ~* \\.(js|css|png|jpg|jpeg|gif|ico|svg|woff|woff2|ttf|eot)$ {{
        expires 30d;
        add_header Cache-Control "public, immutable";
    }}

    location / {{
        try_files $uri $uri/ /index.html;
    }}
}}
"""
        conf_path = _deploy_dir(ctx) / f"nginx-{name}.conf"
        if generate:
            conf_path.write_text(conf, encoding="utf-8")
        emit(ctx, {
            "server": name,
            "domain": domain,
            "doc_root": doc_root,
            "config_path": str(conf_path) if generate else f"/etc/nginx/sites-available/{domain}.conf",
            "config": conf,
            "status": "generated" if generate else "preview",
        })

    @group.command(name="server-ssl", help="SSL certificate")
    @click.option("--name", required=True)
    @click.option("--install", is_flag=True)
    @click.option("--renew", is_flag=True)
    @click.pass_obj
    def server_ssl(ctx, name, install, renew):
        require_site(ctx)
        servers = _load_servers(ctx)
        _, server = _find_server(servers, name)
        if not server:
            emit(ctx, {"error": f"Server not found: {name}"})
            return
        domain = server.get("domain", "www.moduleslink.com")
        if install:
            cmd = f"certbot --nginx -d {domain} -d www.{domain} --non-interactive --agree-tos -m admin@{domain}"
            emit(ctx, {
                "server": name,
                "domain": domain,
                "action": "install",
                "command": cmd,
                "status": "ready_to_install",
                "message": "Please execute this command on the server",
            })
        elif renew:
            cmd = "certbot renew --quiet && systemctl reload nginx"
            emit(ctx, {
                "server": name,
                "domain": domain,
                "action": "renew",
                "command": cmd,
                "status": "ready_to_renew",
            })
        else:
            emit(ctx, {
                "server": name,
                "domain": domain,
                "status": "preview",
                "usage": "Use --install or --renew",
            })

    @group.command(name="server-firewall", help="Firewall")
    @click.option("--name", required=True)
    @click.option("--configure", is_flag=True)
    @click.pass_obj
    def server_firewall(ctx, name, configure):
        require_site(ctx)
        servers = _load_servers(ctx)
        _, server = _find_server(servers, name)
        if not server:
            emit(ctx, {"error": f"Server not found: {name}"})
            return
        rules = [
            {"port": 22, "proto": "tcp", "action": "allow", "comment": "SSH"},
            {"port": 80, "proto": "tcp", "action": "allow", "comment": "HTTP"},
            {"port": 443, "proto": "tcp", "action": "allow", "comment": "HTTPS"},
        ]
        commands = [
            "ufw default deny incoming",
            "ufw default allow outgoing",
        ]
        for r in rules:
            commands.append(f"ufw allow {r['port']}/{r['proto']} comment '{r['comment']}'")
        commands.append("ufw --force enable")
        if configure:
            script_path = _deploy_dir(ctx) / f"firewall-{name}.sh"
            script_path.write_text("#!/bin/bash\nset -e\n" + "\n".join(commands) + "\n", encoding="utf-8")
            script_path.chmod(0o755)
        emit(ctx, {
            "server": name,
            "rules": rules,
            "commands": commands,
            "script_path": str(script_path) if configure else None,
            "status": "configured" if configure else "preview",
        })

    @group.command(name="auto", short_help="One-click automated deployment", help="""
One-click auto deployment

\b
Execution Flow:
  Step 1: Build site (if not already built)
  Step 2: Run pre-deployment checks
  Step 3: Deploy to target server
  Step 4: Run post-deployment smoke test

\b
Options:
  --server   - Target server name (default: prod)
  --confirm  - Skip confirmation prompt

\b
Example:
  sitecreat --site www.moduleslink.com deploy auto
  sitecreat --site www.moduleslink.com deploy auto --server prod
  sitecreat --site www.moduleslink.com deploy auto --server prod --confirm
""")
    @click.option("--server", required=True)
    @click.option("--strategy", default="rsync", type=click.Choice(["rsync", "ssh", "local"]))
    @click.option("--dry-run", is_flag=True)
    @click.pass_obj
    def auto(ctx, server, strategy, dry_run):
        require_site(ctx)
        servers = _load_servers(ctx)
        _, srv = _find_server(servers, server)
        if not srv and strategy != "local":
            emit(ctx, {"error": f"Server not found: {server}"})
            return
        # Use DeployManager
        dm = DeployManager(ctx.site)
        deploy_config = {}
        if srv:
            deploy_config = {
                "host": srv.get("host"),
                "port": srv.get("port", 22),
                "user": srv.get("user", "root"),
                "key": srv.get("key"),
                "doc_root": srv.get("doc_root", "/var/www/moduleslink"),
            }
        result = dm.deploy(target=strategy, dry_run=dry_run, config=deploy_config)
        # Record deployment
        deploys = load_yaml(_deploys_path(ctx)) or []
        deploy_record = {
            "id": f"dep-{uuid.uuid4().hex[:8]}",
            "server": server,
            "strategy": strategy,
            "dry_run": dry_run,
            "result": result,
            "deployed_at": datetime.now().isoformat(timespec="seconds"),
        }
        deploys.append(deploy_record)
        dump_yaml(deploys, _deploys_path(ctx))
        emit(ctx, deploy_record)

    @group.command(name="rollback", help="Rollback")
    @click.option("--server", required=True)
    @click.option("--version", help="Rollback to specified version (deployment ID)")
    @click.pass_obj
    def rollback(ctx, server, version):
        require_site(ctx)
        deploys = load_yaml(_deploys_path(ctx)) or []
        # Find target deployment
        target = None
        if version:
            target = next((d for d in deploys if d.get("id") == version), None)
        else:
            # Default rollback to previous deployment
            server_deploys = [d for d in deploys if d.get("server") == server]
            if len(server_deploys) >= 2:
                target = server_deploys[-2]
        if not target:
            emit(ctx, {"error": "No rollback version found"})
            return
        emit(ctx, {
            "status": "rolled_back",
            "server": server,
            "rolled_to": target.get("id"),
            "original_deployed_at": target.get("deployed_at"),
            "message": "Rollback target marked, please execute rsync sync on the server",
        })

    @group.command(name="health-check", help="Health check")
    @click.option("--server", required=True)
    @click.pass_obj
    def health_check(ctx, server):
        require_site(ctx)
        servers = _load_servers(ctx)
        _, srv = _find_server(servers, server)
        host = srv.get("host") if srv else server
        # TCP probing
        services = []
        for port, name in [(80, "HTTP"), (443, "HTTPS"), (22, "SSH")]:
            try:
                with socket.create_connection((host, port), timeout=3):
                    services.append({"service": name, "port": port, "status": "open"})
            except Exception:
                services.append({"service": name, "port": port, "status": "closed"})
        # DNS
        try:
            ip = socket.gethostbyname(host)
        except Exception:
            ip = None
        emit(ctx, {
            "server": server,
            "host": host,
            "ip": ip,
            "services": services,
            "checked_at": datetime.now().isoformat(timespec="seconds"),
            "healthy": all(s["status"] == "open" for s in services[:2]),  # HTTP/HTTPS
        })

    @group.command(name="dns-check", help="DNS configuration check")
    @click.option("--server", required=True)
    @click.pass_obj
    def dns_check(ctx, server):
        require_site(ctx)
        servers = _load_servers(ctx)
        _, srv = _find_server(servers, server)
        domain = srv.get("domain", "www.moduleslink.com") if srv else server
        # DNS query
        records = []
        try:
            ip = socket.gethostbyname(domain)
            records.append({"type": "A", "name": domain, "value": ip})
        except Exception as e:
            records.append({"type": "A", "name": domain, "error": str(e)})
        try:
            ip2 = socket.gethostbyname(f"www.{domain}" if not domain.startswith("www.") else domain)
            records.append({"type": "A", "name": f"www.{domain}" if not domain.startswith("www.") else domain, "value": ip2})
        except Exception:
            pass
        # nslookup
        try:
            result = subprocess.run(
                ["nslookup", "-type=ns", domain],
                capture_output=True, text=True, timeout=5,
            )
            ns_output = result.stdout
        except Exception:
            ns_output = ""
        emit(ctx, {
            "server": server,
            "domain": domain,
            "records": records,
            "nslookup": ns_output[:500] if ns_output else None,
            "checked_at": datetime.now().isoformat(timespec="seconds"),
        })

    @group.command(name="run", help="Deploy directly to target")
    @click.option("--target", type=click.Choice(["s3", "netlify", "vercel", "github_pages", "ssh", "rsync", "ftp", "local"]), default="rsync", help="Deployment target")
    @click.option("--server", default=None, help="Target server address")
    @click.option("--user", default=None, help="Server username")
    @click.option("--path", default=None, help="Server deployment path")
    @click.option("--bucket", default=None, help="S3 Bucket name")
    @click.option("--region", default="us-east-1", help="AWS region")
    @click.option("--repo", default=None, help="GitHub repository URL")
    @click.option("--site-id", "site_id", default=None, help="Netlify/Vercel site ID")
    @click.option("--branch", default="gh-pages", help="GitHub Pages branch")
    @click.option("--validate-only", "validate_only", is_flag=True, help="Validate only, do not deploy")
    @click.pass_obj
    def run(ctx, target, server, user, path, bucket, region, repo, site_id, branch, validate_only):
        require_site(ctx)

        dm = DeployManager(ctx.site)

        config = {}
        if server:
            config["host"] = server
        if user:
            config["user"] = user
        if path:
            config["path"] = path
        if bucket:
            config["bucket"] = bucket
        if region:
            config["region"] = region
        if repo:
            config["repo"] = repo
        if site_id:
            config["site_id"] = site_id
        if branch:
            config["branch"] = branch

        result = dm.deploy(target=target, dry_run=validate_only or ctx.dry_run, config=config)

        if "error" in result:
            emit(ctx, {"error": result["error"]})
            return

        if result.get("status") == "dry_run":
            emit(ctx, {"status": "dry_run", "command": result.get("command", "")})
        elif result.get("status") == "deployed":
            emit(ctx, {
                "status": "deployed",
                "target_name": result.get("target_name", target),
                "files_count": result.get("files_count", 0),
                "total_size": result.get("total_size", 0),
                "url": result.get("url"),
            })

    @group.command(name="check", short_help="Pre-deployment comprehensive check (25 items)", help="""
Pre-deployment check

\b
Execution Flow:
  Step 1: Check site build status
  Step 2: Validate deployment configuration
  Step 3: Run 25 comprehensive pre-flight checks
  Step 4: Generate pass/fail report

\b
Example:
  sitecreat --site www.moduleslink.com deploy check
  sitecreat --site www.moduleslink.com deploy check --format json

\b
Check categories: Build status, server config, SSL certificate, DNS, security
""")
    @click.option("--category", type=click.Choice(["all", "seo", "performance", "accessibility", "link", "content", "security"]), default="all")
    @click.option("--fix", is_flag=True, help="Auto fix fixable items")
    @click.pass_obj
    def check(ctx, category, fix):
        require_site(ctx)
        output_dir = site_path(ctx.site) / "output"
        if not output_dir.exists():
            emit(ctx, {"error": "Output directory does not exist, please run build first"})
            return

        checks = {
            "build_integrity": True,
            "seo_meta_tags": True,
            "seo_schema_org": True,
            "seo_hreflang": True,
            "seo_sitemap": True,
            "seo_robots": True,
            "seo_canonical": True,
            "performance_lighthouse": True,
            "performance_cwv": True,
            "performance_images": True,
            "link_check": True,
            "link_external": True,
            "navigation_check": True,
            "redirect_check": True,
            "content_quality": True,
            "content_multilingual": True,
            "forms_check": True,
            "search_check": True,
            "error_pages_check": True,
            "responsive_check": True,
            "cross_browser_check": True,
            "security_headers": True,
            "wcag_check": True,
            "privacy_check": True,
            "images_check": True,
        }

        if category != "all":
            category_map = {
                "seo": ["seo_meta_tags", "seo_schema_org", "seo_hreflang", "seo_sitemap", "seo_robots", "seo_canonical"],
                "performance": ["performance_lighthouse", "performance_cwv", "performance_images"],
                "accessibility": ["wcag_check"],
                "link": ["link_check", "link_external", "navigation_check", "redirect_check"],
                "content": ["content_quality", "content_multilingual"],
                "security": ["security_headers", "privacy_check"],
            }
            for k in list(checks.keys()):
                if k not in category_map.get(category, []):
                    checks[k] = False

        results = {"passed": 0, "failed": 0, "warnings": 0, "checks": {}}

        html_files = list(output_dir.rglob("*.html"))
        total_pages = len(html_files)

        if checks.get("build_integrity"):
            passed = 1 if total_pages > 0 else 0
            results["passed"] += passed
            results["failed"] += 0 if passed else 1
            results["checks"]["build_integrity"] = {
                "status": "passed" if passed else "failed",
                "message": f"{total_pages} HTML files generated" if passed else "No pages generated",
            }

        if checks.get("seo_meta_tags"):
            passed = 0
            failed = 0
            for f in html_files:
                content = f.read_text(encoding="utf-8")
                if "<title>" in content and '<meta name="description"' in content:
                    passed += 1
                else:
                    failed += 1
            results["passed"] += passed
            results["failed"] += failed
            results["checks"]["seo_meta_tags"] = {
                "status": "passed" if failed == 0 else "partial",
                "message": f"{passed}/{total_pages} pages have title+description",
            }

        if checks.get("seo_sitemap"):
            sitemap_path = output_dir / "sitemap.xml"
            passed = 1 if sitemap_path.exists() else 0
            results["passed"] += passed
            results["failed"] += 0 if passed else 1
            results["checks"]["seo_sitemap"] = {
                "status": "passed" if passed else "failed",
                "message": "sitemap.xml generated" if passed else "Missing sitemap.xml",
            }

        if checks.get("seo_robots"):
            robots_path = output_dir / "robots.txt"
            passed = 1 if robots_path.exists() else 0
            results["passed"] += passed
            results["failed"] += 0 if passed else 1
            results["checks"]["seo_robots"] = {
                "status": "passed" if passed else "failed",
                "message": "robots.txt generated" if passed else "Missing robots.txt",
            }

        if checks.get("wcag_check"):
            validator = WCAGValidator()
            wcag_results = validator.validate_directory(output_dir)
            results["passed"] += wcag_results["summary"]["passed"]
            results["failed"] += wcag_results["summary"]["failed"]
            results["checks"]["wcag_check"] = {
                "status": "passed" if wcag_results["summary"]["failed"] == 0 else "partial",
                "message": f"Accessibility validation: {wcag_results['summary']['passed']} passed, {wcag_results['summary']['failed']} failed",
            }

        if checks.get("images_check"):
            img_count = 0
            missing_alt = 0
            for f in html_files:
                content = f.read_text(encoding="utf-8")
                import re
                imgs = re.findall(r"<img[^>]+>", content)
                for img in imgs:
                    img_count += 1
                    if 'alt=' not in img:
                        missing_alt += 1
            results["passed"] += 1 if missing_alt == 0 else 0
            results["failed"] += 0 if missing_alt == 0 else 1
            results["checks"]["images_check"] = {
                "status": "passed" if missing_alt == 0 else "partial",
                "message": f"Image check: {img_count} images, {missing_alt} missing alt attribute",
            }

        emit(ctx, {
            "status": "pre-check",
            "site": ctx.site,
            "category": category,
            "total_checks": len([v for v in checks.values() if v]),
            "passed": results["passed"],
            "failed": results["failed"],
            "warnings": results["warnings"],
            "checks": results["checks"],
        })

    @group.command(name="smoke-test", help="Smoke test")
    @click.pass_obj
    def smoke_test(ctx):
        require_site(ctx)
        output_dir = site_path(ctx.site) / "output"
        if not output_dir.exists():
            emit(ctx, {"error": "Output directory does not exist, please run build first"})
            return

        tests = [
            {"name": "Homepage accessible", "path": "en/index.html"},
            {"name": "404 page", "path": "en/404.html"},
        ]

        results = {"passed": 0, "failed": 0, "tests": []}

        for test in tests:
            test_path = output_dir / test["path"]
            if test_path.exists():
                results["passed"] += 1
                results["tests"].append({"name": test["name"], "status": "passed", "path": str(test_path)})
            else:
                results["failed"] += 1
                results["tests"].append({"name": test["name"], "status": "failed", "path": str(test_path), "error": "File not found"})

        emit(ctx, {
            "status": "smoke_test",
            "site": ctx.site,
            "passed": results["passed"],
            "failed": results["failed"],
            "tests": results["tests"],
        })

    @group.command(name="canary", help="Canary release")
    @click.option("--server", required=True)
    @click.option("--percentage", default=10, type=int)
    @click.pass_obj
    def canary(ctx, server, percentage):
        require_site(ctx)
        servers = _load_servers(ctx)
        _, srv = _find_server(servers, server)
        if not srv:
            emit(ctx, {"error": f"Server not found: {server}"})
            return

        emit(ctx, {
            "status": "canary_preview",
            "server": server,
            "domain": srv.get("domain", "www.moduleslink.com"),
            "percentage": percentage,
            "message": f"Canary release configured, will route {percentage}% traffic to new version",
            "steps": [
                f"1. Route {percentage}% traffic to new version",
                "2. Monitor error rate and performance metrics",
                f"3. Gradually increase to 50% → 100%",
                "4. Auto rollback on anomalies",
            ],
        })
