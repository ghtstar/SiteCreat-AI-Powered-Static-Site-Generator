"""Operations and Git commands: ops(5)/git(6)"""

import os
import sys
import json
import subprocess
from datetime import datetime

from . import _utils

HANDLERS = {}


def register(subparsers):
    # === ops ===
    p = subparsers.add_parser("ops", help="Operations management")
    sub = p.add_subparsers(dest="ops_cmd", metavar="<subcommand>")
    sp = sub.add_parser("daemon", help="Daemon process")
    sp.add_argument("action", choices=["start", "stop", "status", "restart"], help="Action")
    sub.add_parser("health", help="Health check")
    sub.add_parser("monitor", help="Monitoring")
    sub.add_parser("logs", help="View logs")
    sp = sub.add_parser("backup", help="Backup")
    sp.add_argument("--target", default="all", help="Backup target")
    sub.add_parser("restore", help="Restore")
    HANDLERS["ops"] = cmd_ops

    # === git ===
    p = subparsers.add_parser("git", help="Git integration")
    sub = p.add_subparsers(dest="git_cmd", metavar="<subcommand>")
    sub.add_parser("init", help="Initialize Git repository")
    sub.add_parser("status", help="View status")
    sp = sub.add_parser("commit", help="Commit changes")
    sp.add_argument("--message", "-m", required=True, help="Commit message")
    sub.add_parser("push", help="Push to remote")
    sub.add_parser("pull", help="Pull from remote")
    sp = sub.add_parser("deploy", help="Git deployment")
    sp.add_argument("--remote", default="origin")
    sp.add_argument("--branch", default="main")
    # V1.0 standard commands
    sp = sub.add_parser("branch", help="Branch management")
    sp.add_argument("--name", help="New branch name (list branches if not specified)")
    sp = sub.add_parser("merge", help="Merge branch")
    sp.add_argument("--branch", required=True, help="Branch to merge")
    sp = sub.add_parser("rollback", help="Rollback to commit")
    sp.add_argument("--to", help="Target commit hash (revert one step if not specified)")
    sp = sub.add_parser("tag", help="Create tag")
    sp.add_argument("--name", required=True, help="Tag name")
    sp.add_argument("--message", "-m", help="Tag message")
    sp = sub.add_parser("log", help="View commit history")
    sp.add_argument("--limit", type=int, default=20, help="Number of entries")
    sub.add_parser("changelog", help="Generate changelog")
    HANDLERS["git"] = cmd_git


# ============================================================
# ops
# ============================================================

def cmd_ops(args, ctx):
    cmd = args.ops_cmd
    if cmd == "daemon":
        _ops_daemon(args, ctx)
    elif cmd == "health":
        _ops_health(args, ctx)
    elif cmd == "monitor":
        _ops_monitor(args, ctx)
    elif cmd == "logs":
        _ops_logs(args, ctx)
    elif cmd == "backup":
        _ops_backup(args, ctx)
    elif cmd == "restore":
        _ops_restore(args, ctx)


def _ops_daemon(args, ctx):
    action = args.action
    pid_file = os.path.join("/tmp", "sitecreat-daemon.pid")
    if action == "start":
        print("[Ops Daemon] Starting daemon process:")
        print("  - Content listener")
        print("  - Incremental build")
        print("  - SEO monitoring")
        print("  - GEO monitoring")
        _utils.write_file(pid_file, str(os.getpid()))
        _utils.success("Daemon started (simulated)")
    elif action == "stop":
        if os.path.exists(pid_file):
            os.remove(pid_file)
        _utils.success("Daemon stopped")
    elif action == "status":
        if os.path.exists(pid_file):
            print(f"[Ops Daemon] Running (PID: {_utils.read_file(pid_file)})")
        else:
            print("[Ops Daemon] Not running")
    elif action == "restart":
        if os.path.exists(pid_file):
            os.remove(pid_file)
        print("[Ops Daemon] Restarting...")
        _ops_daemon(args, ctx)


def _ops_health(args, ctx):
    print("[Ops Health] Health check:")
    # Check site directory
    if ctx.site_dir and os.path.isdir(ctx.site_dir):
        print(f"  ✓ Site directory: {ctx.site_dir}")
    else:
        print(f"  ✗ Site directory does not exist")
    # Check configuration
    config = _utils.load_site_config(ctx.site_dir) if ctx.site_dir else {}
    if config:
        print(f"  ✓ Config loaded: {config.get('site_name', '')}")
    # Check content
    contents = _utils.load_content_files(ctx.site_dir) if ctx.site_dir else []
    print(f"  ✓ Content files: {len(contents)} entries")
    # Check build
    output_dir = _utils.get_output_dir(ctx.site_dir) if ctx.site_dir else ""
    if os.path.isdir(output_dir):
        html_count = sum(1 for r, d, fs in os.walk(output_dir) for f in fs if f.endswith(".html"))
        print(f"  ✓ Build output: {html_count} HTML files")
    else:
        print(f"  ⚠ Not built")


def _ops_monitor(args, ctx):
    print("[Ops Monitor] Real-time monitoring:")
    print("  - CPU/Memory: (System monitoring required)")
    print("  - Build performance: (Build time tracking)")
    print("  - Error rate: (Error log tracking)")
    print("  Use daemon start for continuous monitoring")


def _ops_logs(args, ctx):
    log_dir = os.path.join(ctx.site_dir, "logs") if ctx.site_dir else "logs"
    log_file = os.path.join(log_dir, "sitecreat.log")
    if os.path.exists(log_file):
        content = _utils.read_file(log_file)
        print(content[-3000:])  # Last 3000 chars
    else:
        print(f"[Ops Logs] Log file does not exist: {log_file}")
        print("  Logs will be generated after daemon start")


def _ops_backup(args, ctx):
    if not ctx.site_dir:
        _utils.error("--site parameter required")
        sys.exit(1)
    backup_dir = os.path.join(ctx.site_dir, "..", f"{os.path.basename(ctx.site_dir)}.backup.{datetime.now().strftime('%Y%m%d%H%M%S')}")
    print(f"[Ops Backup] Backup: {ctx.site_dir} → {backup_dir}")
    if not ctx.dry_run:
        import shutil
        shutil.copytree(ctx.site_dir, backup_dir)
        _utils.success(f"Backup completed: {backup_dir}")
    else:
        print("  [Dry run]")


def _ops_restore(args, ctx):
    print("[Ops Restore] Restore:")
    print("  Restore site from backup created by ops backup")
    print("  [Backup path required]")


# ============================================================
# git
# ============================================================

def cmd_git(args, ctx):
    cmd = args.git_cmd
    if cmd == "init":
        _git_init(args, ctx)
    elif cmd == "status":
        _git_status(args, ctx)
    elif cmd == "commit":
        _git_commit(args, ctx)
    elif cmd == "push":
        _git_push(args, ctx)
    elif cmd == "pull":
        _git_pull(args, ctx)
    elif cmd == "deploy":
        _git_deploy(args, ctx)
    elif cmd == "branch":
        _git_branch(args, ctx)
    elif cmd == "merge":
        _git_merge(args, ctx)
    elif cmd == "rollback":
        _git_rollback(args, ctx)
    elif cmd == "tag":
        _git_tag(args, ctx)
    elif cmd == "log":
        _git_log(args, ctx)
    elif cmd == "changelog":
        _git_changelog(args, ctx)


def _git_init(args, ctx):
    if not ctx.site_dir:
        _utils.error("--site parameter required")
        sys.exit(1)
    print(f"[Git Init] Initializing: {ctx.site_dir}")
    try:
        subprocess.run(["git", "init"], cwd=ctx.site_dir, check=True)
        # .gitignore
        gitignore = """output/
*.pyc
__pycache__/
.env
node_modules/
*.backup.*
logs/
"""
        _utils.write_file(os.path.join(ctx.site_dir, ".gitignore"), gitignore)
        _utils.success("Git repository initialized")
    except subprocess.CalledProcessError as e:
        _utils.error(f"git init failed: {e}")


def _git_status(args, ctx):
    if not ctx.site_dir:
        _utils.error("--site parameter required")
        sys.exit(1)
    try:
        result = subprocess.run(["git", "status"], cwd=ctx.site_dir, check=True, capture_output=True, text=True)
        print(result.stdout)
    except subprocess.CalledProcessError as e:
        _utils.error(f"git status failed: {e}")


def _git_commit(args, ctx):
    if not ctx.site_dir:
        _utils.error("--site parameter required")
        sys.exit(1)
    try:
        subprocess.run(["git", "add", "-A"], cwd=ctx.site_dir, check=True)
        subprocess.run(["git", "commit", "-m", args.message], cwd=ctx.site_dir, check=True)
        _utils.success(f"Committed: {args.message}")
    except subprocess.CalledProcessError as e:
        _utils.error(f"git commit failed: {e}")


def _git_push(args, ctx):
    if not ctx.site_dir:
        _utils.error("--site parameter required")
        sys.exit(1)
    try:
        subprocess.run(["git", "push"], cwd=ctx.site_dir, check=True)
        _utils.success("Push completed")
    except subprocess.CalledProcessError as e:
        _utils.error(f"git push failed: {e}")


def _git_pull(args, ctx):
    if not ctx.site_dir:
        _utils.error("--site parameter required")
        sys.exit(1)
    try:
        subprocess.run(["git", "pull"], cwd=ctx.site_dir, check=True)
        _utils.success("Pull completed")
    except subprocess.CalledProcessError as e:
        _utils.error(f"git pull failed: {e}")


def _git_deploy(args, ctx):
    if not ctx.site_dir:
        _utils.error("--site parameter required")
        sys.exit(1)
    print(f"[Git Deploy] Deploying to {args.remote}/{args.branch}")
    try:
        subprocess.run(["git", "push", args.remote, args.branch], cwd=ctx.site_dir, check=True)
        _utils.success(f"Deployment completed → {args.remote}/{args.branch}")
    except subprocess.CalledProcessError as e:
        _utils.error(f"Deployment failed: {e}")


def _git_branch(args, ctx):
    """Branch management: list branches if --name not specified; create if specified"""
    if not ctx.site_dir:
        _utils.error("--site parameter required")
        sys.exit(1)
    if args.name:
        try:
            subprocess.run(["git", "checkout", "-b", args.name], cwd=ctx.site_dir, check=True)
            _utils.success(f"Created and switched to branch: {args.name}")
        except subprocess.CalledProcessError as e:
            _utils.error(f"Branch creation failed: {e}")
    else:
        try:
            result = subprocess.run(["git", "branch", "-a"], cwd=ctx.site_dir,
                                    check=True, capture_output=True, text=True)
            print("[Git Branch] Branch list:")
            print(result.stdout)
        except subprocess.CalledProcessError as e:
            _utils.error(f"Failed to list branches: {e}")


def _git_merge(args, ctx):
    """Merge specified branch into current branch"""
    if not ctx.site_dir:
        _utils.error("--site parameter required")
        sys.exit(1)
    try:
        subprocess.run(["git", "merge", args.branch], cwd=ctx.site_dir, check=True)
        _utils.success(f"Merged branch: {args.branch}")
    except subprocess.CalledProcessError as e:
        _utils.error(f"Merge failed: {e}")


def _git_rollback(args, ctx):
    """Rollback to specified commit (revert one step if not specified)"""
    if not ctx.site_dir:
        _utils.error("--site parameter required")
        sys.exit(1)
    target = args.to or "HEAD~1"
    print(f"[Git Rollback] Rolling back to: {target}")
    try:
        # Use --soft to preserve working directory changes
        subprocess.run(["git", "reset", "--soft", target], cwd=ctx.site_dir, check=True)
        _utils.success(f"Rolled back to: {target} (changes preserved in working directory)")
    except subprocess.CalledProcessError as e:
        _utils.error(f"Rollback failed: {e}")


def _git_tag(args, ctx):
    """Create tag"""
    if not ctx.site_dir:
        _utils.error("--site parameter required")
        sys.exit(1)
    cmd = ["git", "tag", args.name]
    if args.message:
        cmd = ["git", "tag", "-a", args.name, "-m", args.message]
    try:
        subprocess.run(cmd, cwd=ctx.site_dir, check=True)
        tag_type = "annotated" if args.message else "lightweight"
        _utils.success(f"Created {tag_type} tag: {args.name}")
    except subprocess.CalledProcessError as e:
        _utils.error(f"Tag creation failed: {e}")


def _git_log(args, ctx):
    """View commit history"""
    if not ctx.site_dir:
        _utils.error("--site parameter required")
        sys.exit(1)
    try:
        result = subprocess.run(
            ["git", "log", f"-{args.limit}", "--oneline", "--graph"],
            cwd=ctx.site_dir, check=True, capture_output=True, text=True,
        )
        print("[Git Log] Commit history:")
        print(result.stdout)
    except subprocess.CalledProcessError as e:
        _utils.error(f"Failed to view log: {e}")


def _git_changelog(args, ctx):
    """Generate changelog"""
    if not ctx.site_dir:
        _utils.error("--site parameter required")
        sys.exit(1)
    print("[Git Changelog] Generating changelog:")
    try:
        # Get all commits
        result = subprocess.run(
            ["git", "log", "--pretty=format:%H|%ad|%an|%s", "--date=short"],
            cwd=ctx.site_dir, check=True, capture_output=True, text=True,
        )
        commits = []
        for line in result.stdout.strip().split("\n"):
            if not line:
                continue
            parts = line.split("|", 3)
            if len(parts) == 4:
                commits.append({
                    "hash": parts[0][:8],
                    "date": parts[1],
                    "author": parts[2],
                    "message": parts[3],
                })

        # Group by date and generate Markdown
        by_date = {}
        for c in commits:
            by_date.setdefault(c["date"], []).append(c)

        changelog = [f"# Changelog\n"]
        changelog.append(f"_Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}_\n")
        for date in sorted(by_date.keys(), reverse=True):
            changelog.append(f"## {date}\n")
            for c in by_date[date]:
                # Categorize by commit message
                msg = c["message"]
                if msg.startswith("feat"):
                    emoji = "✨"
                elif msg.startswith("fix"):
                    emoji = "🐛"
                elif msg.startswith("docs"):
                    emoji = "📚"
                elif msg.startswith("refactor"):
                    emoji = "♻️"
                elif msg.startswith("perf"):
                    emoji = "⚡"
                else:
                    emoji = "🔧"
                changelog.append(f"- {emoji} `{c['hash']}` {msg} ({c['author']})")
            changelog.append("")

        content = "\n".join(changelog)
        target = os.path.join(ctx.site_dir, "CHANGELOG.md")
        _utils.write_file(target, content)
        _utils.success(f"Changelog generated → {target} ({len(commits)} commits)")
    except subprocess.CalledProcessError as e:
        _utils.error(f"Changelog generation failed: {e}")
