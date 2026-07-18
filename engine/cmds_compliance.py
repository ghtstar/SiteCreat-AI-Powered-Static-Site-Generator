"""engine/cmds_compliance.py — compliance command group

Compliance checks: GDPR/CCPA/PIPL compliance, PII scanning, robots.txt verification
"""

from __future__ import annotations

import click
import re
import yaml

from .cmds_base import emit, make_group, opt, require_site
from .core.utils import site_path, info, error, success, warn


def register(cli, Ctx, pass_ctx):
    group = make_group(cli, "compliance", "Compliance Check")

    @group.command(name="check", help="Full compliance check")
    @click.option("--robots", is_flag=True, help="Check robots.txt")
    @click.option("--copyright", is_flag=True, help="Check copyright info")
    @click.option("--privacy", is_flag=True, help="Check privacy policy")
    @click.option("--all", "all_", is_flag=True, help="Check all")
    @click.option("--url", help="Specify URL to check")
    @click.pass_obj
    def check(ctx, robots, copyright, privacy, all_, url):
        require_site(ctx)
        output_dir = site_path(ctx.site) / "output"
        if not output_dir.exists():
            error("Output directory does not exist, please run build first")
            raise click.exceptions.Exit(1)

        checks = {}
        if all_ or robots:
            checks["robots"] = _check_robots(output_dir)
        if all_ or copyright:
            checks["copyright"] = _check_copyright(output_dir)
        if all_ or privacy:
            checks["privacy"] = _check_privacy(output_dir)

        summary = {"passed": sum(c.get("passed", 0) for c in checks.values()),
                   "failed": sum(c.get("failed", 0) for c in checks.values()),
                   "warnings": sum(c.get("warnings", 0) for c in checks.values())}

        emit(ctx, {"checks": checks, "summary": summary})

    @group.command(name="pii", help="PII detection")
    @click.option("--scan", is_flag=True, help="Scan output directory")
    @click.pass_obj
    def pii(ctx, scan):
        require_site(ctx)
        output_dir = site_path(ctx.site) / "output"
        if not output_dir.exists():
            error("Output directory does not exist, please run build first")
            raise click.exceptions.Exit(1)

        results = _scan_pii(output_dir)
        emit(ctx, {"checks": {"pii": results}, "summary": {"passed": results["passed"], "failed": results["failed"], "warnings": results["warnings"]}})

    @group.command(name="verify", help="Information verification")
    @click.option("--info", is_flag=True, help="Verify website information")
    @click.pass_obj
    def verify(ctx, info):
        require_site(ctx)
        output_dir = site_path(ctx.site) / "output"
        if not output_dir.exists():
            error("Output directory does not exist, please run build first")
            raise click.exceptions.Exit(1)

        results = _verify_info(output_dir)
        emit(ctx, {"checks": {"info": results}, "summary": {"passed": results["passed"], "failed": results["failed"], "warnings": results["warnings"]}})

    @group.command(name="credibility", help="Credibility scoring")
    @click.option("--score", is_flag=True, help="Calculate credibility score")
    @click.option("--content", help="Content path")
    @click.pass_obj
    def credibility(ctx, score, content):
        require_site(ctx)
        output_dir = site_path(ctx.site) / "output"
        if not output_dir.exists():
            error("Output directory does not exist, please run build first")
            raise click.exceptions.Exit(1)

        results = _credibility_score(output_dir)
        emit(ctx, {"checks": {"credibility": results}, "summary": {"passed": results["passed"], "failed": results["failed"], "warnings": results["warnings"]}})

    @group.command(name="audit-log", help="View compliance audit log")
    @click.option("--show", is_flag=True, help="Show log")
    @click.pass_obj
    def audit_log(ctx, show):
        require_site(ctx)
        emit(ctx, {"status": "audit_log", "message": "Compliance audit log feature in development", "logs": []})

    @group.command(name="report", help="Compliance report")
    @click.pass_obj
    def report(ctx):
        require_site(ctx)
        output_dir = site_path(ctx.site) / "output"
        if not output_dir.exists():
            error("Output directory does not exist, please run build first")
            raise click.exceptions.Exit(1)

        results = _generate_compliance_report(output_dir)
        emit(ctx, {"report": results})


def _check_robots(output_dir):
    issues = []
    warnings = []
    passed = 0

    robots_file = output_dir / "robots.txt"
    if robots_file.exists():
        content = robots_file.read_text(encoding="utf-8")
        if "User-agent:" in content:
            passed += 1
        else:
            issues.append("robots.txt: Missing User-agent directive")

        if "Sitemap:" in content:
            passed += 1
        else:
            warnings.append("robots.txt: Suggest adding Sitemap directive")

        if "Disallow:" in content:
            passed += 1
    else:
        issues.append("robots.txt: File does not exist")

    return {"passed": passed, "failed": len(issues), "warnings": len(warnings), "issues": issues, "warnings_list": warnings}


def _check_copyright(output_dir):
    issues = []
    warnings = []
    passed = 0

    for html_file in output_dir.rglob("*.html"):
        content = html_file.read_text(encoding="utf-8")
        if re.search(r'copyright|©|Copyright', content, re.IGNORECASE):
            passed += 1
        else:
            warnings.append(f"{html_file}: Missing copyright information")

    return {"passed": passed, "failed": len(issues), "warnings": len(warnings), "issues": issues, "warnings_list": warnings}


def _check_privacy(output_dir):
    issues = []
    warnings = []
    passed = 0

    privacy_pages = ["privacy", "privacy-policy", "privacy_policy", "privacy/policy"]
    found_privacy = False

    for html_file in output_dir.rglob("*.html"):
        rel_path = str(html_file.relative_to(output_dir))
        for page in privacy_pages:
            if page in rel_path.lower():
                found_privacy = True
                passed += 1
                break

    if not found_privacy:
        warnings.append("Privacy policy page does not exist, consider creating /privacy page")

    cookie_banner_patterns = ["cookie", "gdpr", "ccpa", "cookie-banner", "cookie-consent"]
    for html_file in output_dir.rglob("*.html"):
        content = html_file.read_text(encoding="utf-8")
        if any(pattern in content.lower() for pattern in cookie_banner_patterns):
            passed += 1
        else:
            warnings.append(f"{html_file}: Missing cookie banner/consent notice")

    return {"passed": passed, "failed": len(issues), "warnings": len(warnings), "issues": issues, "warnings_list": warnings}


def _scan_pii(output_dir):
    issues = []
    warnings = []
    passed = 0

    patterns = {
        "email": r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}',
        "phone": r'(\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}',
        "ip": r'\b(?:\d{1,3}\.){3}\d{1,3}\b',
        "ssn": r'\b\d{3}-\d{2}-\d{4}\b',
        "credit_card": r'\b(?:\d{4}[- ]?){3}\d{4}\b',
    }

    for html_file in output_dir.rglob("*.html"):
        content = html_file.read_text(encoding="utf-8")
        for pii_type, pattern in patterns.items():
            matches = re.findall(pattern, content)
            if matches:
                warnings.append(f"{html_file}: Found {pii_type} data: {', '.join(matches[:3])}")
        passed += 1

    return {"passed": passed, "failed": len(issues), "warnings": len(warnings), "issues": issues, "warnings_list": warnings}


def _verify_info(output_dir):
    issues = []
    warnings = []
    passed = 0

    for html_file in output_dir.rglob("*.html"):
        content = html_file.read_text(encoding="utf-8")

        if '<title>' in content and '</title>' in content:
            passed += 1
        else:
            issues.append(f"{html_file}: Missing title")

        if '<meta name="description"' in content:
            passed += 1
        else:
            warnings.append(f"{html_file}: Missing description")

        if '<html' in content.lower() and 'lang=' in content.lower():
            passed += 1
        else:
            warnings.append(f"{html_file}: Missing language attribute")

    return {"passed": passed, "failed": len(issues), "warnings": len(warnings), "issues": issues, "warnings_list": warnings}


def _credibility_score(output_dir):
    issues = []
    warnings = []
    passed = 0
    score = 0

    for html_file in output_dir.rglob("*.html"):
        content = html_file.read_text(encoding="utf-8")

        if '<title>' in content:
            score += 10
            passed += 1

        if '<meta name="description"' in content:
            score += 10
            passed += 1

        if 'https://' in content:
            score += 15
            passed += 1

        if re.search(r'copyright|©', content, re.IGNORECASE):
            score += 10
            passed += 1

        if re.search(r'(about|contact)\.html', str(html_file)):
            score += 15
            passed += 1

    max_score = 60
    normalized_score = min(100, int(score / max_score * 100))

    return {"passed": passed, "failed": len(issues), "warnings": len(warnings), "score": normalized_score, "issues": issues, "warnings_list": warnings}


def _generate_compliance_report(output_dir):
    report = {
        "sections": [],
        "overall_score": 0,
    }

    robots = _check_robots(output_dir)
    copyright = _check_copyright(output_dir)
    privacy = _check_privacy(output_dir)
    pii = _scan_pii(output_dir)
    info = _verify_info(output_dir)
    credibility = _credibility_score(output_dir)

    report["sections"] = [
        {"name": "robots.txt", "results": robots},
        {"name": "copyright", "results": copyright},
        {"name": "privacy", "results": privacy},
        {"name": "pii", "results": pii},
        {"name": "info", "results": info},
        {"name": "credibility", "results": credibility},
    ]

    total_passed = sum(s["results"]["passed"] for s in report["sections"])
    total_checks = sum(s["results"]["passed"] + s["results"]["failed"] + s["results"]["warnings"] for s in report["sections"])
    report["overall_score"] = int(total_passed / max(total_checks, 1) * 100)

    return report