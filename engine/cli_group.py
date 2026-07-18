"""engine/cli_group.py — Custom Click Group class for professional help output

Features:
- Dynamic command list generation (auto-extracted from registered commands)
- Each subcommand shows parameters and 3 example usages
- Colorful output (commands green, options yellow, examples cyan)
- Professional section layout and separators
"""

from __future__ import annotations

import click
from textwrap import dedent


class SiteCreatGroup(click.Group):
    """Custom Click Group providing professional help output"""

    GROUP_CATEGORIES = {
        "core": ("Core", ["init", "build", "serve", "clean", "validate"]),
        "content": ("Content", ["content", "blog"]),
        "ai": ("AI", ["smart", "ai", "model"]),
        "seo": ("SEO", ["seo", "gsc", "search", "backlink"]),
        "promo": ("Promo", ["promo", "distribute", "leads", "revenue", "affiliate"]),
        "i18n": ("i18n", ["i18n", "color", "layout", "geo"]),
        "optimize": ("Optimize", ["optimize", "design", "template"]),
        "ops": ("Ops", ["server", "deploy", "audit", "cicd", "git"]),
        "security": ("Security", ["security", "compliance"]),
        "advanced": ("Advanced", ["crawl", "rules", "stealth", "push-adapt"]),
        "tools": ("Tools", ["config", "cms", "dev", "plugin", "migrate", "update", "hybrid", "daemon", "system", "fix", "generate", "browser", "navigation", "forms"]),
    }

    CMD_EXAMPLES = {
        "content": {
            "add-product": [
                "sitecreat --site mysite content add-product --slug 'sensor-x1' --title 'Smart Sensor X1'",
                "sitecreat --site mysite content add-product --slug 'sensor-x1' --title 'Smart Sensor X1' --description 'High-precision industrial sensor' --price 999",
                "sitecreat --site mysite content add-product --slug 'sensor-x1' --title 'Smart Sensor X1' --ai-fill",
            ],
            "add-blog": [
                "sitecreat --site mysite content add-blog --slug 'tech-update' --title 'Tech Update'",
                "sitecreat --site mysite content add-blog --slug 'tech-update' --title 'Tech Update' --body 'Detailed content...'",
                "sitecreat --site mysite content add-blog --slug 'tech-update' --title 'Tech Update' --ai-fill",
            ],
            "list": [
                "sitecreat --site mysite content list",
                "sitecreat --site mysite content list --type product",
                "sitecreat --site mysite content list --type product --page 2 --page-size 20",
            ],
            "show": [
                "sitecreat --site mysite content show --type product --id 'sensor-x1'",
                "sitecreat --site mysite content show --type blog --id 'tech-update'",
                "sitecreat --site mysite content show --type product --id 'sensor-x1' --format json",
            ],
            "update": [
                "sitecreat --site mysite content update --type product --id 'sensor-x1' --field title --value 'New Version Sensor X1'",
                "sitecreat --site mysite content update --type product --id 'sensor-x1' --field price --value 899",
                "sitecreat --site mysite content update --type blog --id 'tech-update' --field body --value 'Updated content'",
            ],
            "delete": [
                "sitecreat --site mysite content delete --type product --id 'sensor-x1'",
                "sitecreat --site mysite content delete --type blog --id 'old-post'",
                "sitecreat --site mysite content delete --type page --id 'about'",
            ],
            "publish": [
                "sitecreat --site mysite content publish --type product --id 'sensor-x1'",
                "sitecreat --site mysite content publish --type blog --id 'tech-update'",
                "sitecreat --site mysite content publish --type product --id 'sensor-x1' --schedule '2024-01-15 10:00'",
            ],
            "unpublish": [
                "sitecreat --site mysite content unpublish --type product --id 'sensor-x1'",
                "sitecreat --site mysite content unpublish --type blog --id 'outdated'",
                "sitecreat --site mysite content unpublish --type page --id 'draft'",
            ],
        },
        "smart": {
            "deploy": [
                "sitecreat --site mysite smart deploy --from-text 'Product description...' --type product",
                "sitecreat --site mysite smart deploy --from-text 'Product description...' --type product --perfect",
                "sitecreat --site mysite smart deploy --from-url 'https://example.com/product' --type product --auto",
            ],
            "batch": [
                "sitecreat --site mysite smart batch --file products.csv",
                "sitecreat --site mysite smart batch --file products.csv --type product",
                "sitecreat --site mysite smart batch --file posts.csv --type blog --perfect",
            ],
            "quality-check": [
                "sitecreat --site mysite smart quality-check",
                "sitecreat --site mysite smart quality-check --strict",
                "sitecreat --site mysite smart quality-check --type product",
            ],
            "re-generate": [
                "sitecreat --site mysite smart re-generate --type product",
                "sitecreat --site mysite smart re-generate --type blog --id 'tech-update'",
                "sitecreat --site mysite smart re-generate --all",
            ],
        },
        "seo": {
            "sitemap": [
                "sitecreat --site mysite seo sitemap",
                "sitecreat --site mysite seo sitemap --format xml",
                "sitecreat --site mysite seo sitemap --lang en",
            ],
            "audit": [
                "sitecreat --site mysite seo audit",
                "sitecreat --site mysite seo audit --page 'product/sensor-x1'",
                "sitecreat --site mysite seo audit --format json",
            ],
            "keywords": [
                "sitecreat --site mysite seo keywords --page 'product/sensor-x1'",
                "sitecreat --site mysite seo keywords --query 'industrial sensor'",
                "sitecreat --site mysite seo keywords --page 'product/sensor-x1' --lang en",
            ],
            "diagnose": [
                "sitecreat --site mysite seo diagnose",
                "sitecreat --site mysite seo diagnose --domain 'www.example.com'",
                "sitecreat --site mysite seo diagnose --format report",
            ],
            "semantic": [
                "sitecreat --site mysite seo semantic",
                "sitecreat --site mysite seo semantic --page 'product/sensor-x1'",
                "sitecreat --site mysite seo semantic --format json",
            ],
            "submit": [
                "sitecreat --site mysite seo submit --search google",
                "sitecreat --site mysite seo submit --search bing",
                "sitecreat --site mysite seo submit --search google --url 'https://example.com/sitemap.xml'",
            ],
        },
        "server": {
            "nginx-config": [
                "sitecreat --site mysite server nginx-config --server prod",
                "sitecreat --site mysite server nginx-config --server prod --domain 'www.example.com'",
                "sitecreat --site mysite server nginx-config --server prod --domain 'www.example.com' --ssl",
            ],
            "ssh-rotate": [
                "sitecreat --site mysite server ssh-rotate --server prod",
                "sitecreat --site mysite server ssh-rotate --server staging",
                "sitecreat --site mysite server ssh-rotate --server prod --force",
            ],
            "backup": [
                "sitecreat --site mysite server backup --server prod",
                "sitecreat --site mysite server backup --server prod --type full",
                "sitecreat --site mysite server backup --server prod --type incremental",
            ],
            "restore": [
                "sitecreat --site mysite server restore --server prod --file backup-20240115.tar.gz",
                "sitecreat --site mysite server restore --server staging --file backup-latest.tar.gz",
                "sitecreat --site mysite server restore --server prod --file backup-20240115.tar.gz --force",
            ],
            "health": [
                "sitecreat --site mysite server health --server prod",
                "sitecreat --site mysite server health --server prod --check all",
                "sitecreat --site mysite server health --server prod --format json",
            ],
            "logs": [
                "sitecreat --site mysite server logs --server prod",
                "sitecreat --site mysite server logs --server prod --tail 100",
                "sitecreat --site mysite server logs --server prod --service nginx",
            ],
        },
        "deploy": {
            "auto": [
                "sitecreat --site mysite deploy auto",
                "sitecreat --site mysite deploy auto --server prod",
                "sitecreat --site mysite deploy auto --server prod --no-confirm",
            ],
            "dns-check": [
                "sitecreat --site mysite deploy dns-check --server prod",
                "sitecreat --site mysite deploy dns-check --domain 'www.example.com'",
                "sitecreat --site mysite deploy dns-check --server prod --record A",
            ],
            "ssl-check": [
                "sitecreat --site mysite deploy ssl-check --domain 'www.example.com'",
                "sitecreat --site mysite deploy ssl-check --domain 'www.example.com' --expiry",
                "sitecreat --site mysite deploy ssl-check --domain 'www.example.com' --renew",
            ],
            "rollback": [
                "sitecreat --site mysite deploy rollback --server prod",
                "sitecreat --site mysite deploy rollback --server prod --commit abc123",
                "sitecreat --site mysite deploy rollback --server prod --confirm",
            ],
            "cdn-purge": [
                "sitecreat --site mysite deploy cdn-purge --provider cloudflare",
                "sitecreat --site mysite deploy cdn-purge --provider cloudflare --url 'https://example.com/*'",
                "sitecreat --site mysite deploy cdn-purge --provider cloudflare --all",
            ],
        },
        "i18n": {
            "enable": [
                "sitecreat --site mysite i18n enable en",
                "sitecreat --site mysite i18n enable en de ja",
                "sitecreat --site mysite i18n enable zh-CN zh-TW",
            ],
            "translate": [
                "sitecreat --site mysite i18n translate --lang en",
                "sitecreat --site mysite i18n translate --all",
                "sitecreat --site mysite i18n translate --lang de --type product",
            ],
            "glossary": [
                "sitecreat --site mysite i18n glossary --list",
                "sitecreat --site mysite i18n glossary --add 'Sensor:Sensor'",
                "sitecreat --site mysite i18n glossary --import glossary.csv",
            ],
            "adapt": [
                "sitecreat --site mysite i18n adapt --region DE",
                "sitecreat --site mysite i18n adapt --region JP",
                "sitecreat --site mysite i18n adapt --region US --lang en",
            ],
            "quality": [
                "sitecreat --site mysite i18n quality --lang de",
                "sitecreat --site mysite i18n quality --all",
                "sitecreat --site mysite i18n quality --lang de --format report",
            ],
        },
        "promo": {
            "generate": [
                "sitecreat --site mysite promo generate --type product",
                "sitecreat --site mysite promo generate --type blog --id 'tech-update'",
                "sitecreat --site mysite promo generate --type all",
            ],
            "image": [
                "sitecreat --site mysite promo image --prompt 'product promotional image'",
                "sitecreat --site mysite promo image --prompt 'product promotional image' --size '1200x630'",
                "sitecreat --site mysite promo image --prompt 'product promotional image' --style 'modern'",
            ],
            "copy": [
                "sitecreat --site mysite promo copy --product 'sensor-x1'",
                "sitecreat --site mysite promo copy --product 'sensor-x1' --platform 'linkedin'",
                "sitecreat --site mysite promo copy --product 'sensor-x1' --platform 'twitter' --length 'short'",
            ],
            "list": [
                "sitecreat --site mysite promo list",
                "sitecreat --site mysite promo list --type image",
                "sitecreat --site mysite promo list --type copy",
            ],
        },
        "distribute": {
            "publish": [
                "sitecreat --site mysite distribute publish --title 'New Product Launch' --content 'Details'",
                "sitecreat --site mysite distribute publish --title 'New Product' --content 'Details' --platforms 'linkedin,twitter'",
                "sitecreat --site mysite distribute publish --title 'New Product' --content 'Details' --platforms 'linkedin,twitter' --image 'cover.jpg'",
            ],
            "schedule": [
                "sitecreat --site mysite distribute schedule --title 'Event' --content 'Details' --time '2024-01-15 10:00'",
                "sitecreat --site mysite distribute schedule --title 'Event' --content 'Details' --time '2024-01-15 10:00' --platforms 'linkedin'",
                "sitecreat --site mysite distribute schedule --title 'Event' --content 'Details' --time '2024-01-15 10:00' --timezone 'Asia/Shanghai'",
            ],
            "campaign": [
                "sitecreat --site mysite distribute campaign --name 'Q1 Promotion'",
                "sitecreat --site mysite distribute campaign --name 'Q1 Promotion' --target 'US'",
                "sitecreat --site mysite distribute campaign --name 'Q1 Promotion' --platforms 'linkedin,twitter' --budget 5000",
            ],
        },
        "optimize": {
            "image": [
                "sitecreat --site mysite optimize image",
                "sitecreat --site mysite optimize image --path 'src/images'",
                "sitecreat --site mysite optimize image --format webp",
            ],
            "css": [
                "sitecreat --site mysite optimize css",
                "sitecreat --site mysite optimize css --minify",
                "sitecreat --site mysite optimize css --purge",
            ],
            "html": [
                "sitecreat --site mysite optimize html",
                "sitecreat --site mysite optimize html --minify",
                "sitecreat --site mysite optimize html --compress",
            ],
            "layout": [
                "sitecreat --site mysite optimize layout",
                "sitecreat --site mysite optimize layout --breakpoints '360,768,1200'",
                "sitecreat --site mysite optimize layout --responsive",
            ],
            "ai-enhance": [
                "sitecreat --site mysite optimize ai-enhance",
                "sitecreat --site mysite optimize ai-enhance --style 'modern'",
                "sitecreat --site mysite optimize ai-enhance --style 'minimal' --page 'product/*'",
            ],
        },
        "git": {
            "commit": [
                "sitecreat --site mysite git commit --message 'Update content'",
                "sitecreat --site mysite git commit --message 'feat: Add new product' --type feat",
                "sitecreat --site mysite git commit --message 'fix: Fix SEO issue' --type fix",
            ],
            "branch": [
                "sitecreat --site mysite git branch --list",
                "sitecreat --site mysite git branch --create 'feature/new-product'",
                "sitecreat --site mysite git branch --delete 'old-branch'",
            ],
            "changelog": [
                "sitecreat --site mysite git changelog",
                "sitecreat --site mysite git changelog --format markdown",
                "sitecreat --site mysite git changelog --from 'v1.0.0' --to 'v1.1.0'",
            ],
            "tag": [
                "sitecreat --site mysite git tag --name 'v1.0.0'",
                "sitecreat --site mysite git tag --name 'v1.0.0' --message 'Release'",
                "sitecreat --site mysite git tag --name 'v1.0.0' --push",
            ],
        },
        "cicd": {
            "test": [
                "sitecreat --site mysite cicd test",
                "sitecreat --site mysite cicd test --all",
                "sitecreat --site mysite cicd test --unit --integration",
            ],
            "pipeline": [
                "sitecreat --site mysite cicd pipeline --platform github",
                "sitecreat --site mysite cicd pipeline --platform gitlab",
                "sitecreat --site mysite cicd pipeline --platform github --branch 'main'",
            ],
            "coverage": [
                "sitecreat --site mysite cicd coverage",
                "sitecreat --site mysite cicd coverage --format html",
                "sitecreat --site mysite cicd coverage --threshold 80",
            ],
            "secrets": [
                "sitecreat --site mysite cicd secrets --list",
                "sitecreat --site mysite cicd secrets --set 'API_KEY=xxx'",
                "sitecreat --site mysite cicd secrets --delete 'OLD_KEY'",
            ],
        },
        "audit": {
            "list": [
                "sitecreat --site mysite audit list",
                "sitecreat --site mysite audit list --action 'deploy'",
                "sitecreat --site mysite audit list --date '2024-01-15'",
            ],
            "stats": [
                "sitecreat --site mysite audit stats",
                "sitecreat --site mysite audit stats --period 'month'",
                "sitecreat --site mysite audit stats --format json",
            ],
            "export": [
                "sitecreat --site mysite audit export",
                "sitecreat --site mysite audit export --format csv",
                "sitecreat --site mysite audit export --format json --date '2024-01-01' --to '2024-01-31'",
            ],
            "purge": [
                "sitecreat --site mysite audit purge --days 90",
                "sitecreat --site mysite audit purge --days 30",
                "sitecreat --site mysite audit purge --days 365 --confirm",
            ],
        },
        "build": {
            "__default__": [
                "sitecreat --site mysite build",
                "sitecreat --site mysite build --incremental",
                "sitecreat --site mysite build --lang en",
            ],
        },
        "init": {
            "__default__": [
                "sitecreat init --name mysite",
                "sitecreat init --name mysite --type 'industrial-b2b'",
                "sitecreat init --name mysite --languages 'en,zh'",
            ],
        },
        "serve": {
            "__default__": [
                "sitecreat --site mysite serve",
                "sitecreat --site mysite serve --hot",
                "sitecreat --site mysite serve --port 8080",
            ],
        },
        "clean": {
            "__default__": [
                "sitecreat --site mysite clean",
                "sitecreat --site mysite clean --target 'cache'",
                "sitecreat --site mysite clean --target 'all'",
            ],
        },
        "validate": {
            "__default__": [
                "sitecreat --site mysite validate",
                "sitecreat --site mysite validate --all",
                "sitecreat --site mysite validate --seo",
            ],
            "all": [
                "sitecreat --site mysite validate all",
                "sitecreat --site mysite validate all --format json",
                "sitecreat --site mysite validate all --verbose",
            ],
            "accessibility": [
                "sitecreat --site mysite validate accessibility",
                "sitecreat --site mysite validate accessibility --format json",
                "sitecreat --site mysite validate accessibility --strict",
            ],
            "links": [
                "sitecreat --site mysite validate links",
                "sitecreat --site mysite validate links --format json",
                "sitecreat --site mysite validate links --verbose",
            ],
            "responsive": [
                "sitecreat --site mysite validate responsive",
                "sitecreat --site mysite validate responsive --format json",
                "sitecreat --site mysite validate responsive --all",
            ],
            "html": [
                "sitecreat --site mysite validate html",
                "sitecreat --site mysite validate html --format json",
                "sitecreat --site mysite validate html --strict",
            ],
            "seo": [
                "sitecreat --site mysite validate seo",
                "sitecreat --site mysite validate seo --format json",
                "sitecreat --site mysite validate seo --page 'product/sensor-x1'",
            ],
            "performance": [
                "sitecreat --site mysite validate performance",
                "sitecreat --site mysite validate performance --format json",
                "sitecreat --site mysite validate performance --verbose",
            ],
            "i18n": [
                "sitecreat --site mysite validate i18n",
                "sitecreat --site mysite validate i18n --format json",
                "sitecreat --site mysite validate i18n --lang zh",
            ],
            "images": [
                "sitecreat --site mysite validate images",
                "sitecreat --site mysite validate images --format json",
                "sitecreat --site mysite validate images --optimize",
            ],
            "search": [
                "sitecreat --site mysite validate search",
                "sitecreat --site mysite validate search --format json",
                "sitecreat --site mysite validate search --rebuild",
            ],
            "visual-regression": [
                "sitecreat --site mysite validate visual-regression",
                "sitecreat --site mysite validate visual-regression --format json",
                "sitecreat --site mysite validate visual-regression --baseline",
            ],
        },
    }

    GROUP_DESC = {
        "content": "Content management CRUD (products/blog/solutions/news/pages)",
        "smart": "AI-powered content deployment (7-step workflow: crawl→understand→plan→generate→optimize→validate→deploy)",
        "seo": "SEO optimization (sitemap/keywords/audit/diagnosis/schema)",
        "promo": "Promotional material generation (images/videos/copy/materials)",
        "distribute": "Multi-platform distribution (social/email/push/scheduled/campaigns)",
        "i18n": "Multi-language management (translation/cultural adaptation/RTL/glossary)",
        "server": "Server management (SSH/Nginx/PHP/SMTP/firewall/Fail2Ban/CDN/backup)",
        "deploy": "Deployment management (DNS/SSL/CDN/rollback/status/preflight/smoke-test)",
        "optimize": "Optimization engine (images/CSS/HTML/layout/typesetting/AI style)",
        "cicd": "CI/CD integration (testing/coverage/pipeline/secrets/deployment)",
        "git": "Git version control (commit/branch/merge/changelog/tag)",
        "audit": "Operation audit & changelog (list/stats/export/purge)",
        "build": "Build website (full/incremental/specific language/specific page)",
        "init": "Initialize new site (type/language/template)",
        "serve": "Start local preview server (hot-reload/specific port)",
        "clean": "Clean build artifacts and cache (output/cache/pycache)",
        "validate": "Validate website (SEO/performance/accessibility/i18n/search/images/links/responsive/HTML)",
        "security": "Security audit & scanning (vulnerability/PII/configuration/XSS)",
        "compliance": "Compliance check (GDPR/CCPA/PIPL/robots.txt/privacy/cookie banner)",
        "navigation": "Smart navigation (404 pages/language switch/routing)",
        "forms": "Form management (create/submit/export/notifications)",
        "model": "AI model management (list/test/Ollama/status/fallback/selection)",
    }

    SCENARIOS = [
        {
            "title": "Create and deploy new site",
            "commands": [
                ("sitecreat init --name mysite", "Initialize site"),
                ("sitecreat --site mysite content add-product --slug 'my-product' --title 'My Product'", "Add product"),
                ("sitecreat --site mysite build", "Build website"),
                ("sitecreat --site mysite deploy check", "Pre-deployment check (25-item self-test)"),
                ("sitecreat --site mysite deploy smoke-test", "Smoke test"),
                ("sitecreat --site mysite deploy auto --server prod", "Auto deployment"),
            ],
        },
        {
            "title": "AI-Powered Content Deployment",
            "commands": [
                ("sitecreat --site mysite smart deploy --from-text 'New product description...' --type product --perfect", "7-step perfect workflow"),
                ("sitecreat --site mysite model list", "List all available AI models"),
                ("sitecreat --site mysite model select --provider openai", "Select AI provider"),
            ],
        },
        {
            "title": "Multi-language Translation",
            "commands": [
                ("sitecreat --site mysite i18n enable zh de ja", "Enable multi-language"),
                ("sitecreat --site mysite i18n translate --all", "Translate all content"),
                ("sitecreat --site mysite i18n glossary --add 'Sensor:Sensor'", "Add glossary term"),
            ],
        },
        {
            "title": "SEO Optimization",
            "commands": [
                ("sitecreat --site mysite seo sitemap", "Generate sitemap"),
                ("sitecreat --site mysite seo robots", "Generate robots.txt"),
                ("sitecreat --site mysite seo schema --type Organization", "Generate schema markup"),
                ("sitecreat --site mysite seo audit", "SEO audit report"),
            ],
        },
        {
            "title": "Design System",
            "commands": [
                ("sitecreat --site mysite design palette --primary '#1a73e8'", "Configure color palette"),
                ("sitecreat --site mysite design typography --headings 'Inter'", "Configure typography"),
                ("sitecreat --site mysite layout grid --columns 12 --gap 24", "Configure grid system"),
                ("sitecreat --site mysite color contrast --text '#333' --bg '#fff'", "Check color contrast"),
            ],
        },
        {
            "title": "Promotional Material & Distribution",
            "commands": [
                ("sitecreat --site mysite promo generate --type product", "Generate materials"),
                ("sitecreat --site mysite distribute publish --title 'New Product' --content 'Details' --platforms 'linkedin,twitter'", "Multi-platform distribution"),
            ],
        },
        {
            "title": "Security & Compliance",
            "commands": [
                ("sitecreat --site mysite security audit", "Security audit"),
                ("sitecreat --site mysite security scan --target all", "Full security scan"),
                ("sitecreat --site mysite compliance check --all", "Full compliance check"),
                ("sitecreat --site mysite compliance pii --scan", "PII leak detection"),
            ],
        },
        {
            "title": "Validation & Testing",
            "commands": [
                ("sitecreat --site mysite validate all", "Full validation"),
                ("sitecreat --site mysite validate accessibility", "Accessibility validation"),
                ("sitecreat --site mysite validate links", "Link checking"),
                ("sitecreat --site mysite validate responsive", "Responsive validation"),
            ],
        },
        {
            "title": "Navigation & Forms",
            "commands": [
                ("sitecreat --site mysite navigation 404-generate", "Generate smart 404 pages"),
                ("sitecreat --site mysite navigation list", "View route list"),
                ("sitecreat --site mysite forms create --type contact --name 'contact'", "Create form"),
                ("sitecreat --site mysite forms list", "View form list"),
            ],
        },
        {
            "title": "Server Management",
            "commands": [
                ("sitecreat --site mysite server nginx-config --server prod --domain 'www.example.com'", "Generate Nginx config"),
                ("sitecreat --site mysite deploy dns-check --server prod", "DNS check"),
            ],
        },
        {
            "title": "CI/CD Testing",
            "commands": [
                ("sitecreat --site mysite cicd test --all", "Run all tests"),
                ("sitecreat --site mysite validate visual-regression", "Visual regression testing"),
            ],
        },
    ]

    def _extract_params(self, cmd):
        """Extract parameter information from command object"""
        params = []
        for param in cmd.params:
            if isinstance(param, click.Option):
                names = [n for n in param.opts if n.startswith('--')]
                if names:
                    is_required = param.required
                    help_text = param.help or ''
                    if is_required:
                        names = [f"{n}*" for n in names]
                    params.append({
                        'name': ', '.join(names),
                        'help': help_text.split('\n')[0] if help_text else '',
                        'required': is_required,
                    })
        return params

    def _get_command_examples(self, group_name, cmd_name):
        """Get command examples"""
        group_examples = self.CMD_EXAMPLES.get(group_name, {})
        if cmd_name in group_examples:
            return group_examples[cmd_name]
        if "__default__" in group_examples:
            return group_examples["__default__"]
        return None

    def _auto_generate_examples(self, group_name, cmd_name, params):
        """Auto-generate 3 examples with distinct variations"""
        base_cmd = f"sitecreat --site mysite {group_name} {cmd_name}"
        examples = []

        required_params = [p for p in params if p['required']]
        optional_params = [p for p in params if not p['required']]

        def get_param_name(p):
            name = p['name'].split(',')[0].strip()
            return name.replace('*', '')

        def get_example_value(p, variant=0):
            name = get_param_name(p)
            name_clean = name.replace('--', '')
            if name_clean in ['type', 'content-type']:
                types = ['product', 'blog', 'page']
                return types[variant % len(types)]
            elif name_clean in ['id', 'slug']:
                variants = ["'my-item'", "'demo-item'", "'example-item'"]
                return variants[variant % len(variants)]
            elif name_clean in ['name', 'title']:
                variants = ["'My Content'", "'Demo Content'", "'Example Content'"]
                return variants[variant % len(variants)]
            elif name_clean in ['field', 'key']:
                variants = ["'title'", "'description'", "'price'"]
                return variants[variant % len(variants)]
            elif name_clean in ['value', 'new-value']:
                variants = ["'new-value'", "'updated-content'", "'optimized-value'"]
                return variants[variant % len(variants)]
            elif name_clean in ['file', 'path']:
                return "'items.csv'"
            elif name_clean in ['url', 'from-url']:
                return "'https://example.com'"
            elif name_clean in ['lang', 'language']:
                variants = ['zh', 'en', 'de']
                return variants[variant % len(variants)]
            elif name_clean in ['platforms', 'channels']:
                return "'linkedin,twitter'"
            elif name_clean in ['server', 'environment']:
                variants = ['prod', 'staging', 'dev']
                return variants[variant % len(variants)]
            elif name_clean.endswith('-id'):
                variants = ["'123'", "'456'", "'789'"]
                return variants[variant % len(variants)]
            elif name_clean.endswith('-name'):
                variants = ["'example-name'", "'test-name'", "'demo-name'"]
                return variants[variant % len(variants)]
            elif name_clean.endswith('-slug'):
                variants = ["'my-slug'", "'demo-slug'", "'example-slug'"]
                return variants[variant % len(variants)]
            elif name_clean.endswith('-title'):
                variants = ["'Example Title'", "'Test Title'", "'Demo Title'"]
                return variants[variant % len(variants)]
            elif name_clean in ['description', 'body', 'excerpt']:
                variants = ["'Brief description'", "'Detailed content description...'", "'Full content text'"]
                return variants[variant % len(variants)]
            elif name_clean in ['price', 'amount']:
                variants = ['99', '199', '299']
                return str(variants[variant % len(variants)])
            elif name_clean in ['page', 'page-size', 'limit']:
                return str(1 + variant)
            elif name_clean in ['force', 'dry-run', 'verbose', 'quiet', 'debug', 'auto', 'perfect']:
                return ''
            else:
                variants = ["'value'", "'demo'", "'example'"]
                return variants[variant % len(variants)]

        ex1 = base_cmd
        for p in required_params:
            name = get_param_name(p)
            val = get_example_value(p, 0)
            ex1 += f" {name} {val}"
        examples.append(ex1)

        ex2 = base_cmd
        for i, p in enumerate(required_params):
            name = get_param_name(p)
            val = get_example_value(p, 1)
            ex2 += f" {name} {val}"
        for p in optional_params[:1]:
            name = get_param_name(p)
            val = get_example_value(p, 1)
            if val:
                ex2 += f" {name} {val}"
            else:
                ex2 += f" {name}"
        examples.append(ex2)

        ex3 = base_cmd
        for i, p in enumerate(required_params):
            name = get_param_name(p)
            val = get_example_value(p, 2)
            ex3 += f" {name} {val}"
        for p in optional_params[:2]:
            name = get_param_name(p)
            val = get_example_value(p, 2)
            if val:
                ex3 += f" {name} {val}"
            else:
                ex3 += f" {name}"
        examples.append(ex3)

        return examples[:3]

    def _build_root_help(self):
        """Build root command help text"""
        sections = []

        title_section = click.style(dedent("""
            SiteCreat AI-Powered Static Site Generator v2.0
            AI-Powered Static Site Generator
        """).strip(), fg="bright_white", bold=True)
        sections.append(title_section)

        sections.append(click.style("─" * 78, fg="bright_black"))

        structure_section = click.style("[Command Structure]", fg="cyan", bold=True)
        structure_section += "\n  " + click.style("sitecreat [global options] <command-group> <subcommand> [options]", fg="white")
        sections.append(structure_section)

        sections.append(click.style("─" * 78, fg="bright_black"))

        options_section = click.style("[Global Options]", fg="cyan", bold=True)
        global_options = [
            ("--site", "Specify site name (required, e.g.: --site moduleslink)"),
            ("--lang", "Specify language code (e.g.: zh, en, de, ja)"),
            ("--region", "Specify region code (e.g.: CN, US, DE, JP)"),
            ("--debug", "Debug mode (skip AI/detailed logs/template fallback)"),
            ("--no-ai", "Local only execution (no AI calls)"),
            ("--dry-run", "Dry run (preview operations without execution)"),
            ("--verbose", "Verbose output (show full execution)"),
            ("--quiet", "Quiet mode (show only critical info)"),
            ("--format", "Output format (json/table/text/yaml)"),
            ("--config", "Specify config file path"),
            ("--perfect", "Perfect mode (full checks + auto-fix)"),
            ("--auto", "Fully automatic mode (no interactive confirmation)"),
        ]
        for opt_name, opt_desc in global_options:
            options_section += f"\n  {click.style(opt_name, fg='yellow'):14} {opt_desc}"
        sections.append(options_section)

        sections.append(click.style("─" * 78, fg="bright_black"))

        scenarios_section = click.style("[Common Scenarios]", fg="cyan", bold=True)
        for idx, scenario in enumerate(self.SCENARIOS, 1):
            title_text = f"{idx}. {scenario['title']}"
            scenarios_section += "\n\n  " + click.style(title_text, fg="green", bold=True)
            for cmd, desc in scenario["commands"]:
                scenarios_section += "\n    $ " + click.style(cmd, fg="white")
                desc_text = f"# {desc}"
                scenarios_section += "  " + click.style(desc_text, fg="bright_black")
        sections.append(scenarios_section)

        sections.append(click.style("─" * 78, fg="bright_black"))

        commands_section = click.style("[Command Groups]", fg="cyan", bold=True)
        commands_section += "\n"

        for cat_key, (cat_name, cmds) in self.GROUP_CATEGORIES.items():
            available_cmds = [c for c in cmds if c in self.commands]
            if available_cmds:
                commands_section += f"\n  {click.style(cat_name, fg='green', bold=True):12} "
                cmd_list = [click.style(c, fg='yellow') for c in available_cmds]
                commands_section += "  ".join(cmd_list)
        sections.append(commands_section)

        sections.append(click.style("─" * 78, fg="bright_black"))

        help_section = click.style("[Get Help]", fg="cyan", bold=True)
        help_section += "\n  " + click.style("sitecreat <command-group> --help", fg="yellow") + "  View command group details (with parameters and examples)"
        help_section += "\n  " + click.style("sitecreat <command-group> <subcommand> --help", fg="yellow") + "  View subcommand parameters"
        sections.append(help_section)

        final_output = "\n\n".join(sections)
        final_output += "\n\n" + click.style("═" * 78, fg="bright_black")
        return final_output

    def _build_group_help(self):
        """Build command group help text, each subcommand shows parameters and 3 examples"""
        sections = []

        group_name = self.name or "unknown"
        desc = self.GROUP_DESC.get(group_name, self.help or "")

        title_section = click.style(f"SiteCreat — {desc}", fg="bright_white", bold=True)
        sections.append(title_section)

        sections.append(click.style("─" * 78, fg="bright_black"))

        structure_section = click.style("[Command Structure]", fg="cyan", bold=True)
        structure_section += f"\n  sitecreat --site <site> {click.style(group_name, fg='yellow')} <subcommand> [options]"
        sections.append(structure_section)

        sections.append(click.style("─" * 78, fg="bright_black"))

        sorted_commands = sorted(self.commands.items())
        if sorted_commands:
            for name, cmd in sorted_commands:
                cmd_help = cmd.short_help or ""
                params = self._extract_params(cmd)

                cmd_block = click.style(f"\n  {name}", fg="green", bold=True)
                if cmd_help:
                    cmd_block += f"  {cmd_help}"

                if params:
                    param_names = [p['name'] for p in params]
                    cmd_block += "\n    " + click.style("Params:", fg="cyan") + " " + click.style(", ".join(param_names), fg="yellow")

                examples = self._get_command_examples(group_name, name)
                if not examples:
                    examples = self._auto_generate_examples(group_name, name, params)

                if examples:
                    cmd_block += "\n    " + click.style("Examples:", fg="cyan")
                    for ex in examples[:3]:
                        cmd_block += f"\n      $ {click.style(ex, fg='white')}"

                sections.append(cmd_block)
        else:
            sections.append("  No subcommands available")

        sections.append(click.style("─" * 78, fg="bright_black"))

        options_section = click.style("[Global Options]", fg="cyan", bold=True)
        global_options = [
            ("--site", "Specify site name"),
            ("--debug", "Debug mode"),
            ("--no-ai", "Local only"),
            ("--dry-run", "Dry run"),
            ("--verbose", "Verbose output"),
            ("--quiet", "Quiet mode"),
            ("--format", "Output format"),
        ]
        for opt_name, opt_desc in global_options:
            options_section += f"\n  {click.style(opt_name, fg='yellow'):12} {opt_desc}"
        sections.append(options_section)

        sections.append(click.style("─" * 78, fg="bright_black"))

        help_section = click.style("[Get Help]", fg="cyan", bold=True)
        help_section += f"\n  {click.style(f'sitecreat {group_name} <subcommand> --help', fg='yellow')}  View subcommand parameters"
        sections.append(help_section)

        final_output = "\n".join(sections)
        final_output += "\n\n" + click.style("═" * 78, fg="bright_black")
        return final_output

    def format_help(self, ctx, formatter):
        """Generate professional help output"""
        if ctx.parent is None:
            help_text = self._build_root_help()
        else:
            help_text = self._build_group_help()
        formatter.write(help_text)

    def get_help(self, ctx):
        """Return help text"""
        if ctx.parent is None:
            return self._build_root_help()
        return self._build_group_help()
