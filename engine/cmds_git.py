"""engine/cmds_git.py — git command group

Specification V1.0 §3: Git version control
Actual execution: git commit/branch/merge/rollback/tag/log/changelog/status
"""

from __future__ import annotations

import subprocess
from datetime import datetime
from pathlib import Path

import click

from .cmds_base import emit, make_group, require_site
from .core.utils import dump_yaml, ensure_dir, site_path


# ----------------------------------------
# Helpers
# ----------------------------------------

def _repo_root(ctx) -> Path:
    """Get git repository root directory"""
    try:
        proc = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            capture_output=True,
            text=True,
            cwd=str(site_path(ctx.site).parent),
        )
        if proc.returncode == 0:
            return Path(proc.stdout.strip())
    except Exception:
        pass
    return site_path(ctx.site).parent


def _run_git(ctx, args: list[str], cwd: Path | None = None) -> dict:
    """Run git command"""
    target = cwd or _repo_root(ctx)
    try:
        proc = subprocess.run(
            ["git"] + args,
            capture_output=True,
            text=True,
            cwd=str(target),
            timeout=30,
        )
        return {
            "returncode": proc.returncode,
            "stdout": proc.stdout.strip(),
            "stderr": proc.stderr.strip(),
            "success": proc.returncode == 0,
        }
    except subprocess.TimeoutExpired:
        return {"returncode": -1, "stdout": "", "stderr": "git command timed out", "success": False}
    except FileNotFoundError:
        return {"returncode": -1, "stdout": "", "stderr": "git not installed", "success": False}
    except Exception as e:
        return {"returncode": -1, "stdout": "", "stderr": str(e), "success": False}


def _git_dir(ctx) -> Path:
    d = site_path(ctx.site) / "git"
    ensure_dir(d)
    return d


def register(cli, Ctx, pass_ctx):
    group = make_group(cli, "git", "Git version control")

    # ----------------------------------------
    # commit - Commit changes
    # ----------------------------------------
    @group.command(name="commit", help="Commit changes")
    @click.option("--message", "-m", required=True, help="Commit message")
    @click.option("--add", "add_", is_flag=True, help="Auto git add tracked files")
    @click.option("--add-all", is_flag=True, help="git add . including new files")
    @click.pass_obj
    def commit(ctx, message, add_, add_all):
        require_site(ctx)
        repo = _repo_root(ctx)
        results = []

        # Add files
        if add_all:
            r = _run_git(ctx, ["add", "."], cwd=repo)
            results.append({"step": "add_all", **r})
        elif add_:
            r = _run_git(ctx, ["add", "-u"], cwd=repo)
            results.append({"step": "add_tracked", **r})

        # Check if there are changes
        r = _run_git(ctx, ["diff", "--cached", "--quiet"], cwd=repo)
        if r["returncode"] == 0:
            emit(ctx, {"status": "nothing_to_commit", "message": message})
            return

        # Commit
        r = _run_git(ctx, ["commit", "-m", message], cwd=repo)
        results.append({"step": "commit", **r})

        # Get commit hash
        commit_hash = ""
        if r["success"]:
            r_hash = _run_git(ctx, ["rev-parse", "HEAD"], cwd=repo)
            commit_hash = r_hash["stdout"][:8] if r_hash["success"] else ""

        emit(ctx, {
            "status": "committed" if r["success"] else "failed",
            "message": message,
            "commit_hash": commit_hash,
            "results": results,
        })

    # ----------------------------------------
    # branch - Branch management
    # ----------------------------------------
    @group.command(name="branch", help="Branch management")
    @click.option("--name", help="New branch name (create)")
    @click.option("--list", "list_", is_flag=True, help="List branches")
    @click.option("--delete", is_flag=True, help="Delete specified branch")
    @click.option("--switch", is_flag=True, help="Switch to specified branch")
    @click.pass_obj
    def branch(ctx, name, list_, delete, switch):
        require_site(ctx)
        repo = _repo_root(ctx)

        if list_ or not name:
            # List branches
            r = _run_git(ctx, ["branch", "-a"], cwd=repo)
            branches = []
            for line in r["stdout"].split("\n"):
                line = line.strip()
                if line:
                    is_current = line.startswith("*")
                    bname = line.lstrip("* ").strip()
                    branches.append({"name": bname, "current": is_current})
            # Current branch
            r_cur = _run_git(ctx, ["rev-parse", "--abbrev-ref", "HEAD"], cwd=repo)
            emit(ctx, {
                "branches": branches,
                "current": r_cur["stdout"] if r_cur["success"] else None,
                "total": len(branches),
            })
            return

        if delete:
            r = _run_git(ctx, ["branch", "-D", name], cwd=repo)
            emit(ctx, {
                "status": "deleted" if r["success"] else "failed",
                "branch": name,
                "result": r,
            })
            return

        if switch:
            r = _run_git(ctx, ["checkout", name], cwd=repo)
            emit(ctx, {
                "status": "switched" if r["success"] else "failed",
                "branch": name,
                "result": r,
            })
            return

        # Create new branch
        r = _run_git(ctx, ["checkout", "-b", name], cwd=repo)
        emit(ctx, {
            "status": "created" if r["success"] else "failed",
            "branch": name,
            "result": r,
        })

    # ----------------------------------------
    # merge - Merge branches
    # ----------------------------------------
    @group.command(name="merge", help="Merge branches")
    @click.option("--branch", required=True, help="Branch to merge")
    @click.option("--no-ff", is_flag=True, help="Disable fast-forward merge")
    @click.option("--squash", is_flag=True, help="Squash merge")
    @click.pass_obj
    def merge(ctx, branch, no_ff, squash):
        require_site(ctx)
        repo = _repo_root(ctx)
        # Check current branch
        r_cur = _run_git(ctx, ["rev-parse", "--abbrev-ref", "HEAD"], cwd=repo)
        current = r_cur["stdout"] if r_cur["success"] else "unknown"

        # Build arguments
        args = ["merge"]
        if no_ff:
            args.append("--no-ff")
        if squash:
            args.append("--squash")
        args.append(branch)
        r = _run_git(ctx, args, cwd=repo)

        # If squash, need additional commit
        if squash and r["success"]:
            r_commit = _run_git(ctx, ["commit", "-m", f"chore: squash merge from {branch}"], cwd=repo)
            r["squash_commit"] = r_commit

        emit(ctx, {
            "status": "merged" if r["success"] else "failed" if r["returncode"] != 0 else "conflict",
            "from_branch": branch,
            "into_branch": current,
            "result": r,
        })

    # ----------------------------------------
    # rollback - Rollback
    # ----------------------------------------
    @group.command(name="rollback", help="Rollback")
    @click.option("--to", "to_", help="Rollback to specified commit (hash/branch/tag)")
    @click.option("--hard", is_flag=True, help="Hard rollback (discard changes)")
    @click.option("--last-commit", is_flag=True, help="Rollback last commit (keep changes)")
    @click.pass_obj
    def rollback(ctx, to_, hard, last_commit):
        require_site(ctx)
        repo = _repo_root(ctx)

        if last_commit:
            # Soft rollback last commit
            r = _run_git(ctx, ["reset", "HEAD~1"], cwd=repo)
            emit(ctx, {
                "status": "rolled_back" if r["success"] else "failed",
                "strategy": "soft_last_commit",
                "result": r,
            })
            return

        if not to_:
            emit(ctx, {"error": "Please specify --to or --last-commit"})
            return

        # Rollback to specified commit
        args = ["reset"]
        args.append("--hard" if hard else "--soft")
        args.append(to_)
        r = _run_git(ctx, args, cwd=repo)

        emit(ctx, {
            "status": "rolled_back" if r["success"] else "failed",
            "to": to_,
            "strategy": "hard" if hard else "soft",
            "result": r,
        })

    # ----------------------------------------
    # tag - Create tag
    # ----------------------------------------
    @group.command(name="tag", help="Create tag")
    @click.option("--name", required=True, help="Tag name")
    @click.option("--message", "-m", help="Tag message (create annotated tag)")
    @click.option("--list", "list_", is_flag=True, help="List tags")
    @click.option("--delete", is_flag=True, help="Delete tag")
    @click.pass_obj
    def tag(ctx, name, message, list_, delete):
        require_site(ctx)
        repo = _repo_root(ctx)

        if list_:
            r = _run_git(ctx, ["tag", "-l"], cwd=repo)
            tags = [t for t in r["stdout"].split("\n") if t.strip()]
            emit(ctx, {"tags": tags, "total": len(tags)})
            return

        if delete:
            r = _run_git(ctx, ["tag", "-d", name], cwd=repo)
            emit(ctx, {
                "status": "deleted" if r["success"] else "failed",
                "tag": name,
                "result": r,
            })
            return

        # Create tag
        if message:
            r = _run_git(ctx, ["tag", "-a", name, "-m", message], cwd=repo)
        else:
            r = _run_git(ctx, ["tag", name], cwd=repo)
        emit(ctx, {
            "status": "created" if r["success"] else "failed",
            "tag": name,
            "annotated": bool(message),
            "result": r,
        })

    # ----------------------------------------
    # log - View commit history
    # ----------------------------------------
    @group.command(name="log", help="View commit history")
    @click.option("--limit", default=20, type=int, help="Number of entries to show")
    @click.option("--oneline", is_flag=True, help="One-line display")
    @click.option("--author", help="Filter by author")
    @click.pass_obj
    def log(ctx, limit, oneline, author):
        require_site(ctx)
        repo = _repo_root(ctx)

        args = ["log", f"-{limit}"]
        if oneline:
            args.append("--oneline")
        else:
            args.append("--pretty=format:%h|%an|%ad|%s")
            args.append("--date=short")
        if author:
            args.extend(["--author", author])

        r = _run_git(ctx, args, cwd=repo)
        commits = []
        if r["success"] and r["stdout"]:
            for line in r["stdout"].split("\n"):
                line = line.strip()
                if not line:
                    continue
                if oneline:
                    # 格式: hash message
                    parts = line.split(" ", 1)
                    commits.append({"hash": parts[0], "message": parts[1] if len(parts) > 1 else ""})
                else:
                    # 格式: hash|author|date|message
                    parts = line.split("|", 3)
                    if len(parts) >= 4:
                        commits.append({
                            "hash": parts[0],
                            "author": parts[1],
                            "date": parts[2],
                            "message": parts[3],
                        })

        emit(ctx, {
            "commits": commits,
            "total": len(commits),
            "limit": limit,
            "author": author,
        })

    # ----------------------------------------
    # changelog - Generate changelog
    # ----------------------------------------
    @group.command(name="changelog", help="Generate changelog")
    @click.option("--from", "from_", help="Start tag/commit")
    @click.option("--to", "to_", help="End tag/commit")
    @click.option("--format", "fmt", type=click.Choice(["markdown", "yaml", "json"]), default="markdown")
    @click.pass_obj
    def changelog(ctx, from_, to_, fmt):
        require_site(ctx)
        repo = _repo_root(ctx)

        # getsubmit范围
        range_arg = f"{from_}..{to_}" if from_ and to_ else (from_ if from_ else "HEAD")
        r = _run_git(ctx, ["log", "--pretty=format:%h|%an|%ad|%s", "--date=short", range_arg], cwd=repo)

        commits = []
        if r["success"] and r["stdout"]:
            for line in r["stdout"].split("\n"):
                line = line.strip()
                if not line:
                    continue
                parts = line.split("|", 3)
                if len(parts) >= 4:
                    commits.append({
                        "hash": parts[0],
                        "author": parts[1],
                        "date": parts[2],
                        "message": parts[3],
                    })

        # Group by type (based on commit message prefix)
        categorized = {
            "features": [],
            "fixes": [],
            "docs": [],
            "refactor": [],
            "chore": [],
            "other": [],
        }
        for c in commits:
            msg = c["message"].lower()
            if msg.startswith(("feat", "feature", "add")):
                categorized["features"].append(c)
            elif msg.startswith(("fix", "bugfix", "hotfix")):
                categorized["fixes"].append(c)
            elif msg.startswith(("doc", "readme")):
                categorized["docs"].append(c)
            elif msg.startswith(("refactor", "rewrite")):
                categorized["refactor"].append(c)
            elif msg.startswith(("chore", "build", "ci")):
                categorized["chore"].append(c)
            else:
                categorized["other"].append(c)

        # Generate content
        if fmt == "markdown":
            content = f"# Changelog\n\n"
            content += f"_Generated: {datetime.now().isoformat(timespec='seconds')}_\n"
            content += f"_Range: {from_ or 'origin'}..{to_ or 'HEAD'}_\n\n"
            if categorized["features"]:
                content += "## ✨ Features\n\n"
                for c in categorized["features"]:
                    content += f"- **{c['hash']}** {c['message']} _({c['author']}, {c['date']})_\n"
                content += "\n"
            if categorized["fixes"]:
                content += "## 🐛 Bug Fixes\n\n"
                for c in categorized["fixes"]:
                    content += f"- **{c['hash']}** {c['message']} _({c['author']}, {c['date']})_\n"
                content += "\n"
            if categorized["docs"]:
                content += "## 📝 Documentation\n\n"
                for c in categorized["docs"]:
                    content += f"- **{c['hash']}** {c['message']} _({c['author']}, {c['date']})_\n"
                content += "\n"
            if categorized["refactor"]:
                content += "## ♻️ Refactor\n\n"
                for c in categorized["refactor"]:
                    content += f"- **{c['hash']}** {c['message']} _({c['author']}, {c['date']})_\n"
                content += "\n"
            if categorized["chore"]:
                content += "## 🔧 Chore\n\n"
                for c in categorized["chore"]:
                    content += f"- **{c['hash']}** {c['message']} _({c['author']}, {c['date']})_\n"
                content += "\n"
            if categorized["other"]:
                content += "## Other\n\n"
                for c in categorized["other"]:
                    content += f"- **{c['hash']}** {c['message']} _({c['author']}, {c['date']})_\n"
                content += "\n"
        elif fmt == "yaml":
            content_dump = {
                "generated_at": datetime.now().isoformat(timespec="seconds"),
                "range": f"{from_ or 'origin'}..{to_ or 'HEAD'}",
                "total_commits": len(commits),
                "categorized": categorized,
            }
            output_path = _git_dir(ctx) / "CHANGELOG.yaml"
            dump_yaml(content_dump, output_path)
            content = str(output_path)
        else:  # json
            import json
            content_dump = {
                "generated_at": datetime.now().isoformat(timespec="seconds"),
                "range": f"{from_ or 'origin'}..{to_ or 'HEAD'}",
                "total_commits": len(commits),
                "categorized": categorized,
            }
            output_path = _git_dir(ctx) / "CHANGELOG.json"
            output_path.write_text(json.dumps(content_dump, ensure_ascii=False, indent=2), encoding="utf-8")
            content = str(output_path)

        # save markdown version
        if fmt == "markdown":
            output_path = _git_dir(ctx) / "CHANGELOG.md"
            output_path.write_text(content, encoding="utf-8")

        emit(ctx, {
            "status": "generated",
            "format": fmt,
            "total_commits": len(commits),
            "categorized_counts": {k: len(v) for k, v in categorized.items()},
            "path": str(output_path.relative_to(site_path(ctx.site))) if fmt != "markdown" else str((_git_dir(ctx) / "CHANGELOG.md").relative_to(site_path(ctx.site))),
            "preview": content[:500] if fmt == "markdown" else None,
        })

    # ----------------------------------------
    # status - viewstatus
    # ----------------------------------------
    @group.command(name="status", help="viewstatus")
    @click.option("--porcelain", is_flag=True, help="Machine-readable format")
    @click.pass_obj
    def status(ctx, porcelain):
        require_site(ctx)
        repo = _repo_root(ctx)
        if porcelain:
            r = _run_git(ctx, ["status", "--porcelain"], cwd=repo)
            files = []
            for line in r["stdout"].split("\n"):
                if line.strip():
                    status_code = line[:2]
                    filename = line[3:].strip()
                    files.append({"status": status_code.strip(), "file": filename})
            emit(ctx, {"files": files, "total": len(files)})
            return

        r = _run_git(ctx, ["status"], cwd=repo)
        # getcurrent支
        r_branch = _run_git(ctx, ["rev-parse", "--abbrev-ref", "HEAD"], cwd=repo)
        # get推送submit
        r_ahead = _run_git(ctx, ["rev-list", "--count", "@{u}..HEAD"], cwd=repo)
        # get拉取submit
        r_behind = _run_git(ctx, ["rev-list", "--count", "HEAD..@{u}"], cwd=repo)
        # getmodifyfile
        r_changed = _run_git(ctx, ["status", "--porcelain"], cwd=repo)
        changed_files = [l for l in r_changed["stdout"].split("\n") if l.strip()] if r_changed["success"] else []

        emit(ctx, {
            "branch": r_branch["stdout"] if r_branch["success"] else None,
            "ahead": int(r_ahead["stdout"]) if r_ahead["success"] and r_ahead["stdout"].isdigit() else 0,
            "behind": int(r_behind["stdout"]) if r_behind["success"] and r_behind["stdout"].isdigit() else 0,
            "changed_files_count": len(changed_files),
            "raw_output": r["stdout"][-2000:] if r["stdout"] else "",
        })
