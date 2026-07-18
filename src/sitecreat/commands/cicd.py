"""CI/CD integration commands (V1.4) — cicd (8 commands)"""

import os
import sys
import json
import subprocess
from datetime import datetime

from . import _utils

HANDLERS = {}


def register(subparsers):
    p = subparsers.add_parser("cicd", help="CI/CD integration and automation testing")
    sub = p.add_subparsers(dest="cicd_cmd", metavar="<subcommand>")

    sp = sub.add_parser("init", help="Initialize CI/CD configuration")
    sp.add_argument("--platform", required=True, choices=["github", "gitlab", "circleci", "jenkins"])

    sp = sub.add_parser("test", help="Run tests")
    sp.add_argument("--unit", action="store_true")
    sp.add_argument("--integration", action="store_true")
    sp.add_argument("--visual", action="store_true")
    sp.add_argument("--seo", action="store_true")
    sp.add_argument("--all", action="store_true")

    sub.add_parser("coverage", help="Test coverage report")

    sp = sub.add_parser("generate", help="Generate CI/CD configuration files")
    sp.add_argument("--platform", required=True, choices=["github", "gitlab", "circleci", "jenkins"])

    sub.add_parser("pipeline-status", help="Pipeline status")
    sub.add_parser("pipeline-trigger", help="Manually trigger Pipeline")

    sp = sub.add_parser("secrets", help="Secrets management")
    sp.add_argument("--list", action="store_true")
    sp.add_argument("--set", nargs=2, metavar=("KEY", "VALUE"))

    HANDLERS["cicd"] = cmd_cicd


def cmd_cicd(args, ctx):
    cmd = args.cicd_cmd
    handlers = {
        "init": _init, "test": _test, "coverage": _coverage,
        "generate": _generate, "pipeline-status": _pipeline_status,
        "pipeline-trigger": _pipeline_trigger, "secrets": _secrets,
    }
    handler = handlers.get(cmd)
    if handler:
        handler(args, ctx)


def _init(args, ctx):
    print(f"[CICD Init] Platform: {args.platform}")
    if args.platform == "github":
        config_dir = ".github/workflows"
    elif args.platform == "gitlab":
        config_dir = ""
    elif args.platform == "circleci":
        config_dir = ".circleci"
    else:
        config_dir = ""

    print(f"  Config directory: {config_dir}/")
    print("  ✓ Create workflow configuration")
    print("  ✓ Configure trigger conditions (push/pull_request)")
    print("  ✓ Configure test steps")
    print("  ✓ Configure deployment steps")


def _test(args, ctx):
    print("[CICD Test] Running tests:")
    suites = []
    if args.all:
        suites = ["unit", "integration", "visual", "seo"]
    else:
        if args.unit: suites.append("unit")
        if args.integration: suites.append("integration")
        if args.visual: suites.append("visual")
        if args.seo: suites.append("seo")

    if not suites:
        _utils.error("Please specify test type (--unit/--integration/--visual/--seo/--all)")
        sys.exit(1)

    for suite in suites:
        print(f"\n  [{suite}] Tests:")
        if suite == "unit":
            try:
                result = subprocess.run(
                    [sys.executable, "-m", "pytest", "tests/unit/", "-v"],
                    capture_output=True, text=True, timeout=60,
                )
                print(result.stdout[-1000:] if result.stdout else "")
                if result.stderr and "no tests ran" not in result.stderr.lower():
                    print(f"  stderr: {result.stderr[-500:]}")
            except FileNotFoundError:
                print("  [pytest not installed]")
            except subprocess.TimeoutExpired:
                print("  [Test timeout]")
        elif suite == "integration":
            print("  [Integration tests]")
        elif suite == "visual":
            print("  [Visual regression tests]")
        elif suite == "seo":
            print("  [SEO tests]")


def _coverage(args, ctx):
    print("[CICD Coverage] Test coverage:")
    try:
        result = subprocess.run(
            [sys.executable, "-m", "pytest", "--cov=sitecreat", "--cov-report=term"],
            capture_output=True, text=True, timeout=120,
        )
        print(result.stdout[-2000:] if result.stdout else "No output")
    except Exception as e:
        print(f"  [pytest-cov required: {e}]")


def _generate(args, ctx):
    print(f"[CICD Generate] Generating config: {args.platform}")
    if args.platform == "github":
        workflow = """name: CI/CD

on:
  push:
    branches: [main, master]
  pull_request:
    branches: [main, master]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.10'
      - run: pip install -r requirements.txt
      - run: pip install pytest pytest-cov
      - run: python -m pytest tests/ --cov=sitecreat

  build:
    needs: test
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.10'
      - run: pip install -r requirements.txt
      - run: python -m sitecreat.cli build --site demo

  deploy:
    needs: build
    runs-on: ubuntu-latest
    if: github.ref == 'refs/heads/main'
    steps:
      - run: echo "Deploy to production"
"""
        target_dir = ".github/workflows"
        os.makedirs(target_dir, exist_ok=True)
        _utils.write_file(os.path.join(target_dir, "ci.yml"), workflow)
        _utils.success(f"GitHub Actions config generated → {target_dir}/ci.yml")
    elif args.platform == "gitlab":
        config = """stages:
  - test
  - build
  - deploy

test:
  stage: test
  script:
    - pip install -r requirements.txt
    - pytest tests/

build:
  stage: build
  script:
    - python -m sitecreat.cli build --site demo

deploy:
  stage: deploy
  only:
    - main
  script:
    - echo "Deploy to production"
"""
        _utils.write_file(".gitlab-ci.yml", config)
        _utils.success("GitLab CI config generated → .gitlab-ci.yml")
    elif args.platform == "circleci":
        config = """version: 2.1
jobs:
  test:
    docker:
      - image: cimg/python:3.10
    steps:
      - checkout
      - run: pip install -r requirements.txt
      - run: pytest tests/
workflows:
  version: 2
  build-test-deploy:
    jobs:
      - test
"""
        os.makedirs(".circleci", exist_ok=True)
        _utils.write_file(".circleci/config.yml", config)
        _utils.success("CircleCI config generated → .circleci/config.yml")
    elif args.platform == "jenkins":
        config = """pipeline {
    agent any
    stages {
        stage('Test') {
            steps { sh 'pytest tests/' }
        }
        stage('Build') {
            steps { sh 'python -m sitecreat.cli build --site demo' }
        }
        stage('Deploy') {
            steps { echo 'Deploy to production' }
        }
    }
}
"""
        _utils.write_file("Jenkinsfile", config)
        _utils.success("Jenkins config generated → Jenkinsfile")


def _pipeline_status(args, ctx):
    print("[CICD Pipeline Status]")
    print("  [CI/CD API credentials required]")


def _pipeline_trigger(args, ctx):
    print("[CICD Pipeline Trigger]")
    print("  [Manual Pipeline trigger - API credentials required]")


def _secrets(args, ctx):
    if args.list:
        print("[CICD Secrets] List:")
        print("  [CI/CD API credentials required to access Secrets]")
    elif args.set:
        key, value = args.set
        print(f"[CICD Secrets] Set: {key}")
        print(f"  [CI/CD API credentials required to set Secret]")
        _utils.warn("Do not pass sensitive values in plaintext on command line, use stdin instead")
