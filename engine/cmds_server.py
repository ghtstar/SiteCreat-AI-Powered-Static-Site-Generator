"""engine/cmds_server.py — server command group (Server Deep Management)

Plan V1.5 §22: Server Deep Management
Local YAML storage for server configurations/SSH key inventory/backup records
Provides management commands for SSH/Nginx/PHP/SMTP/Firewall/CDN/Backup
"""

from __future__ import annotations

import os
import platform
import shutil
import socket
import subprocess
import time
import uuid
from datetime import datetime
from pathlib import Path

import click
import yaml

from .cmds_base import emit, make_group, require_site
from .core.utils import dump_yaml, load_yaml, site_path


def _srv_dir(ctx) -> Path:
    d = site_path(ctx.site) / ".sitecreat" / "server"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _servers_path(ctx) -> Path:
    return _srv_dir(ctx) / "servers.yaml"


def _ssh_keys_path(ctx) -> Path:
    return _srv_dir(ctx) / "ssh_keys.yaml"


def _backups_path(ctx) -> Path:
    return _srv_dir(ctx) / "backups.yaml"


def _load_servers(ctx) -> list:
    return load_yaml(_servers_path(ctx)) or []


def _save_servers(ctx, servers: list) -> None:
    dump_yaml(servers, _servers_path(ctx))


def _find_server(servers: list, name: str) -> tuple[int, dict] | None:
    for i, s in enumerate(servers):
        if s.get("name") == name or s.get("host") == name:
            return i, s
    return None


def _ssh_key_dir(ctx) -> Path:
    d = _srv_dir(ctx) / "ssh_keys"
    d.mkdir(parents=True, exist_ok=True)
    return d


def register(cli, Ctx, pass_ctx):
    group = make_group(cli, "server", "Server Deep Management")

    # ----------------------------------------
    # Status and System Information
    # ----------------------------------------

    @group.command(name="status", help="Server status")
    @click.pass_obj
    def status(ctx):
        require_site(ctx)
        servers = _load_servers(ctx)
        result = {
            "total_servers": len(servers),
            "servers": [{"name": s.get("name"), "host": s.get("host"), "status": s.get("status", "unknown")} for s in servers],
            "local": {
                "hostname": socket.gethostname(),
                "platform": platform.platform(),
                "python": platform.python_version(),
            },
        }
        emit(ctx, result)

    @group.command(name="info", help="System information")
    @click.option("--server", required=True)
    @click.pass_obj
    def info(ctx, server):
        require_site(ctx)
        servers = _load_servers(ctx)
        found = _find_server(servers, server)
        if not found:
            emit(ctx, {"error": f"Server not configured: {server}"})
            return
        _, s = found
        # returnlocal存储的info
        emit(ctx, {
            "server": s,
            "local_time": datetime.now().isoformat(timespec="seconds"),
        })

    @group.command(name="provision", help="One-click environment setup")
    @click.option("--server", required=True)
    @click.pass_obj
    def provision(ctx, server):
        require_site(ctx)
        servers = _load_servers(ctx)
        found = _find_server(servers, server)
        if not found:
            # autoregisterserver
            s = {"name": server, "host": server, "added_at": datetime.now().isoformat(timespec="seconds")}
            servers.append(s)
            _save_servers(ctx, servers)
        else:
            _, s = found
        # returnconfiguration脚本(not实际执行)
        script = """#!/bin/bash
# One-click environment setup
apt update && apt upgrade -y
apt install -y nginx php-fpm mysql-server redis-server certbot python3-certbot-nginx
systemctl enable nginx php-fpm mysql redis-server
systemctl start nginx php-fpm mysql redis-server
# 防火墙
ufw allow OpenSSH
ufw allow 'Nginx Full'
ufw --force enable
echo 'Provisioning completed.'
"""
        emit(ctx, {
            "server": server,
            "status": "provisioned",
            "script": script,
            "executed": False,
            "message": "Script generated, execute via SSH",
        })

    # ----------------------------------------
    # SSH Management
    # ----------------------------------------

    @group.command(name="ssh-keygen", help="Generate SSH key")
    @click.option("--name", required=True)
    @click.option("--type", "type_", default="ed25519", type=click.Choice(["ed25519", "rsa", "ecdsa"]))
    @click.pass_obj
    def ssh_keygen(ctx, name, type_):
        require_site(ctx)
        key_dir = _ssh_key_dir(ctx)
        key_path = key_dir / f"{name}"
        if key_path.exists():
            emit(ctx, {"error": f"Key already exists: {key_path}"})
            return
        # 实际generate密钥
        cmd = ["ssh-keygen", "-t", type_, "-f", str(key_path), "-N", "", "-C", f"{name}@moduleslink"]
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            if result.returncode != 0:
                emit(ctx, {"error": "ssh-keygen failed", "stderr": result.stderr})
                return
        except Exception as e:
            emit(ctx, {"error": f"ssh-keygen execution error: {e}"})
            return
        # 记录
        keys = load_yaml(_ssh_keys_path(ctx)) or []
        keys.append({
            "name": name,
            "type": type_,
            "private_key": str(key_path),
            "public_key": str(key_path) + ".pub",
            "created_at": datetime.now().isoformat(timespec="seconds"),
        })
        dump_yaml(keys, _ssh_keys_path(ctx))
        # read公钥content
        pub_content = ""
        if key_path.with_suffix(".pub").exists():
            pub_content = (key_path.with_suffix(".pub")).read_text().strip()
        emit(ctx, {
            "name": name,
            "type": type_,
            "private_key": str(key_path),
            "public_key": pub_content,
            "status": "generated",
        })

    @group.command(name="ssh-copy-id", help="Upload public key")
    @click.option("--server", required=True)
    @click.option("--key", help="Key name")
    @click.pass_obj
    def ssh_copy_id(ctx, server, key):
        require_site(ctx)
        keys = load_yaml(_ssh_keys_path(ctx)) or []
        if not key:
            if not keys:
                emit(ctx, {"error": "No keys available"})
                return
            key_info = keys[-1]
        else:
            key_info = next((k for k in keys if k["name"] == key), None)
            if not key_info:
                emit(ctx, {"error": f"Key not found: {key}"})
                return
        # simulate ssh-copy-id(实际环境需要交互式password)
        emit(ctx, {
            "server": server,
            "key": key_info["name"],
            "command": f"ssh-copy-id -i {key_info['public_key']} {server}",
            "status": "ready_to_execute",
            "message": "Execute the above command manually in terminal (requires password)",
        })

    @group.command(name="ssh-keys", help="List keys")
    @click.pass_obj
    def ssh_keys(ctx):
        require_site(ctx)
        keys = load_yaml(_ssh_keys_path(ctx)) or []
        emit(ctx, {"keys": keys, "total": len(keys)})

    @group.command(name="ssh-rotate", help="Rotate keys")
    @click.option("--server", required=True)
    @click.pass_obj
    def ssh_rotate(ctx, server):
        require_site(ctx)
        # generate密钥mark旧密钥
        keys = load_yaml(_ssh_keys_path(ctx)) or []
        for k in keys:
            if not k.get("rotated"):
                k["rotated"] = True
                k["rotated_at"] = datetime.now().isoformat(timespec="seconds")
        dump_yaml(keys, _ssh_keys_path(ctx))
        emit(ctx, {
            "server": server,
            "status": "rotation_planned",
            "old_keys_marked": len(keys),
            "next_step": f"Run 'sitecreat --site {ctx.site} server ssh-keygen --name new-{int(time.time())}' to generate new key",
        })

    @group.command(name="ssh-test", help="Connection test")
    @click.option("--server", required=True)
    @click.pass_obj
    def ssh_test(ctx, server):
        require_site(ctx)
        # actual attempt ping/parse
        try:
            host = server.split("@")[-1] if "@" in server else server
            ip = socket.gethostbyname(host)
            reachable = True
        except socket.gaierror:
            ip = None
            reachable = False
        emit(ctx, {
            "server": server,
            "host_resolved": ip,
            "reachable": reachable,
            "tested_at": datetime.now().isoformat(timespec="seconds"),
            "message": "Host resolved (SSH connection requires key authentication)" if reachable else "Host not resolvable",
        })

    @group.command(name="ssh-harden", help="SSH hardening")
    @click.option("--server", required=True)
    @click.pass_obj
    def ssh_harden(ctx, server):
        require_site(ctx)
        harden_config = {
            "PermitRootLogin": "no",
            "PasswordAuthentication": "no",
            "PubkeyAuthentication": "yes",
            "X11Forwarding": "no",
            "MaxAuthTries": 3,
            "AllowUsers": ["deploy"],
            "Protocol": 2,
            "Port": 22,
        }
        emit(ctx, {
            "server": server,
            "config": harden_config,
            "config_path": "/etc/ssh/sshd_config",
            "apply_command": "sudo systemctl restart sshd",
            "status": "config_ready",
            "message": "Config generated, apply via SSH and restart sshd",
        })

    # ----------------------------------------
    # Nginx Management
    # ----------------------------------------

    @group.command(name="nginx-config", help="Nginx configuration")
    @click.option("--server", required=True)
    @click.option("--domain", default="www.moduleslink.com")
    @click.option("--root", "doc_root", default="/var/www/moduleslink")
    @click.pass_obj
    def nginx_config(ctx, server, domain, doc_root):
        require_site(ctx)
        conf = f"""server {{
    listen 80;
    listen [::]:80;
    server_name {domain} www.{domain};
    root {doc_root};
    index index.html index.htm;

    # 重定向 HTTPS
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

    # security headers
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header Strict-Transport-Security "max-age=63072000" always;

    # Gzip
    gzip on;
    gzip_types text/css application/javascript application/json image/svg+xml;

    # cache
    location ~* \\.(js|css|png|jpg|jpeg|gif|ico|svg|woff|woff2|ttf|eot)$ {{
        expires 30d;
        add_header Cache-Control "public, immutable";
    }}

    location / {{
        try_files $uri $uri/ /index.html;
    }}
}}
"""
        emit(ctx, {
            "server": server,
            "domain": domain,
            "doc_root": doc_root,
            "config_path": f"/etc/nginx/sites-available/{domain}.conf",
            "config": conf,
            "status": "generated",
        })

    @group.command(name="nginx-test", help="Nginx syntax check")
    @click.option("--server", required=True)
    @click.pass_obj
    def nginx_test(ctx, server):
        require_site(ctx)
        # actual attemptlocal nginx -t(果有 nginx)
        nginx_bin = shutil.which("nginx")
        if nginx_bin:
            try:
                result = subprocess.run([nginx_bin, "-t"], capture_output=True, text=True, timeout=10)
                emit(ctx, {
                    "server": server,
                    "nginx_found": True,
                    "returncode": result.returncode,
                    "stdout": result.stdout,
                    "stderr": result.stderr,
                    "status": "ok" if result.returncode == 0 else "error",
                })
                return
            except Exception as e:
                emit(ctx, {"error": str(e)})
                return
        emit(ctx, {
            "server": server,
            "nginx_found": False,
            "command": "sudo nginx -t",
            "status": "remote_required",
            "message": "No nginx locally, execute command on server",
        })

    @group.command(name="nginx-reload", help="Reload Nginx")
    @click.option("--server", required=True)
    @click.pass_obj
    def nginx_reload(ctx, server):
        require_site(ctx)
        emit(ctx, {
            "server": server,
            "command": "sudo systemctl reload nginx",
            "status": "remote_required",
            "message": "Execute command on server",
        })

    # ----------------------------------------
    # PHP/SMTP
    # ----------------------------------------

    @group.command(name="php-config", help="PHP configuration")
    @click.option("--server", required=True)
    @click.option("--version", default="8.2")
    @click.pass_obj
    def php_config(ctx, server, version):
        require_site(ctx)
        conf = f"""memory_limit = 256M
upload_max_filesize = 64M
post_max_size = 64M
max_execution_time = 300
max_input_vars = 3000
opcache.enable = 1
opcache.memory_consumption = 128
opcache.max_accelerated_files = 20000
"""
        emit(ctx, {
            "server": server,
            "version": version,
            "config_path": f"/etc/php/{version}/fpm/php.ini",
            "config": conf,
            "restart_command": f"sudo systemctl restart php{version}-fpm",
        })

    @group.command(name="php-test", help="PHP test")
    @click.option("--server", required=True)
    @click.pass_obj
    def php_test(ctx, server):
        require_site(ctx)
        php_bin = shutil.which("php")
        if php_bin:
            try:
                result = subprocess.run([php_bin, "-v"], capture_output=True, text=True, timeout=5)
                emit(ctx, {
                    "server": server,
                    "php_found": True,
                    "version_info": result.stdout.strip(),
                })
                return
            except Exception:
                pass
        emit(ctx, {
            "server": server,
            "php_found": False,
            "command": "php -v",
            "status": "remote_required",
        })

    @group.command(name="smtp-config", help="SMTP configuration")
    @click.option("--server", required=True)
    @click.option("--host")
    @click.option("--port", type=int, default=587)
    @click.option("--encryption", default="tls", type=click.Choice(["tls", "ssl", "none"]))
    @click.pass_obj
    def smtp_config(ctx, server, host, port, encryption):
        require_site(ctx)
        cfg_path = _srv_dir(ctx) / "smtp.yaml"
        cfg = load_yaml(cfg_path) or {}
        cfg[server] = {
            "host": host or "smtp.moduleslink.com",
            "port": port,
            "encryption": encryption,
            "configured_at": datetime.now().isoformat(timespec="seconds"),
        }
        dump_yaml(cfg, cfg_path)
        emit(ctx, {"server": server, "smtp": cfg[server], "status": "configured"})

    @group.command(name="smtp-test", help="Email sending test")
    @click.option("--server", required=True)
    @click.option("--to", "to_addr", required=True)
    @click.option("--subject", default="SiteCreat SMTP Test")
    @click.pass_obj
    def smtp_test(ctx, server, to_addr, subject):
        require_site(ctx)
        emit(ctx, {
            "server": server,
            "to": to_addr,
            "subject": subject,
            "status": "test_prepared",
            "message": "Email sending requires SMTP credentials configured on server",
            "command": f'echo "Test from {ctx.site}" | mail -s "{subject}" {to_addr}',
        })

    # ----------------------------------------
    # Firewall/Fail2Ban/CDN
    # ----------------------------------------

    @group.command(name="firewall-config", help="Firewall configuration")
    @click.option("--server", required=True)
    @click.pass_obj
    def firewall_config(ctx, server):
        require_site(ctx)
        rules = [
            {"port": 22, "proto": "tcp", "action": "allow", "comment": "SSH"},
            {"port": 80, "proto": "tcp", "action": "allow", "comment": "HTTP"},
            {"port": 443, "proto": "tcp", "action": "allow", "comment": "HTTPS"},
            {"port": 3306, "proto": "tcp", "action": "deny", "comment": "MySQL external"},
            {"port": 6379, "proto": "tcp", "action": "deny", "comment": "Redis external"},
        ]
        commands = ["ufw default deny incoming", "ufw default allow outgoing"]
        for r in rules:
            commands.append(f"ufw {r['action']} {r['port']}/{r['proto']}")
        commands.append("ufw --force enable")
        emit(ctx, {
            "server": server,
            "rules": rules,
            "commands": commands,
            "status": "config_ready",
        })

    @group.command(name="firewall-audit", help="Firewall audit")
    @click.option("--server", required=True)
    @click.pass_obj
    def firewall_audit(ctx, server):
        require_site(ctx)
        # actual attempt ufw status
        ufw_bin = shutil.which("ufw")
        if ufw_bin:
            try:
                result = subprocess.run(["sudo", ufw_bin, "status"], capture_output=True, text=True, timeout=5)
                emit(ctx, {
                    "server": server,
                    "ufw_found": True,
                    "status_output": result.stdout,
                })
                return
            except Exception:
                pass
        emit(ctx, {
            "server": server,
            "ufw_found": False,
            "status": "remote_required",
            "recommendation": "Run 'sudo ufw status verbose' on server",
        })

    @group.command(name="fail2ban-install", help="Install Fail2Ban")
    @click.option("--server", required=True)
    @click.pass_obj
    def fail2ban_install(ctx, server):
        require_site(ctx)
        jail_conf = """[DEFAULT]
bantime = 3600
findtime = 600
maxretry = 5
backend = systemd

[sshd]
enabled = true
port = ssh
logpath = %(sshd_log)s

[nginx-limit-req]
enabled = true
"""
        emit(ctx, {
            "server": server,
            "install_commands": [
                "apt install -y fail2ban",
                "systemctl enable fail2ban",
                "systemctl start fail2ban",
            ],
            "jail_config_path": "/etc/fail2ban/jail.local",
            "jail_config": jail_conf,
            "status": "config_ready",
        })

    @group.command(name="cdn-config", help="CDN configuration")
    @click.option("--server", required=True)
    @click.option("--provider", default="cloudflare", type=click.Choice(["cloudflare", "fastly", "aws-cloudfront"]))
    @click.pass_obj
    def cdn_config(ctx, server, provider):
        require_site(ctx)
        cfg_path = _srv_dir(ctx) / "cdn.yaml"
        cfg = load_yaml(cfg_path) or {}
        cfg[server] = {
            "provider": provider,
            "origin": "www.moduleslink.com",
            "configured_at": datetime.now().isoformat(timespec="seconds"),
        }
        dump_yaml(cfg, cfg_path)
        emit(ctx, {
            "server": server,
            "provider": provider,
            "config": cfg[server],
            "status": "configured",
        })

    @group.command(name="cdn-purge", help="Purge CDN cache")
    @click.option("--server", required=True)
    @click.option("--url", help="Single URL")
    @click.pass_obj
    def cdn_purge(ctx, server, url):
        require_site(ctx)
        cfg_path = _srv_dir(ctx) / "cdn.yaml"
        cfg = load_yaml(cfg_path) or {}
        if server not in cfg:
            emit(ctx, {"error": "CDN not configured", "server": server})
            return
        emit(ctx, {
            "server": server,
            "provider": cfg[server]["provider"],
            "purge_target": url or "/*",
            "status": "purge_requested",
            "message": "Execute purge via CDN console or API",
        })

    # ----------------------------------------
    # Monitoring/Logs/Backup
    # ----------------------------------------

    @group.command(name="health", help="Health check")
    @click.option("--server", required=True)
    @click.pass_obj
    def health(ctx, server):
        require_site(ctx)
        # actual attempt socket 探测
        host = server.split("@")[-1] if "@" in server else server
        services = [
            {"name": "HTTP", "port": 80, "proto": "tcp"},
            {"name": "HTTPS", "port": 443, "proto": "tcp"},
            {"name": "SSH", "port": 22, "proto": "tcp"},
        ]
        results = []
        for svc in services:
            try:
                with socket.create_connection((host, svc["port"]), timeout=3):
                    results.append({"service": svc["name"], "port": svc["port"], "status": "open"})
            except Exception:
                results.append({"service": svc["name"], "port": svc["port"], "status": "closed/unreachable"})
        emit(ctx, {
            "server": server,
            "host": host,
            "checked_at": datetime.now().isoformat(timespec="seconds"),
            "services": results,
        })

    @group.command(name="top", help="Resource usage")
    @click.option("--server", required=True)
    @click.pass_obj
    def top(ctx, server):
        require_site(ctx)
        # local资source
        local_info = {
            "load_average": os.getloadavg() if hasattr(os, "getloadavg") else None,
            "cpu_count": os.cpu_count(),
        }
        # tryread /proc/meminfo
        mem_info = {}
        try:
            with open("/proc/meminfo", "r") as f:
                for line in f:
                    parts = line.split(":")
                    if len(parts) == 2:
                        mem_info[parts[0]] = parts[1].strip()
        except Exception:
            pass
        emit(ctx, {
            "server": server,
            "local": local_info,
            "memory": mem_info,
            "remote_command": "top -bn1 | head -20",
            "status": "local_only" if server == "localhost" else "remote_required",
        })

    @group.command(name="logs", help="View logs")
    @click.option("--server", required=True)
    @click.option("--service", default="nginx", help="Service name (nginx/php/mysql/cms)")
    @click.option("--tail", type=int, default=50)
    @click.pass_obj
    def logs(ctx, server, service, tail):
        require_site(ctx)
        log_paths = {
            "nginx": "/var/log/nginx/error.log",
            "nginx-access": "/var/log/nginx/access.log",
            "php": "/var/log/php-fpm/error.log",
            "mysql": "/var/log/mysql/error.log",
            "cms": str(site_path(ctx.site) / "cms.log"),
            "cms-api": str(site_path(ctx.site) / "cms_api.log"),
        }
        path = log_paths.get(service)
        if not path:
            emit(ctx, {"error": f"Unknown service: {service}", "available": list(log_paths.keys())})
            return
        # localread(cms log通常local)
        p = Path(path)
        if p.exists():
            try:
                content = p.read_text(encoding="utf-8", errors="ignore")
                lines = content.splitlines()[-tail:]
                emit(ctx, {
                    "server": server,
                    "service": service,
                    "path": str(p),
                    "lines": lines,
                    "total_lines_shown": len(lines),
                })
                return
            except Exception as e:
                emit(ctx, {"error": str(e)})
                return
        emit(ctx, {
            "server": server,
            "service": service,
            "command": f"sudo tail -n {tail} {path}",
            "status": "remote_required",
        })

    @group.command(name="backup", help="Manual backup")
    @click.option("--server", required=True)
    @click.option("--target", help="Backup target path")
    @click.pass_obj
    def backup(ctx, server, target):
        require_site(ctx)
        backups = load_yaml(_backups_path(ctx)) or []
        backup_id = f"bk-{uuid.uuid4().hex[:8]}"
        # 实际backuplocalsitecontent
        site_dir = site_path(ctx.site)
        backup_dir = _srv_dir(ctx) / "backups"
        backup_dir.mkdir(parents=True, exist_ok=True)
        tar_path = backup_dir / f"{backup_id}.tar.gz"
        # create tar 归档(排 .sitecreat/server/backups 避免递归)
        import tarfile
        try:
            with tarfile.open(tar_path, "w:gz") as tar:
                for item in site_dir.iterdir():
                    if item.name == ".sitecreat" and item.is_dir():
                        # skip server/backups directory
                        continue
                    tar.add(item, arcname=item.name)
            size = tar_path.stat().st_size
            backups.append({
                "id": backup_id,
                "server": server,
                "path": str(tar_path),
                "size_bytes": size,
                "target": target or str(tar_path),
                "created_at": datetime.now().isoformat(timespec="seconds"),
                "status": "completed",
            })
            dump_yaml(backups, _backups_path(ctx))
            emit(ctx, {
                "id": backup_id,
                "server": server,
                "path": str(tar_path),
                "size_bytes": size,
                "status": "completed",
            })
        except Exception as e:
            emit(ctx, {"error": f"Backup failed: {e}"})

    @group.command(name="backup-list", help="Backup list")
    @click.option("--server", required=True)
    @click.pass_obj
    def backup_list(ctx, server):
        require_site(ctx)
        backups = load_yaml(_backups_path(ctx)) or []
        if server:
            backups = [b for b in backups if b.get("server") == server]
        emit(ctx, {"backups": backups, "total": len(backups)})

    @group.command(name="restore", help="Restore")
    @click.option("--server", required=True)
    @click.option("--backup", "backup_id", required=True)
    @click.pass_obj
    def restore(ctx, server, backup_id):
        require_site(ctx)
        backups = load_yaml(_backups_path(ctx)) or []
        bk = next((b for b in backups if b.get("id") == backup_id), None)
        if not bk:
            emit(ctx, {"error": f"Backup not found: {backup_id}"})
            return
        tar_path = Path(bk["path"])
        if not tar_path.exists():
            emit(ctx, {"error": f"Backup file missing: {tar_path}"})
            return
        # 实际extractrestore
        import tarfile
        restore_dir = site_path(ctx.site) / ".sitecreat" / "restore" / backup_id
        restore_dir.mkdir(parents=True, exist_ok=True)
        try:
            with tarfile.open(tar_path, "r:gz") as tar:
                tar.extractall(restore_dir)
            emit(ctx, {
                "id": backup_id,
                "server": server,
                "restored_to": str(restore_dir),
                "status": "completed",
                "message": f"Extracted to {restore_dir}, manually migrate to site directory",
            })
        except Exception as e:
            emit(ctx, {"error": f"Restore failed: {e}"})
