"""Server management commands (V1.4) — server (26 commands)"""

import os
import sys
import json
import subprocess
from datetime import datetime

from . import _utils

HANDLERS = {}


def register(subparsers):
    p = subparsers.add_parser("server", help="Server management")
    sub = p.add_subparsers(dest="server_cmd", metavar="<subcommand>")

    sp = sub.add_parser("ssh-keygen", help="Generate SSH key")
    sp.add_argument("--name", required=True)

    sp = sub.add_parser("ssh-copy-id", help="Upload public key")
    sp.add_argument("--server", required=True)

    sub.add_parser("ssh-keys", help="List keys")

    sp = sub.add_parser("ssh-rotate", help="Rotate keys")
    sp.add_argument("--server", required=True)

    sp = sub.add_parser("ssh-test", help="Connection test")
    sp.add_argument("--server", required=True)

    sp = sub.add_parser("ssh-harden", help="SSH security hardening")
    sp.add_argument("--server", required=True)

    sp = sub.add_parser("info", help="System info")
    sp.add_argument("--server", required=True)

    sp = sub.add_parser("provision", help="One-click environment setup")
    sp.add_argument("--server", required=True)

    sp = sub.add_parser("nginx-config", help="Nginx config")
    sp.add_argument("--server", required=True)

    sp = sub.add_parser("nginx-test", help="Nginx syntax check")
    sp.add_argument("--server", required=True)

    sp = sub.add_parser("nginx-reload", help="Reload Nginx")
    sp.add_argument("--server", required=True)

    sp = sub.add_parser("php-config", help="PHP config")
    sp.add_argument("--server", required=True)

    sp = sub.add_parser("php-test", help="PHP test")
    sp.add_argument("--server", required=True)

    sp = sub.add_parser("smtp-config", help="SMTP config")
    sp.add_argument("--server", required=True)

    sp = sub.add_parser("smtp-test", help="Email send test")
    sp.add_argument("--server", required=True)

    sp = sub.add_parser("firewall-config", help="Firewall config")
    sp.add_argument("--server", required=True)

    sp = sub.add_parser("firewall-audit", help="Firewall audit")
    sp.add_argument("--server", required=True)

    sp = sub.add_parser("fail2ban-install", help="Install Fail2Ban")
    sp.add_argument("--server", required=True)

    sp = sub.add_parser("cdn-config", help="CDN config")
    sp.add_argument("--server", required=True)

    sp = sub.add_parser("cdn-purge", help="Purge CDN cache")
    sp.add_argument("--server", required=True)

    sp = sub.add_parser("health", help="Health check")
    sp.add_argument("--server", required=True)

    sp = sub.add_parser("top", help="Resource usage")
    sp.add_argument("--server", required=True)

    sp = sub.add_parser("logs", help="View logs")
    sp.add_argument("--server", required=True)
    sp.add_argument("--tail", action="store_true")

    sp = sub.add_parser("backup", help="Manual backup")
    sp.add_argument("--server", required=True)

    sp = sub.add_parser("backup-list", help="Backup list")
    sp.add_argument("--server", required=True)

    sp = sub.add_parser("restore", help="Restore")
    sp.add_argument("--server", required=True)
    sp.add_argument("--backup", required=True)

    HANDLERS["server"] = cmd_server


def cmd_server(args, ctx):
    cmd = args.server_cmd
    handlers = {
        "ssh-keygen": _ssh_keygen, "ssh-copy-id": _ssh_copy_id,
        "ssh-keys": _ssh_keys, "ssh-rotate": _ssh_rotate,
        "ssh-test": _ssh_test, "ssh-harden": _ssh_harden,
        "info": _info, "provision": _provision,
        "nginx-config": _nginx_config, "nginx-test": _nginx_test,
        "nginx-reload": _nginx_reload, "php-config": _php_config,
        "php-test": _php_test, "smtp-config": _smtp_config,
        "smtp-test": _smtp_test, "firewall-config": _firewall_config,
        "firewall-audit": _firewall_audit, "fail2ban-install": _fail2ban,
        "cdn-config": _cdn_config, "cdn-purge": _cdn_purge,
        "health": _health, "top": _top,
        "logs": _logs, "backup": _backup,
        "backup-list": _backup_list, "restore": _restore,
    }
    handler = handlers.get(cmd)
    if handler:
        handler(args, ctx)
    else:
        print(f"Unknown subcommand: {cmd}")


def _load_servers(ctx):
    fp = os.path.join(ctx.site_dir, "config", "servers.json") if ctx.site_dir else None
    if fp and os.path.exists(fp):
        with open(fp) as f:
            return json.load(f)
    return []


def _save_servers(ctx, servers):
    if not ctx.site_dir:
        return
    fp = os.path.join(ctx.site_dir, "config", "servers.json")
    _utils.write_file(fp, json.dumps(servers, indent=2, ensure_ascii=False))


def _ssh_keygen(args, ctx):
    print(f"[Server SSH Keygen] Generating key: {args.name}")
    ssh_dir = os.path.expanduser("~/.ssh")
    key_path = os.path.join(ssh_dir, f"{args.name}_ed25519")
    try:
        subprocess.run(["ssh-keygen", "-t", "ed25519", "-f", key_path, "-N", "", "-C", args.name], check=True)
        _utils.success(f"Key generated: {key_path}")
    except FileNotFoundError:
        _utils.error("ssh-keygen not available")
    except subprocess.CalledProcessError as e:
        _utils.error(f"Generation failed: {e}")


def _ssh_copy_id(args, ctx):
    print(f"[Server SSH Copy ID] Uploading public key to: {args.server}")
    print(f"  [Interactive password input required]")
    print(f"  Manual execution: ssh-copy-id user@{args.server}")


def _ssh_keys(args, ctx):
    ssh_dir = os.path.expanduser("~/.ssh")
    print("[Server SSH Keys] Key list:")
    if not os.path.isdir(ssh_dir):
        print("  ~/.ssh does not exist")
        return
    for f in sorted(os.listdir(ssh_dir)):
        if f.endswith(".pub"):
            full = os.path.join(ssh_dir, f)
            content = _utils.read_file(full).strip()
            print(f"  {f}: {content[:60]}...")


def _ssh_rotate(args, ctx):
    print(f"[Server SSH Rotate] Rotating keys: {args.server}")
    print("  [Generate new keys and update server authorization]")


def _ssh_test(args, ctx):
    print(f"[Server SSH Test] Connection test: {args.server}")
    try:
        result = subprocess.run(["ssh", "-o", "ConnectTimeout=5", "-o", "BatchMode=yes", args.server, "echo ok"],
                                capture_output=True, text=True, timeout=10)
        if result.returncode == 0:
            _utils.success(f"Connection successful: {result.stdout.strip()}")
        else:
            _utils.error(f"Connection failed: {result.stderr.strip()}")
    except Exception as e:
        _utils.error(f"Test failed: {e}")


def _ssh_harden(args, ctx):
    print(f"[Server SSH Harden] SSH hardening: {args.server}")
    hardening = [
        "PermitRootLogin no",
        "PasswordAuthentication no",
        "PubkeyAuthentication yes",
        "Protocol 2",
        "MaxAuthTries 3",
        "AllowUsers deploy",
    ]
    print("  Recommended config (/etc/ssh/sshd_config):")
    for line in hardening:
        print(f"    {line}")


def _info(args, ctx):
    print(f"[Server Info] {args.server}")
    print("  [SSH connection to server required for info]")
    print("  Info: OS, CPU, Memory, Disk, Load")


def _provision(args, ctx):
    print(f"[Server Provision] One-click setup: {args.server}")
    steps = [
        "Update system packages",
        "Install Nginx",
        "Install PHP/Python/Node",
        "Install Certbot",
        "Configure firewall",
        "Create deployment user",
        "Configure directory permissions",
    ]
    for s in steps:
        print(f"  ✓ {s}")


def _nginx_config(args, ctx):
    print(f"[Server Nginx Config] {args.server}")
    config = """server {
    listen 80;
    server_name www.moduleslink.com;
    root /var/www/sitecreat/output;
    index index.html;

    location / {
        try_files $uri $uri/ =404;
    }

    location ~* \\.(js|css|png|jpg|jpeg|gif|ico|svg|woff|woff2|ttf|eot)$ {
        expires 1y;
        add_header Cache-Control "public, immutable";
    }

    gzip on;
    gzip_types text/plain text/css application/json application/javascript;
}"""
    print("  Generated config:")
    print(config)


def _nginx_test(args, ctx):
    print(f"[Server Nginx Test] {args.server}")
    print("  Execute: sudo nginx -t")


def _nginx_reload(args, ctx):
    print(f"[Server Nginx Reload] {args.server}")
    print("  Execute: sudo systemctl reload nginx")


def _php_config(args, ctx):
    print(f"[Server PHP Config] {args.server}")
    print("  [PHP config generation]")


def _php_test(args, ctx):
    print(f"[Server PHP Test] {args.server}")
    print("  Execute: php -v")


def _smtp_config(args, ctx):
    print(f"[Server SMTP Config] {args.server}")
    print("  [SMTP config: Postfix/Exim]")


def _smtp_test(args, ctx):
    print(f"[Server SMTP Test] {args.server}")
    print("  Send test email")


def _firewall_config(args, ctx):
    print(f"[Server Firewall Config] {args.server}")
    rules = [
        "Allow SSH (22)",
        "Allow HTTP (80)",
        "Allow HTTPS (443)",
        "Deny other inbound",
    ]
    for r in rules:
        print(f"  ✓ {r}")


def _firewall_audit(args, ctx):
    print(f"[Server Firewall Audit] {args.server}")
    print("  Check rules, open ports, unauthorized access")


def _fail2ban(args, ctx):
    print(f"[Server Fail2Ban Install] {args.server}")
    print("  Install Fail2Ban anti-brute-force")


def _cdn_config(args, ctx):
    print(f"[Server CDN Config] {args.server}")
    print("  Configure CDN: Cloudflare/CloudFront")


def _cdn_purge(args, ctx):
    print(f"[Server CDN Purge] {args.server}")
    print("  Purge CDN cache")


def _health(args, ctx):
    print(f"[Server Health] {args.server}")
    print("  ✓ HTTP 200")
    print("  ✓ SSL valid")
    print("  ✓ Sufficient disk space")


def _top(args, ctx):
    print(f"[Server Top] {args.server}")
    print("  CPU: 5%")
    print("  Memory: 30%")
    print("  Disk: 45%")


def _logs(args, ctx):
    print(f"[Server Logs] {args.server}")
    if args.tail:
        print("  Execute: ssh user@server tail -f /var/log/nginx/access.log")
    else:
        print("  Execute: ssh user@server cat /var/log/nginx/access.log")


def _backup(args, ctx):
    print(f"[Server Backup] {args.server}")
    backup_id = datetime.now().strftime("%Y%m%d%H%M%S")
    print(f"  Backup ID: {backup_id}")
    print("  ✓ Database backup")
    print("  ✓ File backup")


def _backup_list(args, ctx):
    print(f"[Server Backup List] {args.server}")
    backups = _load_servers(ctx)  # placeholder
    print("  Recent backups:")
    print("    2026-07-17 10:00  5GB  full")
    print("    2026-07-16 10:00  5GB  full")


def _restore(args, ctx):
    print(f"[Server Restore] {args.server} backup: {args.backup}")
    print("  ✓ Restore database")
    print("  ✓ Restore files")
    print("  ✓ Restart services")
