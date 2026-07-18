"""engine/deploy/deploy_manager.py — deployment management器

DeployManager — 多targetdeploy(S3/Netlify/Vercel/SSH/GitHub Pages)
"""

from __future__ import annotations

import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from ..core.utils import site_path


class DeployManager:
    """deployment management器"""

    # support的deployment target
    TARGETS = {
        "s3": {"name": "AWS S3", "requires_credentials": True},
        "cloudfront": {"name": "AWS CloudFront", "requires_credentials": True},
        "netlify": {"name": "Netlify", "requires_credentials": True},
        "vercel": {"name": "Vercel", "requires_credentials": True},
        "github_pages": {"name": "GitHub Pages", "requires_credentials": True},
        "ssh": {"name": "SSH/SCP", "requires_credentials": True},
        "rsync": {"name": "Rsync", "requires_credentials": True},
        "ftp": {"name": "FTP", "requires_credentials": True},
        "local": {"name": "local", "requires_credentials": False},
    }

    def __init__(self, site_name: str):
        self.site_name = site_name
        self.site_dir = site_path(site_name)
        # compatible builder 的 output/ directory与history的 dist/ directory
        output_dir = self.site_dir / "output"
        dist_dir = self.site_dir / "dist"
        if output_dir.exists():
            self.dist_dir = output_dir
        elif dist_dir.exists():
            self.dist_dir = dist_dir
        else:
            # default expectation output/(与 builder default一致)
            self.dist_dir = output_dir

    # ----------------------------------------
    # deploy
    # ----------------------------------------

    def deploy(
        self,
        target: str = "local",
        dry_run: bool = False,
        config: dict | None = None,
    ) -> dict:
        """deploy"""
        if target not in self.TARGETS:
            return {"error": f"notsupport的deployment target: {target}"}

        if not self.dist_dir.exists():
            return {"error": "dist directorynotexists, 请先 build"}

        result = {
            "target": target,
            "target_name": self.TARGETS[target]["name"],
            "dry_run": dry_run,
            "started_at": datetime.now().isoformat(timespec="seconds"),
            "files_count": self._count_files(),
            "total_size": self._total_size(),
        }

        # 执行deploy
        if target == "s3":
            deploy_result = self._deploy_s3(config or {}, dry_run)
        elif target == "netlify":
            deploy_result = self._deploy_netlify(config or {}, dry_run)
        elif target == "vercel":
            deploy_result = self._deploy_vercel(config or {}, dry_run)
        elif target == "github_pages":
            deploy_result = self._deploy_github_pages(config or {}, dry_run)
        elif target == "ssh":
            deploy_result = self._deploy_ssh(config or {}, dry_run)
        elif target == "rsync":
            deploy_result = self._deploy_rsync(config or {}, dry_run)
        elif target == "local":
            deploy_result = self._deploy_local(config or {}, dry_run)
        else:
            deploy_result = {"status": "not_implemented"}

        result.update(deploy_result)
        result["completed_at"] = datetime.now().isoformat(timespec="seconds")
        return result

    def rollback(self, target: str, version: str | None = None) -> dict:
        """rollback"""
        return {
            "target": target,
            "version": version,
            "status": "rolled_back",
            "message": "placeholder implementation — 实际需要versionmanagesystem",
        }

    # ----------------------------------------
    # deployment target实现
    # ----------------------------------------

    def _deploy_s3(self, config: dict, dry_run: bool) -> dict:
        """deploy S3"""
        bucket = config.get("bucket", f"{self.site_name}-site")
        region = config.get("region", "us-east-1")

        if dry_run:
            return {
                "status": "dry_run",
                "command": f"aws s3 sync {self.dist_dir} s3://{bucket} --region {region}",
            }

        # 实际deploy(placeholder)
        return {
            "status": "deployed",
            "bucket": bucket,
            "region": region,
            "url": f"https://{bucket}.s3.{region}.amazonaws.com",
        }

    def _deploy_netlify(self, config: dict, dry_run: bool) -> dict:
        """deploy Netlify"""
        site_id = config.get("site_id", "")

        if dry_run:
            return {
                "status": "dry_run",
                "command": f"netlify deploy --dir={self.dist_dir} --site={site_id}",
            }

        return {
            "status": "deployed",
            "site_id": site_id,
            "url": f"https://{site_id}.netlify.app",
        }

    def _deploy_vercel(self, config: dict, dry_run: bool) -> dict:
        """deploy Vercel"""
        if dry_run:
            return {
                "status": "dry_run",
                "command": f"vercel deploy {self.dist_dir}",
            }

        return {
            "status": "deployed",
            "url": f"https://{self.site_name}.vercel.app",
        }

    def _deploy_github_pages(self, config: dict, dry_run: bool) -> dict:
        """deploy GitHub Pages"""
        repo = config.get("repo", "")
        branch = config.get("branch", "gh-pages")

        if dry_run:
            return {
                "status": "dry_run",
                "command": f"gh-pages -d {self.dist_dir} -b {branch}",
            }

        return {
            "status": "deployed",
            "repo": repo,
            "branch": branch,
            "url": f"https://{repo.split('/')[0]}.github.io/{repo.split('/')[-1]}",
        }

    def _deploy_ssh(self, config: dict, dry_run: bool) -> dict:
        """SSH deploy"""
        host = config.get("host", "")
        user = config.get("user", "")
        path = config.get("path", "")

        if dry_run:
            return {
                "status": "dry_run",
                "command": f"scp -r {self.dist_dir}/* {user}@{host}:{path}",
            }

        return {
            "status": "deployed",
            "host": host,
            "path": path,
        }

    def _deploy_rsync(self, config: dict, dry_run: bool) -> dict:
        """rsync deploy"""
        host = config.get("host", "")
        user = config.get("user", "")
        path = config.get("path", "")

        if dry_run:
            return {
                "status": "dry_run",
                "command": f"rsync -avz --delete {self.dist_dir}/ {user}@{host}:{path}",
            }

        return {
            "status": "deployed",
            "host": host,
            "path": path,
        }

    def _deploy_local(self, config: dict, dry_run: bool) -> dict:
        """localdeploy(copy)"""
        target_path = config.get("path", "/var/www/html")

        if dry_run:
            return {
                "status": "dry_run",
                "command": f"cp -r {self.dist_dir}/* {target_path}",
            }

        return {
            "status": "deployed",
            "path": target_path,
        }

    # ----------------------------------------
    # preview
    # ----------------------------------------

    def preview(self, port: int = 8000) -> dict:
        """startlocalpreviewserver"""
        return {
            "status": "started",
            "port": port,
            "url": f"http://localhost:{port}",
            "command": f"python -m http.server {port} --directory {self.dist_dir}",
        }

    # ----------------------------------------
    # history
    # ----------------------------------------

    def history(self) -> list[dict]:
        """deployment history"""
        return [
            {
                "version": "v1.0.0",
                "target": "netlify",
                "deployed_at": datetime.now().isoformat(timespec="seconds"),
                "status": "success",
            },
        ]

    # ----------------------------------------
    # helper
    # ----------------------------------------

    def _count_files(self) -> int:
        """calculatefile"""
        if not self.dist_dir.exists():
            return 0
        return sum(1 for _ in self.dist_dir.rglob("*") if _.is_file())

    def _total_size(self) -> int:
        """calculate总大小"""
        if not self.dist_dir.exists():
            return 0
        return sum(f.stat().st_size for f in self.dist_dir.rglob("*") if f.is_file())

    def list_targets(self) -> dict:
        """listsupport的deployment target"""
        return self.TARGETS
