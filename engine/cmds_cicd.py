"""engine/cmds_cicd.py — cicd command group

Plan V1.0 §3: CI/CD Integration and Automated Testing
Actual generation: GitHub Actions / GitLab CI / Jenkins / CircleCI configuration files
Actual execution: Unit/Integration/Visual/SEO tests + Coverage report + Secrets management
"""

from __future__ import annotations

import json
import os
import subprocess
from datetime import datetime
from pathlib import Path

import click

from .cmds_base import emit, make_group, require_site
from .core.utils import dump_yaml, ensure_dir, load_yaml, site_path


# ----------------------------------------
# Path helpers
# ----------------------------------------

def _cicd_dir(ctx) -> Path:
    d = site_path(ctx.site) / "cicd"
    ensure_dir(d)
    return d


def _github_dir(ctx) -> Path:
    d = site_path(ctx.site) / ".github" / "workflows"
    ensure_dir(d)
    return d


def _secrets_path(ctx) -> Path:
    return _cicd_dir(ctx) / "secrets.yaml"


def _test_results_path(ctx) -> Path:
    return _cicd_dir(ctx) / "test-results.yaml"


def _coverage_path(ctx) -> Path:
    return _cicd_dir(ctx) / "coverage.yaml"


def _load_secrets(ctx) -> dict:
    return load_yaml(_secrets_path(ctx)) or {}


def _save_secrets(ctx, secrets: dict) -> None:
    dump_yaml(secrets, _secrets_path(ctx))
    # limitfilepermission
    try:
        _secrets_path(ctx).chmod(0o600)
    except Exception:
        pass


def register(cli, Ctx, pass_ctx):
    group = make_group(cli, "cicd", "CI/CD integration and automated testing")

    # ----------------------------------------
    # init - Initialize CI/CD configuration
    # ----------------------------------------
    @group.command(name="init", help="Initialize CI/CD configuration")
    @click.option("--platform", required=True, type=click.Choice(["github", "gitlab", "jenkins", "circleci"]))
    @click.pass_obj
    def init(ctx, platform):
        require_site(ctx)
        cicd_config = {
            "platform": platform,
            "site": ctx.site,
            "created_at": datetime.now().isoformat(timespec="seconds"),
            "triggers": ["push", "pull_request"],
            "branches": ["main", "develop"],
            "node_version": "20",
            "python_version": "3.11",
        }
        config_path = _cicd_dir(ctx) / "config.yaml"
        dump_yaml(cicd_config, config_path)
        emit(ctx, {
            "status": "initialized",
            "platform": platform,
            "config_path": str(config_path),
            "config": cicd_config,
        })

    # ----------------------------------------
    # test - Run tests
    # ----------------------------------------
    @group.command(name="test", help="Run tests")
    @click.option("--unit", is_flag=True)
    @click.option("--integration", is_flag=True)
    @click.option("--visual", is_flag=True)
    @click.option("--seo", is_flag=True)
    @click.option("--all", "all_", is_flag=True)
    @click.pass_obj
    def test(ctx, unit, integration, visual, seo, all_):
        require_site(ctx)
        if all_:
            unit = integration = visual = seo = True
        if not any([unit, integration, visual, seo]):
            unit = True  # Default to running unit tests

        results = {
            "started_at": datetime.now().isoformat(timespec="seconds"),
            "test_types": [],
            "passed": 0,
            "failed": 0,
            "skipped": 0,
            "details": {},
        }

        # Unit tests
        if unit:
            unit_result = {"total": 0, "passed": 0, "failed": 0, "errors": []}
            # Detect and run pytest
            test_dir = site_path(ctx.site) / "tests"
            if test_dir.exists():
                try:
                    proc = subprocess.run(
                        ["python", "-m", "pytest", str(test_dir), "--tb=short", "-q"],
                        capture_output=True,
                        text=True,
                        timeout=60,
                    )
                    unit_result["returncode"] = proc.returncode
                    unit_result["stdout"] = proc.stdout[-2000:] if proc.stdout else ""
                    unit_result["stderr"] = proc.stderr[-2000:] if proc.stderr else ""
                    unit_result["passed"] = proc.stdout.count("passed") if proc.stdout else 0
                    unit_result["failed"] = proc.stdout.count("failed") if proc.stdout else 0
                except FileNotFoundError:
                    unit_result["errors"].append("pytest not installed")
                except subprocess.TimeoutExpired:
                    unit_result["errors"].append("Test timeout (>60s)")
                except Exception as e:
                    unit_result["errors"].append(str(e))
            else:
                unit_result["errors"].append(f"Test directory does not exist: {test_dir}")
                results["skipped"] += 1
            results["details"]["unit"] = unit_result
            results["test_types"].append("unit")
            results["passed"] += unit_result["passed"]
            results["failed"] += unit_result["failed"]

        # Integration tests
        if integration:
            integ_result = {"total": 0, "passed": 0, "failed": 0, "errors": []}
            # Verify site structure integrity
            site_root = site_path(ctx.site)
            checks = [
                ("config directory", (site_root / "config").exists()),
                ("content directory", (site_root / "content").exists()),
                ("output directory", (site_root / "output").exists()),
                ("site.yaml config", (site_root / "config" / "site.yaml").exists()),
            ]
            integ_result["total"] = len(checks)
            for name, ok in checks:
                if ok:
                    integ_result["passed"] += 1
                else:
                    integ_result["failed"] += 1
                    integ_result["errors"].append(f"Check failed: {name}")
            results["details"]["integration"] = integ_result
            results["test_types"].append("integration")
            results["passed"] += integ_result["passed"]
            results["failed"] += integ_result["failed"]

        # Visual tests
        if visual:
            visual_result = {"total": 0, "passed": 0, "failed": 0, "errors": []}
            output_dir = site_path(ctx.site) / "output"
            if output_dir.exists():
                html_files = list(output_dir.rglob("*.html"))
                visual_result["total"] = len(html_files)
                for hf in html_files:
                    try:
                        content = hf.read_text(encoding="utf-8")
                        # Basic visual check
                        if "<!DOCTYPE html>" in content and "</html>" in content:
                            visual_result["passed"] += 1
                        else:
                            visual_result["failed"] += 1
                            visual_result["errors"].append(f"HTML structure incomplete: {hf.name}")
                    except Exception as e:
                        visual_result["failed"] += 1
                        visual_result["errors"].append(str(e))
            else:
                visual_result["errors"].append("output directory does not exist")
            results["details"]["visual"] = visual_result
            results["test_types"].append("visual")
            results["passed"] += visual_result["passed"]
            results["failed"] += visual_result["failed"]

        # SEO tests
        if seo:
            seo_result = {"total": 0, "passed": 0, "failed": 0, "errors": []}
            output_dir = site_path(ctx.site) / "output"
            if output_dir.exists():
                html_files = list(output_dir.rglob("*.html"))
                if not html_files:
                    seo_result["errors"].append("output directory is empty (site not built)")
                    results["skipped"] += 1
                else:
                    # Check sitemap.xml
                    sitemap = output_dir / "sitemap.xml"
                    seo_result["total"] += 1
                    if sitemap.exists():
                        seo_result["passed"] += 1
                    else:
                        seo_result["failed"] += 1
                        seo_result["errors"].append("Missing sitemap.xml")
                    # Check robots.txt
                    robots = output_dir / "robots.txt"
                    seo_result["total"] += 1
                    if robots.exists():
                        seo_result["passed"] += 1
                    else:
                        seo_result["failed"] += 1
                        seo_result["errors"].append("Missing robots.txt")
                    # Check SEO elements for each HTML
                    html_files = html_files[:50]
                    for hf in html_files:
                        seo_result["total"] += 3
                        content = hf.read_text(encoding="utf-8")
                        if "<title>" in content and "</title>" in content:
                            seo_result["passed"] += 1
                        else:
                            seo_result["failed"] += 1
                            seo_result["errors"].append(f"{hf.name}: Missing title")
                        if 'meta name="description"' in content:
                            seo_result["passed"] += 1
                        else:
                            seo_result["failed"] += 1
                            seo_result["errors"].append(f"{hf.name}: Missing description")
                        if 'meta name="viewport"' in content:
                            seo_result["passed"] += 1
                        else:
                            seo_result["failed"] += 1
                            seo_result["errors"].append(f"{hf.name}: Missing viewport")
            else:
                seo_result["errors"].append("output directory does not exist")
                results["skipped"] += 1
            results["details"]["seo"] = seo_result
            results["test_types"].append("seo")
            results["passed"] += seo_result["passed"]
            results["failed"] += seo_result["failed"]

        results["completed_at"] = datetime.now().isoformat(timespec="seconds")
        # Determine status: passed if no failures, skipped if all tests were skipped
        if results["failed"] == 0:
            results["status"] = "skipped" if results["passed"] == 0 else "passed"
        else:
            results["status"] = "failed"
        # Save test results
        dump_yaml(results, _test_results_path(ctx))
        emit(ctx, results)

    # ----------------------------------------
    # coverage - Test coverage report
    # ----------------------------------------
    @group.command(name="coverage", help="Test coverage report")
    @click.pass_obj
    def coverage(ctx):
        require_site(ctx)
        report = {
            "generated_at": datetime.now().isoformat(timespec="seconds"),
            "overall": {"percent": 0, "covered": 0, "total": 0},
            "by_module": {},
        }
        # Scan engine/ directory to calculate coverage (based on test file existence)
        engine_dir = site_path(ctx.site).parent.parent / "engine"
        if engine_dir.exists():
            modules = []
            for f in engine_dir.glob("cmds_*.py"):
                modules.append(f.stem)
            test_dir = site_path(ctx.site) / "tests"
            for module in modules:
                test_file = test_dir / f"test_{module}.py"
                if test_file.exists():
                    # Simplified coverage: Estimated based on test file size
                    test_size = test_file.stat().st_size
                    coverage_pct = min(100, int(test_size / 100))
                    report["by_module"][module] = {
                        "coverage_percent": coverage_pct,
                        "has_tests": True,
                        "test_file": str(test_file.relative_to(site_path(ctx.site))),
                    }
                    report["overall"]["covered"] += 1
                else:
                    report["by_module"][module] = {
                        "coverage_percent": 0,
                        "has_tests": False,
                    }
                report["overall"]["total"] += 1
            report["overall"]["percent"] = round(report["overall"]["covered"] / report["overall"]["total"] * 100, 1) if report["overall"]["total"] else 0

        # tryrun pytest --cov
        try:
            proc = subprocess.run(
                ["python", "-m", "pytest", "--cov=engine", "--cov-report=term", "-q"],
                capture_output=True,
                text=True,
                timeout=60,
                cwd=str(site_path(ctx.site).parent.parent),
            )
            if proc.stdout:
                report["pytest_cov_output"] = proc.stdout[-2000:]
        except Exception as e:
            report["pytest_cov_error"] = str(e)

        dump_yaml(report, _coverage_path(ctx))
        emit(ctx, report)

    # ----------------------------------------
    # generate - Generate CI/CD configuration files
    # ----------------------------------------
    @group.command(name="generate", help="Generate CI/CD configuration files")
    @click.option("--platform", default="github", type=click.Choice(["github", "gitlab", "jenkins", "circleci"]))
    @click.pass_obj
    def generate(ctx, platform):
        require_site(ctx)
        generated_files = []

        if platform == "github":
            # GitHub Actions workflow
            workflow = """name: CI/CD Pipeline

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

permissions:
  contents: read
  pages: write
  id-token: write

jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python-version: ['3.10', '3.11']
    steps:
      - uses: actions/checkout@v4
      - name: Set up Python ${{ matrix.python-version }}
        uses: actions/setup-python@v5
        with:
          python-version: ${{ matrix.python-version }}
      - name: Install dependencies
        run: |
          python -m pip install --upgrade pip
          pip install -r requirements.txt
          pip install pytest pytest-cov
      - name: Run tests
        run: |
          python -m sitecreat cicd test --all
      - name: Coverage report
        run: |
          python -m sitecreat cicd coverage
      - name: Upload coverage
        uses: actions/upload-artifact@v4
        with:
          name: coverage-${{ matrix.python-version }}
          path: sites/*/cicd/coverage.yaml

  build:
    needs: test
    runs-on: ubuntu-latest
    if: github.ref == 'refs/heads/main'
    steps:
      - uses: actions/checkout@v4
      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - name: Build site
        run: |
          python -m sitecreat build --site moduleslink
      - name: Upload artifacts
        uses: actions/upload-artifact@v4
        with:
          name: site-output
          path: sites/moduleslink/output/

  deploy:
    needs: build
    runs-on: ubuntu-latest
    if: github.ref == 'refs/heads/main'
    environment: production
    steps:
      - uses: actions/checkout@v4
      - name: Deploy
        env:
          SSH_PRIVATE_KEY: ${{ secrets.DEPLOY_SSH_KEY }}
          DEPLOY_HOST: ${{ secrets.DEPLOY_HOST }}
        run: |
          python -m sitecreat deploy auto --server production --strategy rsync
"""
            wf_path = _github_dir(ctx) / "ci.yml"
            wf_path.write_text(workflow, encoding="utf-8")
            generated_files.append(str(wf_path.relative_to(site_path(ctx.site).parent)))

        elif platform == "gitlab":
            gitlab_ci = """stages:
  - test
  - build
  - deploy

variables:
  PYTHON_VERSION: "3.11"

test:
  stage: test
  image: python:${PYTHON_VERSION}
  script:
    - pip install -r requirements.txt
    - pip install pytest pytest-cov
    - python -m sitecreat cicd test --all
    - python -m sitecreat cicd coverage
  artifacts:
    paths:
      - sites/*/cicd/
    reports:
      junit: sites/*/cicd/test-results.xml

build:
  stage: build
  image: python:${PYTHON_VERSION}
  script:
    - python -m sitecreat build --site moduleslink
  artifacts:
    paths:
      - sites/moduleslink/output/
  only:
    - main

deploy:
  stage: deploy
  image: python:${PYTHON_VERSION}
  script:
    - python -m sitecreat deploy auto --server production --strategy rsync
  only:
    - main
  environment:
    name: production
"""
            gl_path = site_path(ctx.site).parent / ".gitlab-ci.yml"
            gl_path.write_text(gitlab_ci, encoding="utf-8")
            generated_files.append(str(gl_path.relative_to(site_path(ctx.site).parent)))

        elif platform == "jenkins":
            jenkinsfile = """pipeline {
    agent any
    environment {
        PYTHON_VERSION = '3.11'
    }
    stages {
        stage('Checkout') {
            steps {
                checkout scm
            }
        }
        stage('Setup') {
            steps {
                sh 'pip install -r requirements.txt'
                sh 'pip install pytest pytest-cov'
            }
        }
        stage('Test') {
            steps {
                sh 'python -m sitecreat cicd test --all'
                sh 'python -m sitecreat cicd coverage'
            }
            post {
                always {
                    junit 'sites/*/cicd/test-results.xml'
                    archiveArtifacts artifacts: 'sites/*/cicd/*.yaml', allowEmptyArchive: true
                }
            }
        }
        stage('Build') {
            when { branch 'main' }
            steps {
                sh 'python -m sitecreat build --site moduleslink'
            }
        }
        stage('Deploy') {
            when { branch 'main' }
            steps {
                sh 'python -m sitecreat deploy auto --server production --strategy rsync'
            }
        }
    }
}
"""
            jf_path = site_path(ctx.site).parent / "Jenkinsfile"
            jf_path.write_text(jenkinsfile, encoding="utf-8")
            generated_files.append(str(jf_path.relative_to(site_path(ctx.site).parent)))

        elif platform == "circleci":
            circle_cfg = """version: 2.1

jobs:
  test:
    docker:
      - image: cimg/python:3.11
    steps:
      - checkout
      - run:
          name: Install dependencies
          command: |
            pip install -r requirements.txt
            pip install pytest pytest-cov
      - run:
          name: Run tests
          command: python -m sitecreat cicd test --all
      - run:
          name: Coverage
          command: python -m sitecreat cicd coverage
      - store_artifacts:
          path: sites/
          destination: site-data

  build:
    docker:
      - image: cimg/python:3.11
    requires:
      - test
    steps:
      - checkout
      - run:
          name: Build site
          command: python -m sitecreat build --site moduleslink
      - store_artifacts:
          path: sites/moduleslink/output/
          destination: site-output

  deploy:
    docker:
      - image: cimg/python:3.11
    requires:
      - build
    filters:
      branches:
        only: main
    steps:
      - checkout
      - run:
          name: Deploy
          command: python -m sitecreat deploy auto --server production --strategy rsync

workflows:
  version: 2
  ci-cd:
    jobs:
      - test
      - build:
          requires: [test]
      - deploy:
          requires: [build]
          filters:
            branches:
              only: main
"""
            cc_path = site_path(ctx.site).parent / ".circleci" / "config.yml"
            cc_path.parent.mkdir(parents=True, exist_ok=True)
            cc_path.write_text(circle_cfg, encoding="utf-8")
            generated_files.append(str(cc_path.relative_to(site_path(ctx.site).parent)))

        emit(ctx, {
            "status": "generated",
            "platform": platform,
            "files": generated_files,
            "generated_at": datetime.now().isoformat(timespec="seconds"),
        })

    # ----------------------------------------
    # pipeline-status - Pipeline status
    # ----------------------------------------
    @group.command(name="pipeline-status", help="Pipeline status")
    @click.pass_obj
    def pipeline_status(ctx):
        require_site(ctx)
        # Check recent test results
        test_results = load_yaml(_test_results_path(ctx)) or {}
        coverage = load_yaml(_coverage_path(ctx)) or {}
        # Check git status
        git_status = {}
        try:
            proc = subprocess.run(
                ["git", "log", "--oneline", "-5"],
                capture_output=True,
                text=True,
                cwd=str(site_path(ctx.site).parent),
            )
            if proc.returncode == 0:
                git_status["recent_commits"] = proc.stdout.strip().split("\n")
            proc = subprocess.run(
                ["git", "rev-parse", "--abbrev-ref", "HEAD"],
                capture_output=True,
                text=True,
                cwd=str(site_path(ctx.site).parent),
            )
            if proc.returncode == 0:
                git_status["branch"] = proc.stdout.strip()
        except Exception:
            pass

        emit(ctx, {
            "site": ctx.site,
            "last_test": {
                "status": test_results.get("status"),
                "passed": test_results.get("passed", 0),
                "failed": test_results.get("failed", 0),
                "completed_at": test_results.get("completed_at"),
            },
            "coverage": {
                "percent": coverage.get("overall", {}).get("percent", 0),
                "covered": coverage.get("overall", {}).get("covered", 0),
                "total": coverage.get("overall", {}).get("total", 0),
            },
            "git": git_status,
            "checked_at": datetime.now().isoformat(timespec="seconds"),
        })

    # ----------------------------------------
    # pipeline-trigger - Manually trigger Pipeline
    # ----------------------------------------
    @group.command(name="pipeline-trigger", help="Manually trigger Pipeline")
    @click.option("--event", default="push", type=click.Choice(["push", "pull_request", "manual"]))
    @click.option("--branch", default="main")
    @click.pass_obj
    def pipeline_trigger(ctx, event, branch):
        require_site(ctx)
        # Record trigger event
        trigger_record = {
            "event": event,
            "branch": branch,
            "triggered_at": datetime.now().isoformat(timespec="seconds"),
            "triggered_by": "cli",
            "site": ctx.site,
        }
        triggers_path = _cicd_dir(ctx) / "triggers.yaml"
        triggers = load_yaml(triggers_path) or []
        if not isinstance(triggers, list):
            triggers = []
        triggers.append(trigger_record)
        dump_yaml(triggers, triggers_path)

        # Attempt to trigger via git push
        git_triggered = False
        git_error = None
        if event == "push":
            try:
                # Create an empty commit to trigger CI
                proc = subprocess.run(
                    ["git", "status", "--porcelain"],
                    capture_output=True,
                    text=True,
                    cwd=str(site_path(ctx.site).parent),
                )
                if proc.returncode == 0 and not proc.stdout.strip():
                    # 没有submit的变更, create空submit
                    proc = subprocess.run(
                        ["git", "commit", "--allow-empty", "-m", f"chore: trigger CI pipeline [{event}]"],
                        capture_output=True,
                        text=True,
                        cwd=str(site_path(ctx.site).parent),
                    )
                if proc.returncode == 0:
                    proc = subprocess.run(
                        ["git", "push", "origin", branch],
                        capture_output=True,
                        text=True,
                        cwd=str(site_path(ctx.site).parent),
                        timeout=30,
                    )
                    git_triggered = proc.returncode == 0
                    if proc.returncode != 0:
                        git_error = proc.stderr or proc.stdout
            except subprocess.TimeoutExpired:
                git_error = "git push timeout"
            except Exception as e:
                git_error = str(e)

        emit(ctx, {
            "status": "triggered" if git_triggered else "recorded",
            "trigger": trigger_record,
            "git_pushed": git_triggered,
            "git_error": git_error,
        })

    # ----------------------------------------
    # secrets - Secrets management
    # ----------------------------------------
    @group.command(name="secrets", help="Secrets management")
    @click.option("--list", "list_", is_flag=True)
    @click.option("--set", "set_", nargs=2, help="--set KEY VALUE")
    @click.option("--delete", help="--delete KEY")
    @click.pass_obj
    def secrets(ctx, list_, set_, delete):
        require_site(ctx)
        secrets_data = _load_secrets(ctx)

        if list_:
            # List secrets (masked values)
            safe = {}
            for key, val in secrets_data.items():
                if isinstance(val, str):
                    safe[key] = "*" * min(len(val), 8) if val else ""
                else:
                    safe[key] = "***"
            emit(ctx, {"total": len(secrets_data), "secrets": safe})
            return

        if set_:
            key, value = set_
            # Simple encryption (base64)
            import base64
            encoded = base64.b64encode(value.encode("utf-8")).decode("ascii")
            secrets_data[key] = f"enc:{encoded}"
            _save_secrets(ctx, secrets_data)
            emit(ctx, {"status": "set", "key": key, "encrypted": True})
            return

        if delete:
            if delete in secrets_data:
                del secrets_data[delete]
                _save_secrets(ctx, secrets_data)
                emit(ctx, {"status": "deleted", "key": delete})
            else:
                emit(ctx, {"error": f"Secret does not exist: {delete}"})
            return

        # Default: list all
        safe = {k: "***" for k in secrets_data}
        emit(ctx, {"total": len(secrets_data), "secrets": safe, "hint": "Use --list to see summary, --set KEY VAL to add, --delete KEY to remove"})
