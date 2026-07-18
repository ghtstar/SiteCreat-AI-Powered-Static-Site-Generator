#!/usr/bin/env python3
"""全面testallcommand组和command"""

import subprocess
import json
import sys
import os
import time

os.chdir(os.path.dirname(os.path.dirname(__file__)))

TEST_SITE = 'moduleslink'
TIMESTAMP = str(int(time.time()))
TEST_ID = f"test-{TIMESTAMP}"

command_groups = [
    {'name': 'affiliate', 'commands': [
        ["partner-add", "--name", TEST_ID, "--type", "test"],
        ["partner-list"],
        ["partner-link", "--id", TEST_ID],
        ["commission"],
        ["payout", "--partner", TEST_ID, "--amount", "100"],
        ["kol-campaign", "--kol-id", TEST_ID, "--product", TEST_ID],
        ["dashboard"],
    ]},
    {'name': 'ai', 'commands': [
        ["list-models"],
        ["test", "--model", "gpt-4o"],
        ["health"],
        ["cost"],
        ["budget"],
        ["fallback"],
        ["provider"],
        ["models"],
    ]},
    {'name': 'audit', 'commands': [
        ["list"],
        ["export", "--format", "json"],
        ["stats"],
        ["search"],
    ]},
    {'name': 'backlink', 'commands': [
        ["audit"],
        ["monitor"],
        ["competitor", "--url", "https://www.moduleslink.com"],
        ["build"],
        ["outreach"],
        ["report"],
        ["toxic-check"],
        ["email", "--target-site", "test.com"],
        ["extract-emails", "--url", "https://www.moduleslink.com"],
        ["campaigns"],
    ]},
    {'name': 'blog', 'commands': [
        ["generate", "--title", TEST_ID, "--topic", "Technology"],
        ["list"],
    ]},
    {'name': 'browser', 'commands': [
        ["audit"],
        ["css-check"],
        ["js-check"],
        ["html-check"],
        ["screenshot", "--engine", "chrome", "--device", "desktop"],
        ["regression"],
        ["fix"],
        ["matrix"],
        ["list-engines"],
        ["cn-test"],
        ["report"],
    ]},
    {'name': 'build', 'commands': [
        ["build"],
    ]},
    {'name': 'cicd', 'commands': [
        ["init", "--platform", "github"],
        ["test"],
        ["coverage"],
        ["generate"],
        ["pipeline-status"],
        ["pipeline-trigger"],
        ["secrets"],
    ]},
    {'name': 'clean', 'commands': [
        ["clean"],
    ]},
    {'name': 'cms', 'commands': [
        ["start"],
        ["stop"],
        ["status"],
        ["user-add", "--username", TEST_ID, "--password", "test123"],
        ["user-list"],
        ["user-remove", "--username", TEST_ID],
        ["user-role", "--username", TEST_ID, "--role", "admin"],
        ["password-reset", "--username", TEST_ID, "--password", "test456"],
        ["api-keygen", "--name", TEST_ID],
        ["api-keys"],
        ["api-revoke", "--key-id", TEST_ID],
        ["roles"],
        ["permissions", "--role", "admin"],
        ["dashboard"],
        ["audit-log"],
        ["routes"],
    ]},
    {'name': 'color', 'commands': [
        ["audit"],
        ["check", "--product", TEST_ID],
        ["suggest", "--region", "us"],
        ["holiday"],
        ["generate-css"],
        ["report"],
        ["national-day"],
    ]},
    {'name': 'compliance', 'commands': [
        ["check"],
        ["pii"],
        ["verify"],
        ["credibility"],
        ["audit-log"],
        ["report"],
    ]},
    {'name': 'config', 'commands': [
        ["show"],
        ["set", "--key", "site.name", "--value", TEST_ID],
        ["get", "--key", "site.name"],
        ["credentials"],
        ["explain"],
    ]},
    {'name': 'content', 'commands': [
        ["add-product", "--slug", TEST_ID, "--title", "Test Product"],
        ["import-products", "--file", "/tmp/test.csv"],
        ["list", "--type", "product"],
        ["show", "--type", "product", "--id", TEST_ID],
        ["stats", "--type", "product"],
        ["export", "--type", "product"],
        ["edit", "--type", "product", "--id", TEST_ID],
        ["batch-update", "--type", "product", "--filter", "test", "--field", "title", "--value", "Updated"],
        ["ai-optimize", "--type", "product", "--id", TEST_ID],
        ["archive", "--type", "product", "--id", TEST_ID],
        ["delete", "--type", "product", "--id", TEST_ID],
        ["reorder", "--type", "product", "--id", TEST_ID, "--order", "1"],
        ["feature", "--type", "product", "--id", TEST_ID],
        ["config-compare", "--fields", "title"],
        ["config-selector", "--filters", "test"],
        ["add-blog", "--slug", TEST_ID, "--title", "Test Blog"],
        ["import-blog", "--file", "/tmp/test.json"],
        ["add-category", "--type", "product", "--name", TEST_ID],
        ["list-category", "--type", "product"],
        ["update-category", "--type", "product", "--id", TEST_ID, "--name", "Updated"],
        ["delete-category", "--type", "product", "--id", TEST_ID],
        ["merge-tags", "--from", "tag1", "--to", "tag2"],
        ["tag-stats", "--type", "product"],
        ["create-series", "--name", TEST_ID, "--slug", TEST_ID],
        ["add-to-series", "--slug", TEST_ID, "--post", TEST_ID],
        ["submit-review", "--type", "product", "--id", TEST_ID],
        ["approve", "--type", "product", "--id", TEST_ID],
        ["reject", "--type", "product", "--id", TEST_ID, "--reason", "test"],
        ["review-queue"],
        ["publish", "--type", "product", "--id", TEST_ID],
        ["unpublish", "--type", "product", "--id", TEST_ID],
        ["calendar", "--type", "product"],
    ]},
    {'name': 'crawl', 'commands': [
        ["fetch", "--url", "https://www.moduleslink.com"],
        ["competitor", "--url", "https://www.moduleslink.com"],
        ["stealth", "--url", "https://www.moduleslink.com"],
        ["push-adapt", "--url", "https://www.moduleslink.com"],
        ["sitemap", "--url", "https://www.moduleslink.com/sitemap.xml"],
    ]},
    {'name': 'daemon', 'commands': [
        ["start"],
        ["stop"],
        ["status"],
        ["log"],
        ["config"],
        ["restart"],
    ]},
    {'name': 'deploy', 'commands': [
        ["server-add", "--name", TEST_ID, "--host", "localhost"],
        ["server-list"],
        ["server-check", "--name", TEST_ID],
        ["server-remove", "--name", TEST_ID],
        ["server-config", "--name", TEST_ID],
        ["server-nginx", "--name", TEST_ID],
        ["server-ssl", "--name", TEST_ID],
        ["server-firewall", "--name", TEST_ID],
        ["auto", "--server", "localhost"],
        ["rollback", "--server", "localhost"],
        ["health-check", "--server", "localhost"],
        ["dns-check", "--server", "localhost"],
        ["run"],
    ]},
    {'name': 'design', 'commands': [
        ["audit"],
        ["generate"],
        ["preview"],
        ["export"],
    ]},
    {'name': 'dev', 'commands': [
        ["serve"],
        ["build"],
        ["watch"],
        ["lighthouse", "--url", "https://www.moduleslink.com"],
        ["clean"],
        ["doctor"],
    ]},
    {'name': 'distribute', 'commands': [
        ["all"],
        ["platforms", "--list", "twitter"],
        ["blog", "--slug", TEST_ID],
        ["video", "--file", "/tmp/test.mp4"],
        ["schedule", "--time", "2026-01-01"],
        ["results"],
        ["calendar"],
        ["publish", "--title", TEST_ID],
        ["engagement"],
        ["trend"],
        ["ab-test"],
        ["platform-config", "--platform", "twitter"],
    ]},
    {'name': 'fix', 'commands': [
        ["fix", "--dir", "/home/ght/tools/sitecreat/sites/moduleslink"],
    ]},
    {'name': 'forms', 'commands': [
        ["create", "--type", "contact", "--name", TEST_ID],
        ["list"],
        ["show", "--id", TEST_ID],
        ["submit", "--type", "contact"],
        ["submissions"],
        ["submission", "--id", TEST_ID],
        ["update", "--id", TEST_ID],
        ["delete", "--id", TEST_ID],
        ["export"],
        ["stats"],
        ["validate", "--type", "contact"],
    ]},
    {'name': 'generate', 'commands': [
        ["search-index"],
        ["image-sitemap"],
        ["sitemap"],
        ["robots"],
        ["error-pages"],
        ["cookie-banner"],
        ["analytics"],
        ["redirects"],
    ]},
    {'name': 'geo', 'commands': [
        ["audit"],
        ["check-visibility"],
        ["check-citation", "--keyword", "test"],
        ["optimize"],
        ["generate-llms-txt"],
        ["generate-fact-cards"],
        ["submit"],
        ["monitor"],
        ["report"],
        ["competitor"],
    ]},
    {'name': 'git', 'commands': [
        ["commit", "--message", "Test commit"],
        ["branch"],
        ["merge", "--branch", "main"],
        ["rollback"],
        ["tag", "--name", TEST_ID],
        ["log"],
        ["changelog"],
        ["status"],
    ]},
    {'name': 'gsc', 'commands': [
        ["connect"],
        ["verify"],
        ["diagnose"],
        ["inspect-url", "--url", "https://www.moduleslink.com"],
        ["inspect-urls"],
        ["fix-issues"],
        ["submit-sitemap"],
        ["submit-url", "--url", "https://www.moduleslink.com"],
        ["report"],
    ]},
    {'name': 'hybrid', 'commands': [
        ["status"],
        ["route"],
        ["cost"],
        ["budget"],
        ["cache"],
        ["cost-estimate"],
    ]},
    {'name': 'i18n', 'commands': [
        ["list"],
        ["enable"],
        ["disable"],
        ["expand"],
        ["translate"],
        ["quality"],
        ["cultural"],
        ["seo"],
        ["report"],
        ["verify"],
        ["export-translations", "--lang", "en"],
        ["import-translations", "--lang", "zh", "--file", "/tmp/translations.json"],
    ]},
    {'name': 'init', 'commands': [
        ["init"],
    ]},
    {'name': 'layout', 'commands': [
        ["audit"],
        ["adapt"],
        ["preview"],
        ["density", "--set", "high", "--region", "us"],
        ["cta", "--region", "us"],
        ["report"],
        ["regional"],
        ["apply", "--region", "us"],
        ["regions"],
        ["optimize"],
    ]},
    {'name': 'leads', 'commands': [
        ["list"],
        ["show", "--id", TEST_ID],
        ["score", "--id", TEST_ID],
        ["assign", "--id", TEST_ID, "--to", "admin"],
        ["followup", "--id", TEST_ID],
        ["nurture", "--id", TEST_ID],
        ["stats"],
        ["funnel"],
        ["export", "--format", "csv"],
        ["import", "--file", "/tmp/leads.csv"],
        ["crm-sync"],
        ["auto-reply"],
    ]},
    {'name': 'migrate', 'commands': [
        ["analyze", "--url", "https://www.moduleslink.com"],
        ["import", "--url", "https://www.moduleslink.com"],
        ["map-urls"],
        ["generate-redirects"],
        ["seo-transfer"],
        ["build"],
        ["verify"],
        ["update", "--url", "https://www.moduleslink.com"],
        ["monitor"],
        ["report"],
    ]},
    {'name': 'model', 'commands': [
        ["list"],
        ["test", "--prompt", "Hello"],
        ["ollama-status"],
        ["fallback-chain"],
    ]},
    {'name': 'navigation', 'commands': [
        ["404-generate"],
        ["404-preview"],
        ["suggest", "--url", "https://www.moduleslink.com"],
        ["lang-switch", "--url", "https://www.moduleslink.com", "--target-lang", "zh"],
        ["related-products", "--slug", TEST_ID],
        ["user-journey"],
        ["list"],
        ["redirect", "--form-type", "contact"],
    ]},
    {'name': 'optimize', 'commands': [
        ["images"],
        ["css"],
        ["html"],
        ["layout"],
        ["typography"],
        ["style"],
        ["all"],
    ]},
    {'name': 'plugin', 'commands': [
        ["list"],
        ["install", "--name", TEST_ID],
        ["uninstall", "--name", TEST_ID],
        ["enable", "--name", TEST_ID],
        ["disable", "--name", TEST_ID],
        ["create", "--name", TEST_ID],
    ]},
    {'name': 'promo', 'commands': [
        ["image"],
        ["video"],
        ["copy", "--type", "social"],
        ["asset-list"],
        ["asset-export", "--id", TEST_ID, "--format", "png"],
        ["asset-delete", "--id", TEST_ID],
        ["brand-kit"],
        ["engine"],
        ["generate"],
        ["engine-start"],
        ["kit", "--type", "social"],
    ]},
    {'name': 'push-adapt', 'commands': [
        ["analyze"],
        ["match", "--content", TEST_ID, "--platform", "twitter"],
        ["generate", "--content", TEST_ID],
        ["score", "--content", TEST_ID],
        ["schedule", "--content", TEST_ID],
        ["track", "--campaign", TEST_ID],
        ["optimize", "--platform", "twitter"],
        ["report"],
    ]},
    {'name': 'revenue', 'commands': [
        ["dashboard"],
        ["roi"],
        ["cac"],
        ["ltv"],
        ["channels"],
        ["funnel", "--from", "2026-01-01", "--to", "2026-01-31"],
        ["optimize"],
        ["report"],
        ["attribution"],
        ["forecast"],
    ]},
    {'name': 'rules', 'commands': [
        ["update"],
        ["list"],
        ["show", "--id", TEST_ID],
        ["pending"],
        ["apply"],
        ["dismiss", "--id", TEST_ID],
        ["history"],
        ["export", "--file", "/tmp/rules.json"],
        ["import", "--file", "/tmp/rules.json"],
        ["sources"],
        ["add-source", "--url", "https://www.moduleslink.com"],
        ["anomalies"],
        ["auto-update"],
    ]},
    {'name': 'search', 'commands': [
        ["rebuild"],
    ]},
    {'name': 'seo', 'commands': [
        ["audit"],
        ["sitemap"],
        ["diagnose"],
        ["submit"],
        ["keywords"],
        ["cluster"],
        ["semantic"],
        ["image-seo"],
        ["voice-search"],
        ["report"],
        ["check-coverage"],
        ["check-cwv"],
        ["check-sitemaps"],
        ["check-indexing"],
        ["check-manual-actions"],
        ["check-security"],
        ["check-mobile"],
        ["check-structured-data"],
    ]},
    {'name': 'serve', 'commands': [
        ["serve"],
    ]},
    {'name': 'server', 'commands': [
        ["status"],
        ["info", "--server", "localhost"],
        ["provision", "--server", "localhost"],
        ["ssh-keygen", "--name", TEST_ID],
        ["ssh-copy-id", "--server", "localhost"],
        ["ssh-keys"],
        ["ssh-rotate", "--server", "localhost"],
        ["ssh-test", "--server", "localhost"],
        ["ssh-harden", "--server", "localhost"],
        ["nginx-config", "--server", "localhost"],
        ["nginx-test", "--server", "localhost"],
        ["nginx-reload", "--server", "localhost"],
        ["php-config", "--server", "localhost"],
        ["php-test", "--server", "localhost"],
        ["smtp-config", "--server", "localhost"],
        ["smtp-test", "--server", "localhost", "--to", "test@test.com"],
        ["firewall-config", "--server", "localhost"],
        ["firewall-audit", "--server", "localhost"],
        ["fail2ban-install", "--server", "localhost"],
        ["cdn-config", "--server", "localhost"],
        ["cdn-purge", "--server", "localhost"],
        ["health", "--server", "localhost"],
        ["top", "--server", "localhost"],
        ["logs", "--server", "localhost"],
        ["backup", "--server", "localhost"],
        ["backup-list", "--server", "localhost"],
        ["restore", "--server", "localhost", "--backup", TEST_ID],
    ]},
    {'name': 'smart', 'commands': [
        ["deploy"],
        ["info"],
        ["list"],
        ["watch", "--dir", "/tmp"],
        ["batch", "--from-doc", "/tmp/test.docx"],
        ["quality-check", "--type", "product", "--id", TEST_ID],
        ["re-generate", "--type", "product", "--id", TEST_ID],
    ]},
    {'name': 'stealth', 'commands': [
        ["check", "--url", "https://www.moduleslink.com"],
        ["scan", "--url", "https://www.moduleslink.com"],
        ["fingerprint"],
        ["proxy"],
        ["cleanup"],
        ["honeypot-check", "--url", "https://www.moduleslink.com"],
        ["test", "--url", "https://www.moduleslink.com"],
        ["report"],
    ]},
    {'name': 'system', 'commands': [
        ["info"],
        ["version"],
        ["update"],
        ["doctor"],
    ]},
    {'name': 'template', 'commands': [
        ["clone", "--url", "https://www.moduleslink.com"],
        ["fetch", "--source", "test"],
        ["scrape", "--url", "https://www.moduleslink.com"],
        ["list"],
        ["preview", "--id", TEST_ID],
        ["apply", "--id", TEST_ID],
        ["remove", "--id", TEST_ID],
        ["search", "--keyword", "tech"],
        ["current"],
        ["sources"],
        ["generate-from-url", "--url", "https://www.moduleslink.com"],
        ["extract-design", "--url", "https://www.moduleslink.com"],
        ["extract-components", "--url", "https://www.moduleslink.com"],
        ["extract-layout", "--url", "https://www.moduleslink.com"],
        ["ai-generate", "--industry", "tech", "--brand", "moduleslink", "--style", "modern"],
        ["hybrid", "--reference-url", "https://www.moduleslink.com", "--ai-style", "modern"],
        ["wizard"],
        ["score", "--name", TEST_ID],
        ["compare", "--template-a", TEST_ID, "--template-b", TEST_ID],
    ]},
    {'name': 'update', 'commands': [
        ["check", "--url", "https://www.moduleslink.com"],
        ["apply", "--url", "https://www.moduleslink.com", "--scope", "content"],
    ]},
    {'name': 'validate', 'commands': [
        ["all"],
        ["seo"],
        ["performance"],
        ["accessibility"],
        ["i18n"],
        ["search"],
        ["images"],
        ["visual-regression"],
    ]},
]


def run_command(cmd_args):
    """执行单command"""
    full_cmd = ['python3', '-m', 'engine.cli', '--site', TEST_SITE, '--format', 'json'] + cmd_args
    
    try:
        result = subprocess.run(
            full_cmd,
            capture_output=True,
            text=True,
            timeout=60,
        )
        
        try:
            output = json.loads(result.stdout)
            success = True
        except:
            success = False
        
        return {
            'args': cmd_args,
            'success': success,
            'error': result.stderr.strip() if result.stderr else None,
            'output': result.stdout.strip()[:500] if result.stdout else None,
        }
    except subprocess.TimeoutExpired:
        return {
            'args': cmd_args,
            'success': False,
            'error': 'Command timed out',
            'output': None,
        }


def setup():
    """test前的准备工作"""
    print("🔧 settingstest环境...")
    
    setup_commands = [
        ['build'],
        ['content', 'add-product', '--slug', TEST_ID, '--title', 'Test Product'],
        ['content', 'add-blog', '--slug', TEST_ID, '--title', 'Test Blog'],
        ['generate', 'sitemap'],
        ['generate', 'robots'],
    ]
    
    for cmd in setup_commands:
        print(f"  settings: {' '.join(cmd)}")
        result = run_command(cmd)
        if not result['success']:
            print(f"    ⚠️ settingsfailed: {result['error'][:50] if result['error'] else 'Unknown'}")


def main():
    print(f"🚀 开始全面testallcommand (testID: {TEST_ID})")
    print("="*70)
    
    setup()
    
    print(f"\n📋 开始test {len(command_groups)} command组...")
    
    results = []
    passed = 0
    failed = 0
    
    for group in command_groups:
        print(f"\n📦 {group['name']}")
        for cmd_args in group["commands"]:
            full_args = [group["name"]] + cmd_args
            result = run_command(full_args)
            results.append(result)
            
            if result["success"]:
                passed += 1
                print(f"  ✅ {' '.join(full_args)}")
            else:
                failed += 1
                print(f"  ❌ {' '.join(full_args)}")
                if result["error"]:
                    print(f"     Error: {result['error'][:100]}")
    
    print(f"\n" + "="*70)
    print(f"📊 test结果")
    print(f"   通过: {passed}")
    print(f"   failed: {failed}")
    print(f"   总计: {passed + failed}")
    print(f"   success率: {passed / max(1, passed + failed) * 100:.1f}%")
    
    if failed > 0:
        print(f"\n❌ failed的command:")
        for r in results:
            if not r["success"]:
                print(f"  - {' '.join(r['args'])}")
                if r["error"]:
                    print(f"    Error: {r['error'][:200]}")
    
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())