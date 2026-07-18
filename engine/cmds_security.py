"""engine/cmds_security.py — security command group

Security audit and scanning: vulnerability detection, PII leakage, configuration security
"""

from __future__ import annotations

import click
import re
import os

from .cmds_base import emit, make_group, require_site
from .core.utils import site_path, info, error, success, warn


def register(cli, Ctx, pass_ctx):
    group = make_group(cli, "security", "Security audit and scanning")

    @group.command(name="audit", help="Security audit")
    @click.pass_obj
    def security_audit(ctx):
        require_site(ctx)
        output_dir = site_path(ctx.site) / "output"
        if not output_dir.exists():
            error("Output directory does not exist, please run build first")
            raise click.exceptions.Exit(1)
        results = _security_audit(output_dir)
        emit(ctx, {"checks": results, "summary": {"passed": results["passed"], "failed": results["failed"], "warnings": results["warnings"]}})

    @group.command(name="scan", help="Security scan")
    @click.option("--target", default="all", type=click.Choice(["all", "pii", "secrets", "xss", "config"]))
    @click.pass_obj
    def security_scan(ctx, target):
        require_site(ctx)
        output_dir = site_path(ctx.site) / "output"
        if not output_dir.exists():
            error("Output directory does not exist, please run build first")
            raise click.exceptions.Exit(1)
        results = _security_scan(output_dir, target)
        emit(ctx, {"target": target, "checks": results, "summary": {"passed": results["passed"], "failed": results["failed"], "warnings": results["warnings"]}})

    @group.command(name="check", help="Security check")
    @click.pass_obj
    def security_check(ctx):
        require_site(ctx)
        output_dir = site_path(ctx.site) / "output"
        if not output_dir.exists():
            error("Output directory does not exist, please run build first")
            raise click.exceptions.Exit(1)
        results = _security_check(output_dir)
        emit(ctx, {"checks": results, "summary": {"passed": results["passed"], "failed": results["failed"], "warnings": results["warnings"]}})


def _security_audit(output_dir):
    issues = []
    warnings = []
    passed = 0

    for html_file in output_dir.rglob("*.html"):
        content = html_file.read_text(encoding="utf-8")

        if 'window.location.href' in content:
            warnings.append(f"{html_file}: Using window.location.href, potential redirect security risk")

        if 'eval(' in content:
            issues.append(f"{html_file}: Found eval() call, code injection risk")
        else:
            passed += 1

        if 'innerHTML' in content:
            warnings.append(f"{html_file}: Using innerHTML, potential XSS risk")

        if 'document.write(' in content:
            warnings.append(f"{html_file}: Using document.write(), potential security risk")

    for file in output_dir.rglob("*"):
        if file.is_file():
            filename = file.name.lower()
            if any(keyword in filename for keyword in [".env", ".key", ".pem", ".crt", ".json"]):
                if "config" not in str(file).lower():
                    warnings.append(f"{file}: Sensitive file may be exposed in output directory")

    return {"passed": passed, "failed": len(issues), "warnings": len(warnings), "issues": issues, "warnings_list": warnings}


def _security_scan(output_dir, target):
    issues = []
    warnings = []
    passed = 0

    if target == "all" or target == "pii":
        for html_file in output_dir.rglob("*.html"):
            content = html_file.read_text(encoding="utf-8")
            email_pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
            phone_pattern = r'(\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}'
            ip_pattern = r'\b(?:\d{1,3}\.){3}\d{1,3}\b'

            emails = re.findall(email_pattern, content)
            phones = re.findall(phone_pattern, content)
            ips = re.findall(ip_pattern, content)

            if emails:
                warnings.append(f"{html_file}: Found email addresses: {', '.join(emails[:3])}")
            if phones:
                warnings.append(f"{html_file}: Found phone numbers: {', '.join(phones[:3])}")
            if ips:
                warnings.append(f"{html_file}: Found IP addresses: {', '.join(ips[:3])}")
            passed += 1

    if target == "all" or target == "secrets":
        for file in output_dir.rglob("*.{html,js,css,json}"):
            content = file.read_text(encoding="utf-8")
            api_key_pattern = r'(?:api[_-]?key|api[_-]?secret|secret[_-]?key)\s*[:=]\s*["\']?[a-zA-Z0-9]{20,}["\']?'
            token_pattern = r'(?:token|access[_-]?token|auth[_-]?token)\s*[:=]\s*["\']?[a-zA-Z0-9._-]{30,}["\']?'

            api_keys = re.findall(api_key_pattern, content, re.IGNORECASE)
            tokens = re.findall(token_pattern, content, re.IGNORECASE)

            if api_keys:
                issues.append(f"{file}: Possible API Key exposure")
            if tokens:
                issues.append(f"{file}: Possible Token exposure")
            passed += 1

    if target == "all" or target == "xss":
        for html_file in output_dir.rglob("*.html"):
            content = html_file.read_text(encoding="utf-8")
            xss_patterns = [
                r'<script[^>]*>[^<]*</script>',
                r'on\w+\s*=\s*["\'][^"\']*["\']',
                r'javascript:',
            ]
            for pattern in xss_patterns:
                if re.search(pattern, content, re.IGNORECASE):
                    warnings.append(f"{html_file}: Possible XSS vulnerability pattern")
            passed += 1

    if target == "all" or target == "config":
        config_dir = output_dir.parent / "config"
        if config_dir.exists():
            for cfg_file in config_dir.rglob("*.yaml"):
                content = cfg_file.read_text(encoding="utf-8")
                if re.search(r'api[_-]?key\s*:', content, re.IGNORECASE):
                    if os.stat(cfg_file).st_mode & 0o077:
                        issues.append(f"{cfg_file}: Config file permissions too permissive, may expose sensitive information")
                    passed += 1

    return {"passed": passed, "failed": len(issues), "warnings": len(warnings), "issues": issues, "warnings_list": warnings}


def _security_check(output_dir):
    issues = []
    warnings = []
    passed = 0

    ssl_pattern = r'https://'
    for html_file in output_dir.rglob("*.html"):
        content = html_file.read_text(encoding="utf-8")
        if ssl_pattern in content:
            passed += 1
        else:
            warnings.append(f"{html_file}: Not using HTTPS")

    csp_pattern = r'Content-Security-Policy'
    for html_file in output_dir.rglob("*.html"):
        content = html_file.read_text(encoding="utf-8")
        if csp_pattern in content:
            passed += 1
        else:
            warnings.append(f"{html_file}: Missing Content-Security-Policy")

    x_frame_pattern = r'X-Frame-Options'
    for html_file in output_dir.rglob("*.html"):
        content = html_file.read_text(encoding="utf-8")
        if x_frame_pattern in content:
            passed += 1
        else:
            warnings.append(f"{html_file}: Missing X-Frame-Options")

    return {"passed": passed, "failed": len(issues), "warnings": len(warnings), "issues": issues, "warnings_list": warnings}