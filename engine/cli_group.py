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
        "core": ("Core", ["init", "build", "serve", "clean", "validate", "start"]),
        "content": ("Content", ["content", "blog"]),
        "ai": ("AI", ["smart", "ai", "model"]),
        "seo": ("SEO", ["seo", "gsc", "search", "backlink"]),
        "promo": ("Promo", ["promo", "distribute", "leads", "revenue", "affiliate"]),
        "i18n": ("i18n", ["i18n", "color", "layout", "geo"]),
        "optimize": ("Optimize", ["optimize", "design", "template"]),
        "ops": ("Ops", ["server", "deploy", "audit", "cicd", "git"]),
        "security": ("Security", ["security", "compliance"]),
        "advanced": ("Advanced", ["crawl", "rules", "stealth", "push-adapt"]),
        "tools": ("Tools", ["config", "cms", "dev", "plugin", "migrate", "update", "hybrid", "daemon", "system", "fix", "generate", "browser", "navigation", "forms", "clone"]),
    }

    CMD_EXAMPLES = {
        "content": {
            "add-product": [
                "sitecreat --site www.moduleslink.com content add-product --slug 'sensor-x1' --title 'Smart Sensor X1'",
                "sitecreat --site www.moduleslink.com content add-product --slug 'sensor-x1' --title 'Smart Sensor X1' --description 'High-precision industrial sensor' --price 999",
                "sitecreat --site www.moduleslink.com content add-product --slug 'sensor-x1' --title 'Smart Sensor X1' --ai-fill",
            ],
            "add-blog": [
                "sitecreat --site www.moduleslink.com content add-blog --slug 'tech-update' --title 'Tech Update'",
                "sitecreat --site www.moduleslink.com content add-blog --slug 'tech-update' --title 'Tech Update' --body 'Detailed content...'",
                "sitecreat --site www.moduleslink.com content add-blog --slug 'tech-update' --title 'Tech Update' --ai-fill",
            ],
            "list": [
                "sitecreat --site www.moduleslink.com content list",
                "sitecreat --site www.moduleslink.com content list --type product",
                "sitecreat --site www.moduleslink.com content list --type product --page 2 --page-size 20",
            ],
            "show": [
                "sitecreat --site www.moduleslink.com content show --type product --id 'sensor-x1'",
                "sitecreat --site www.moduleslink.com content show --type blog --id 'tech-update'",
                "sitecreat --site www.moduleslink.com content show --type product --id 'sensor-x1' --format json",
            ],
            "update": [
                "sitecreat --site www.moduleslink.com content update --type product --id 'sensor-x1' --field title --value 'New Version Sensor X1'",
                "sitecreat --site www.moduleslink.com content update --type product --id 'sensor-x1' --field price --value 899",
                "sitecreat --site www.moduleslink.com content update --type blog --id 'tech-update' --field body --value 'Updated content'",
            ],
            "delete": [
                "sitecreat --site www.moduleslink.com content delete --type product --id 'sensor-x1'",
                "sitecreat --site www.moduleslink.com content delete --type blog --id 'old-post'",
                "sitecreat --site www.moduleslink.com content delete --type page --id 'about'",
            ],
            "publish": [
                "sitecreat --site www.moduleslink.com content publish --type product --id 'sensor-x1'",
                "sitecreat --site www.moduleslink.com content publish --type blog --id 'tech-update'",
                "sitecreat --site www.moduleslink.com content publish --type product --id 'sensor-x1' --schedule '2024-01-15 10:00'",
            ],
            "unpublish": [
                "sitecreat --site www.moduleslink.com content unpublish --type product --id 'sensor-x1'",
                "sitecreat --site www.moduleslink.com content unpublish --type blog --id 'outdated'",
                "sitecreat --site www.moduleslink.com content unpublish --type page --id 'draft'",
            ],
        },
        "smart": {
            "deploy": [
                "sitecreat --site www.moduleslink.com smart deploy --from-text 'Product description...' --type product",
                "sitecreat --site www.moduleslink.com smart deploy --from-text 'Product description...' --type product --perfect",
                "sitecreat --site www.moduleslink.com smart deploy --from-url 'https://example.com/product' --type product --auto",
            ],
            "batch": [
                "sitecreat --site www.moduleslink.com smart batch --file products.csv",
                "sitecreat --site www.moduleslink.com smart batch --file products.csv --type product",
                "sitecreat --site www.moduleslink.com smart batch --file posts.csv --type blog --perfect",
            ],
            "quality-check": [
                "sitecreat --site www.moduleslink.com smart quality-check",
                "sitecreat --site www.moduleslink.com smart quality-check --strict",
                "sitecreat --site www.moduleslink.com smart quality-check --type product",
            ],
            "re-generate": [
                "sitecreat --site www.moduleslink.com smart re-generate --type product",
                "sitecreat --site www.moduleslink.com smart re-generate --type blog --id 'tech-update'",
                "sitecreat --site www.moduleslink.com smart re-generate --all",
            ],
        },
        "seo": {
            "sitemap": [
                "sitecreat --site www.moduleslink.com seo sitemap",
                "sitecreat --site www.moduleslink.com seo sitemap --format xml",
                "sitecreat --site www.moduleslink.com seo sitemap --lang en",
            ],
            "audit": [
                "sitecreat --site www.moduleslink.com seo audit",
                "sitecreat --site www.moduleslink.com seo audit --page 'product/sensor-x1'",
                "sitecreat --site www.moduleslink.com seo audit --format json",
            ],
            "keywords": [
                "sitecreat --site www.moduleslink.com seo keywords --page 'product/sensor-x1'",
                "sitecreat --site www.moduleslink.com seo keywords --query 'industrial sensor'",
                "sitecreat --site www.moduleslink.com seo keywords --page 'product/sensor-x1' --lang en",
            ],
            "diagnose": [
                "sitecreat --site www.moduleslink.com seo diagnose",
                "sitecreat --site www.moduleslink.com seo diagnose --domain 'www.example.com'",
                "sitecreat --site www.moduleslink.com seo diagnose --format report",
            ],
            "semantic": [
                "sitecreat --site www.moduleslink.com seo semantic",
                "sitecreat --site www.moduleslink.com seo semantic --page 'product/sensor-x1'",
                "sitecreat --site www.moduleslink.com seo semantic --format json",
            ],
            "submit": [
                "sitecreat --site www.moduleslink.com seo submit",
                "sitecreat --site www.moduleslink.com seo submit --engine google,bing",
                "sitecreat --site www.moduleslink.com seo submit --engine google --url 'https://www.moduleslink.com/sitemap.xml'",
            ],
            "schema": [
                "sitecreat --site www.moduleslink.com seo schema",
                "sitecreat --site www.moduleslink.com seo schema --type Organization",
                "sitecreat --site www.moduleslink.com seo schema --type Product",
            ],
            "robots": [
                "sitecreat --site www.moduleslink.com seo robots",
                "sitecreat --site www.moduleslink.com seo robots --format json",
            ],
            "report": [
                "sitecreat --site www.moduleslink.com seo report",
                "sitecreat --site www.moduleslink.com seo report --format json",
                "sitecreat --site www.moduleslink.com seo report --output seo_report.json",
            ],
            "check-coverage": [
                "sitecreat --site www.moduleslink.com seo check-coverage",
                "sitecreat --site www.moduleslink.com seo check-coverage --format json",
            ],
            "check-cwv": [
                "sitecreat --site www.moduleslink.com seo check-cwv",
                "sitecreat --site www.moduleslink.com seo check-cwv --format json",
            ],
            "check-sitemaps": [
                "sitecreat --site www.moduleslink.com seo check-sitemaps",
                "sitecreat --site www.moduleslink.com seo check-sitemaps --format json",
            ],
            "check-indexing": [
                "sitecreat --site www.moduleslink.com seo check-indexing",
                "sitecreat --site www.moduleslink.com seo check-indexing --format json",
            ],
            "check-mobile": [
                "sitecreat --site www.moduleslink.com seo check-mobile",
                "sitecreat --site www.moduleslink.com seo check-mobile --format json",
            ],
            "check-security": [
                "sitecreat --site www.moduleslink.com seo check-security",
                "sitecreat --site www.moduleslink.com seo check-security --format json",
            ],
            "check-structured-data": [
                "sitecreat --site www.moduleslink.com seo check-structured-data",
                "sitecreat --site www.moduleslink.com seo check-structured-data --format json",
            ],
            "image-seo": [
                "sitecreat --site www.moduleslink.com seo image-seo",
                "sitecreat --site www.moduleslink.com seo image-seo --format json",
            ],
            "voice-search": [
                "sitecreat --site www.moduleslink.com seo voice-search",
                "sitecreat --site www.moduleslink.com seo voice-search --format json",
            ],
            "cluster": [
                "sitecreat --site www.moduleslink.com seo cluster",
                "sitecreat --site www.moduleslink.com seo cluster --format json",
            ],
            "check-manual-actions": [
                "sitecreat --site www.moduleslink.com seo check-manual-actions",
                "sitecreat --site www.moduleslink.com seo check-manual-actions --format json",
            ],
        },
        "server": {
            "nginx-config": [
                "sitecreat --site www.moduleslink.com server nginx-config --server prod",
                "sitecreat --site www.moduleslink.com server nginx-config --server prod --domain 'www.example.com'",
                "sitecreat --site www.moduleslink.com server nginx-config --server prod --domain 'www.example.com' --ssl",
            ],
            "ssh-rotate": [
                "sitecreat --site www.moduleslink.com server ssh-rotate --server prod",
                "sitecreat --site www.moduleslink.com server ssh-rotate --server staging",
                "sitecreat --site www.moduleslink.com server ssh-rotate --server prod --force",
            ],
            "backup": [
                "sitecreat --site www.moduleslink.com server backup --server prod",
                "sitecreat --site www.moduleslink.com server backup --server prod --type full",
                "sitecreat --site www.moduleslink.com server backup --server prod --type incremental",
            ],
            "restore": [
                "sitecreat --site www.moduleslink.com server restore --server prod --file backup-20240115.tar.gz",
                "sitecreat --site www.moduleslink.com server restore --server staging --file backup-latest.tar.gz",
                "sitecreat --site www.moduleslink.com server restore --server prod --file backup-20240115.tar.gz --force",
            ],
            "health": [
                "sitecreat --site www.moduleslink.com server health --server prod",
                "sitecreat --site www.moduleslink.com server health --server prod --check all",
                "sitecreat --site www.moduleslink.com server health --server prod --format json",
            ],
            "logs": [
                "sitecreat --site www.moduleslink.com server logs --server prod",
                "sitecreat --site www.moduleslink.com server logs --server prod --tail 100",
                "sitecreat --site www.moduleslink.com server logs --server prod --service nginx",
            ],
        },
        "deploy": {
            "auto": [
                "sitecreat --site www.moduleslink.com deploy auto",
                "sitecreat --site www.moduleslink.com deploy auto --server prod",
                "sitecreat --site www.moduleslink.com deploy auto --server prod --confirm",
            ],
            "check": [
                "sitecreat --site www.moduleslink.com deploy check",
                "sitecreat --site www.moduleslink.com deploy check --format json",
                "sitecreat --site www.moduleslink.com deploy check --fix",
            ],
            "server-add": [
                "sitecreat --site www.moduleslink.com deploy server-add --name prod --host 192.168.1.100",
                "sitecreat --site www.moduleslink.com deploy server-add --name staging --host staging.example.com --port 22 --user admin",
            ],
            "server-list": [
                "sitecreat --site www.moduleslink.com deploy server-list",
            ],
            "server-check": [
                "sitecreat --site www.moduleslink.com deploy server-check --name prod",
                "sitecreat --site www.moduleslink.com deploy server-check --name staging",
            ],
            "dns-check": [
                "sitecreat --site www.moduleslink.com deploy dns-check --server prod",
                "sitecreat --site www.moduleslink.com deploy dns-check --domain 'www.example.com'",
                "sitecreat --site www.moduleslink.com deploy dns-check --server prod --record A",
            ],
            "ssl-check": [
                "sitecreat --site www.moduleslink.com deploy ssl-check --domain 'www.example.com'",
                "sitecreat --site www.moduleslink.com deploy ssl-check --domain 'www.example.com' --expiry",
                "sitecreat --site www.moduleslink.com deploy ssl-check --domain 'www.example.com' --renew",
            ],
            "rollback": [
                "sitecreat --site www.moduleslink.com deploy rollback --server prod",
                "sitecreat --site www.moduleslink.com deploy rollback --server prod --commit abc123",
                "sitecreat --site www.moduleslink.com deploy rollback --server prod --confirm",
            ],
            "cdn-purge": [
                "sitecreat --site www.moduleslink.com deploy cdn-purge --provider cloudflare",
                "sitecreat --site www.moduleslink.com deploy cdn-purge --provider cloudflare --url 'https://example.com/*'",
                "sitecreat --site www.moduleslink.com deploy cdn-purge --provider cloudflare --all",
            ],
            "smoke-test": [
                "sitecreat --site www.moduleslink.com deploy smoke-test",
                "sitecreat --site www.moduleslink.com deploy smoke-test --format json",
            ],
        },
        "i18n": {
            "enable": [
                "sitecreat --site www.moduleslink.com i18n enable en",
                "sitecreat --site www.moduleslink.com i18n enable en de ja",
                "sitecreat --site www.moduleslink.com i18n enable zh-CN zh-TW",
            ],
            "translate": [
                "sitecreat --site www.moduleslink.com i18n translate --lang en",
                "sitecreat --site www.moduleslink.com i18n translate --all",
                "sitecreat --site www.moduleslink.com i18n translate --lang de --type product",
            ],
            "glossary": [
                "sitecreat --site www.moduleslink.com i18n glossary --list",
                "sitecreat --site www.moduleslink.com i18n glossary --add 'Sensor:Sensor'",
                "sitecreat --site www.moduleslink.com i18n glossary --import glossary.csv",
            ],
            "adapt": [
                "sitecreat --site www.moduleslink.com i18n adapt --region DE",
                "sitecreat --site www.moduleslink.com i18n adapt --region JP",
                "sitecreat --site www.moduleslink.com i18n adapt --region US --lang en",
            ],
            "quality": [
                "sitecreat --site www.moduleslink.com i18n quality --lang de",
                "sitecreat --site www.moduleslink.com i18n quality --all",
                "sitecreat --site www.moduleslink.com i18n quality --lang de --format report",
            ],
        },
        "promo": {
            "generate": [
                "sitecreat --site www.moduleslink.com promo generate --type product",
                "sitecreat --site www.moduleslink.com promo generate --type blog --id 'tech-update'",
                "sitecreat --site www.moduleslink.com promo generate --type all",
            ],
            "image": [
                "sitecreat --site www.moduleslink.com promo image --prompt 'product promotional image'",
                "sitecreat --site www.moduleslink.com promo image --prompt 'product promotional image' --size '1200x630'",
                "sitecreat --site www.moduleslink.com promo image --prompt 'product promotional image' --style 'modern'",
            ],
            "copy": [
                "sitecreat --site www.moduleslink.com promo copy --product 'sensor-x1'",
                "sitecreat --site www.moduleslink.com promo copy --product 'sensor-x1' --platform 'linkedin'",
                "sitecreat --site www.moduleslink.com promo copy --product 'sensor-x1' --platform 'twitter' --length 'short'",
            ],
            "list": [
                "sitecreat --site www.moduleslink.com promo list",
                "sitecreat --site www.moduleslink.com promo list --type image",
                "sitecreat --site www.moduleslink.com promo list --type copy",
            ],
        },
        "distribute": {
            "publish": [
                "sitecreat --site www.moduleslink.com distribute publish --title 'New Product Launch' --content 'Details'",
                "sitecreat --site www.moduleslink.com distribute publish --title 'New Product' --content 'Details' --platforms 'linkedin,twitter'",
                "sitecreat --site www.moduleslink.com distribute publish --title 'New Product' --content 'Details' --platforms 'linkedin,twitter' --image 'cover.jpg'",
            ],
            "schedule": [
                "sitecreat --site www.moduleslink.com distribute schedule --title 'Event' --content 'Details' --time '2024-01-15 10:00'",
                "sitecreat --site www.moduleslink.com distribute schedule --title 'Event' --content 'Details' --time '2024-01-15 10:00' --platforms 'linkedin'",
                "sitecreat --site www.moduleslink.com distribute schedule --title 'Event' --content 'Details' --time '2024-01-15 10:00' --timezone 'Asia/Shanghai'",
            ],
            "campaign": [
                "sitecreat --site www.moduleslink.com distribute campaign --name 'Q1 Promotion'",
                "sitecreat --site www.moduleslink.com distribute campaign --name 'Q1 Promotion' --target 'US'",
                "sitecreat --site www.moduleslink.com distribute campaign --name 'Q1 Promotion' --platforms 'linkedin,twitter' --budget 5000",
            ],
        },
        "optimize": {
            "image": [
                "sitecreat --site www.moduleslink.com optimize image",
                "sitecreat --site www.moduleslink.com optimize image --path 'src/images'",
                "sitecreat --site www.moduleslink.com optimize image --format webp",
            ],
            "css": [
                "sitecreat --site www.moduleslink.com optimize css",
                "sitecreat --site www.moduleslink.com optimize css --minify",
                "sitecreat --site www.moduleslink.com optimize css --purge",
            ],
            "html": [
                "sitecreat --site www.moduleslink.com optimize html",
                "sitecreat --site www.moduleslink.com optimize html --minify",
                "sitecreat --site www.moduleslink.com optimize html --compress",
            ],
            "layout": [
                "sitecreat --site www.moduleslink.com optimize layout",
                "sitecreat --site www.moduleslink.com optimize layout --breakpoints '360,768,1200'",
                "sitecreat --site www.moduleslink.com optimize layout --responsive",
            ],
            "ai-enhance": [
                "sitecreat --site www.moduleslink.com optimize ai-enhance",
                "sitecreat --site www.moduleslink.com optimize ai-enhance --style 'modern'",
                "sitecreat --site www.moduleslink.com optimize ai-enhance --style 'minimal' --page 'product/*'",
            ],
        },
        "git": {
            "commit": [
                "sitecreat --site www.moduleslink.com git commit --message 'Update content'",
                "sitecreat --site www.moduleslink.com git commit --message 'feat: Add new product' --type feat",
                "sitecreat --site www.moduleslink.com git commit --message 'fix: Fix SEO issue' --type fix",
            ],
            "branch": [
                "sitecreat --site www.moduleslink.com git branch --list",
                "sitecreat --site www.moduleslink.com git branch --create 'feature/new-product'",
                "sitecreat --site www.moduleslink.com git branch --delete 'old-branch'",
            ],
            "changelog": [
                "sitecreat --site www.moduleslink.com git changelog",
                "sitecreat --site www.moduleslink.com git changelog --format markdown",
                "sitecreat --site www.moduleslink.com git changelog --from 'v1.0.0' --to 'v1.1.0'",
            ],
            "tag": [
                "sitecreat --site www.moduleslink.com git tag --name 'v1.0.0'",
                "sitecreat --site www.moduleslink.com git tag --name 'v1.0.0' --message 'Release'",
                "sitecreat --site www.moduleslink.com git tag --name 'v1.0.0' --push",
            ],
        },
        "cicd": {
            "test": [
                "sitecreat --site www.moduleslink.com cicd test",
                "sitecreat --site www.moduleslink.com cicd test --all",
                "sitecreat --site www.moduleslink.com cicd test --unit --integration",
            ],
            "pipeline": [
                "sitecreat --site www.moduleslink.com cicd pipeline --platform github",
                "sitecreat --site www.moduleslink.com cicd pipeline --platform gitlab",
                "sitecreat --site www.moduleslink.com cicd pipeline --platform github --branch 'main'",
            ],
            "coverage": [
                "sitecreat --site www.moduleslink.com cicd coverage",
                "sitecreat --site www.moduleslink.com cicd coverage --format html",
                "sitecreat --site www.moduleslink.com cicd coverage --threshold 80",
            ],
            "secrets": [
                "sitecreat --site www.moduleslink.com cicd secrets --list",
                "sitecreat --site www.moduleslink.com cicd secrets --set 'API_KEY=xxx'",
                "sitecreat --site www.moduleslink.com cicd secrets --delete 'OLD_KEY'",
            ],
        },
        "audit": {
            "list": [
                "sitecreat --site www.moduleslink.com audit list",
                "sitecreat --site www.moduleslink.com audit list --action 'deploy'",
                "sitecreat --site www.moduleslink.com audit list --date '2024-01-15'",
            ],
            "stats": [
                "sitecreat --site www.moduleslink.com audit stats",
                "sitecreat --site www.moduleslink.com audit stats --period 'month'",
                "sitecreat --site www.moduleslink.com audit stats --format json",
            ],
            "export": [
                "sitecreat --site www.moduleslink.com audit export",
                "sitecreat --site www.moduleslink.com audit export --format csv",
                "sitecreat --site www.moduleslink.com audit export --format json --date '2024-01-01' --to '2024-01-31'",
            ],
            "purge": [
                "sitecreat --site www.moduleslink.com audit purge --days 90",
                "sitecreat --site www.moduleslink.com audit purge --days 30",
                "sitecreat --site www.moduleslink.com audit purge --days 365 --confirm",
            ],
        },
        "build": {
            "__default__": [
                "sitecreat --site www.moduleslink.com build",
                "sitecreat --site www.moduleslink.com build --incremental",
                "sitecreat --site www.moduleslink.com build --lang en",
            ],
        },
        "init": {
            "__default__": [
                "sitecreat init --name www.moduleslink.com",
                "sitecreat init --name www.moduleslink.com --type 'industrial-b2b'",
                "sitecreat init --name www.moduleslink.com --languages 'en,zh'",
            ],
        },
        "serve": {
            "__default__": [
                "sitecreat --site www.moduleslink.com serve",
                "sitecreat --site www.moduleslink.com serve --hot",
                "sitecreat --site www.moduleslink.com serve --port 8080",
            ],
        },
        "clean": {
            "__default__": [
                "sitecreat --site www.moduleslink.com clean",
                "sitecreat --site www.moduleslink.com clean --target 'cache'",
                "sitecreat --site www.moduleslink.com clean --target 'all'",
            ],
        },
        "validate": {
            "__default__": [
                "sitecreat --site www.moduleslink.com validate",
                "sitecreat --site www.moduleslink.com validate --all",
                "sitecreat --site www.moduleslink.com validate --seo",
            ],
            "all": [
                "sitecreat --site www.moduleslink.com validate all",
                "sitecreat --site www.moduleslink.com validate all --format json",
                "sitecreat --site www.moduleslink.com validate all --verbose",
            ],
            "accessibility": [
                "sitecreat --site www.moduleslink.com validate accessibility",
                "sitecreat --site www.moduleslink.com validate accessibility --format json",
                "sitecreat --site www.moduleslink.com validate accessibility --strict",
            ],
            "links": [
                "sitecreat --site www.moduleslink.com validate links",
                "sitecreat --site www.moduleslink.com validate links --format json",
                "sitecreat --site www.moduleslink.com validate links --verbose",
            ],
            "responsive": [
                "sitecreat --site www.moduleslink.com validate responsive",
                "sitecreat --site www.moduleslink.com validate responsive --format json",
                "sitecreat --site www.moduleslink.com validate responsive --all",
            ],
            "html": [
                "sitecreat --site www.moduleslink.com validate html",
                "sitecreat --site www.moduleslink.com validate html --format json",
                "sitecreat --site www.moduleslink.com validate html --strict",
            ],
            "seo": [
                "sitecreat --site www.moduleslink.com validate seo",
                "sitecreat --site www.moduleslink.com validate seo --format json",
                "sitecreat --site www.moduleslink.com validate seo --page 'product/sensor-x1'",
            ],
            "performance": [
                "sitecreat --site www.moduleslink.com validate performance",
                "sitecreat --site www.moduleslink.com validate performance --format json",
                "sitecreat --site www.moduleslink.com validate performance --verbose",
            ],
            "i18n": [
                "sitecreat --site www.moduleslink.com validate i18n",
                "sitecreat --site www.moduleslink.com validate i18n --format json",
                "sitecreat --site www.moduleslink.com validate i18n --lang zh",
            ],
            "images": [
                "sitecreat --site www.moduleslink.com validate images",
                "sitecreat --site www.moduleslink.com validate images --format json",
                "sitecreat --site www.moduleslink.com validate images --optimize",
            ],
            "search": [
                "sitecreat --site www.moduleslink.com validate search",
                "sitecreat --site www.moduleslink.com validate search --format json",
                "sitecreat --site www.moduleslink.com validate search --rebuild",
            ],
            "visual-regression": [
                "sitecreat --site www.moduleslink.com validate visual-regression",
                "sitecreat --site www.moduleslink.com validate visual-regression --format json",
                "sitecreat --site www.moduleslink.com validate visual-regression --baseline",
            ],
        },
        "start": {
            "new": [
                "sitecreat start new",
                "sitecreat start new  # Follow wizard: name → type → languages → confirm",
                "sitecreat init --name www.moduleslink.com --type industrial-b2b --languages en,zh",
            ],
            "clone": [
                "sitecreat start clone",
                "sitecreat start clone  # Follow wizard: URL → name → languages → confirm",
                "sitecreat clone from-url --name www.moduleslink.com --url 'https://www.moduleslink.com'",
            ],
            "optimize": [
                "sitecreat start optimize",
                "sitecreat start optimize  # Follow wizard: site → seo/geo/both → confirm",
                "sitecreat --site www.moduleslink.com seo optimize && sitecreat --site www.moduleslink.com geo optimize",
            ],
            "deploy": [
                "sitecreat start deploy",
                "sitecreat start deploy  # Follow wizard: site → build → target → confirm",
                "sitecreat --site www.moduleslink.com deploy auto --server prod",
            ],
            "workflow": [
                "sitecreat start workflow",
                "sitecreat start workflow  # Complete: clone → content → optimize → build → deploy",
                "sitecreat start new && sitecreat --site www.moduleslink.com build && sitecreat --site www.moduleslink.com deploy",
            ],
        },
        "clone": {
            "from-url": [
                "sitecreat clone from-url --name www.moduleslink.com --url 'https://www.moduleslink.com'",
                "sitecreat clone from-url --name www.moduleslink.com --url 'https://www.moduleslink.com' --site-type 'industrial-b2b'",
                "sitecreat clone from-url --name www.moduleslink.com --url 'https://www.moduleslink.com' --languages 'en,zh,de' --no-build",
            ],
            "from-local": [
                "sitecreat clone from-local --name www.moduleslink.com --path '/path/to/files'",
                "sitecreat clone from-local --name www.moduleslink.com --path '/path/to/files' --site-type 'blog'",
                "sitecreat clone from-local --name www.moduleslink.com --path '/path/to/files' --languages 'en,zh'",
            ],
            "status": [
                "sitecreat clone status --site www.moduleslink.com",
                "sitecreat clone status --site www.moduleslink.com --format json",
                "sitecreat clone status --site www.moduleslink.com --verbose",
            ],
        },
        "cms": {
            "start": [
                "sitecreat --site www.moduleslink.com cms start",
                "sitecreat --site www.moduleslink.com cms start --port 8080 --host 0.0.0.0",
                "sitecreat --site www.moduleslink.com cms start --https --foreground",
            ],
            "stop": [
                "sitecreat --site www.moduleslink.com cms stop",
            ],
            "status": [
                "sitecreat --site www.moduleslink.com cms status",
            ],
            "user-add": [
                "sitecreat --site www.moduleslink.com cms user-add --username 'admin' --password 'secure123' --role admin",
                "sitecreat --site www.moduleslink.com cms user-add --username 'editor' --password 'editor456' --role editor --email 'editor@example.com'",
                "sitecreat --site www.moduleslink.com cms user-add --username 'viewer' --password 'viewer789' --role viewer",
            ],
            "user-list": [
                "sitecreat --site www.moduleslink.com cms user-list",
            ],
            "api-keygen": [
                "sitecreat --site www.moduleslink.com cms api-keygen --name 'my-app-key' --role admin",
                "sitecreat --site www.moduleslink.com cms api-keygen --name 'read-only-key' --role viewer",
                "sitecreat --site www.moduleslink.com cms api-keygen --name 'editor-key' --role editor",
            ],
            "api-keys": [
                "sitecreat --site www.moduleslink.com cms api-keys",
            ],
            "api-revoke": [
                "sitecreat --site www.moduleslink.com cms api-revoke --key-id 'sk-abc123'",
            ],
            "dashboard": [
                "sitecreat --site www.moduleslink.com cms dashboard",
            ],
            "audit-log": [
                "sitecreat --site www.moduleslink.com cms audit-log",
                "sitecreat --site www.moduleslink.com cms audit-log --limit 100",
                "sitecreat --site www.moduleslink.com cms audit-log --action 'login'",
            ],
            "roles": [
                "sitecreat --site www.moduleslink.com cms roles",
            ],
            "permissions": [
                "sitecreat --site www.moduleslink.com cms permissions --role admin",
                "sitecreat --site www.moduleslink.com cms permissions --role editor",
                "sitecreat --site www.moduleslink.com cms permissions --role viewer",
            ],
            "routes": [
                "sitecreat --site www.moduleslink.com cms routes",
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
        "start": "Interactive wizards for common workflows (new/clone/optimize/deploy/workflow)",
        "clone": "Clone existing website from URL or local files (from-url/from-local/status)",
        "cms": "Web CMS backend (start/stop/status/user/api/dashboard/audit)",
    }

    SCENARIOS = [
        {
            "title": "Complete End-to-End Workflow (Create → Optimize → Deploy → CMS)",
            "commands": [
                ("sitecreat start new", "Interactive wizard: create new site (4 steps)"),
                ("sitecreat --site www.moduleslink.com build", "Build static website"),
                ("sitecreat --site www.moduleslink.com seo optimize", "SEO optimization"),
                ("sitecreat --site www.moduleslink.com i18n enable zh de ja", "Enable multi-language"),
                ("sitecreat --site www.moduleslink.com optimize image", "Optimize images"),
                ("sitecreat --site www.moduleslink.com validate all", "Full validation check"),
                ("sitecreat --site www.moduleslink.com deploy check", "Pre-deployment check"),
                ("sitecreat --site www.moduleslink.com deploy auto --server prod", "Deploy to production"),
                ("sitecreat --site www.moduleslink.com cms start", "Start Web CMS for content management"),
                ("sitecreat --site www.moduleslink.com cms user-add --username admin --password secret --role admin", "Add admin user"),
            ],
        },
        {
            "title": "Create and deploy new site",
            "commands": [
                ("sitecreat init --name www.moduleslink.com", "Initialize site"),
                ("sitecreat --site www.moduleslink.com content add-product --slug 'my-product' --title 'My Product'", "Add product"),
                ("sitecreat --site www.moduleslink.com build", "Build website"),
                ("sitecreat --site www.moduleslink.com deploy check", "Pre-deployment check (25-item self-test)"),
                ("sitecreat --site www.moduleslink.com deploy smoke-test", "Smoke test"),
                ("sitecreat --site www.moduleslink.com deploy auto --server prod", "Auto deployment"),
            ],
        },
        {
            "title": "AI-Powered Content Deployment",
            "commands": [
                ("sitecreat --site www.moduleslink.com smart deploy --from-text 'New product description...' --type product --perfect", "7-step perfect workflow"),
                ("sitecreat --site www.moduleslink.com model list", "List all available AI models"),
                ("sitecreat --site www.moduleslink.com model select --provider openai", "Select AI provider"),
            ],
        },
        {
            "title": "Multi-language Translation",
            "commands": [
                ("sitecreat --site www.moduleslink.com i18n enable zh de ja", "Enable multi-language"),
                ("sitecreat --site www.moduleslink.com i18n translate --all", "Translate all content"),
                ("sitecreat --site www.moduleslink.com i18n glossary --add 'Sensor:Sensor'", "Add glossary term"),
            ],
        },
        {
            "title": "SEO Optimization",
            "commands": [
                ("sitecreat --site www.moduleslink.com seo sitemap", "Generate sitemap"),
                ("sitecreat --site www.moduleslink.com seo robots", "Generate robots.txt"),
                ("sitecreat --site www.moduleslink.com seo schema --type Organization", "Generate schema markup"),
                ("sitecreat --site www.moduleslink.com seo audit", "SEO audit report"),
            ],
        },
        {
            "title": "Design System",
            "commands": [
                ("sitecreat --site www.moduleslink.com design palette --primary '#1a73e8'", "Configure color palette"),
                ("sitecreat --site www.moduleslink.com design typography --headings 'Inter'", "Configure typography"),
                ("sitecreat --site www.moduleslink.com layout grid --columns 12 --gap 24", "Configure grid system"),
                ("sitecreat --site www.moduleslink.com color contrast --text '#333' --bg '#fff'", "Check color contrast"),
            ],
        },
        {
            "title": "Promotional Material & Distribution",
            "commands": [
                ("sitecreat --site www.moduleslink.com promo generate --type product", "Generate materials"),
                ("sitecreat --site www.moduleslink.com distribute publish --title 'New Product' --content 'Details' --platforms 'linkedin,twitter'", "Multi-platform distribution"),
            ],
        },
        {
            "title": "Security & Compliance",
            "commands": [
                ("sitecreat --site www.moduleslink.com security audit", "Security audit"),
                ("sitecreat --site www.moduleslink.com security scan --target all", "Full security scan"),
                ("sitecreat --site www.moduleslink.com compliance check --all", "Full compliance check"),
                ("sitecreat --site www.moduleslink.com compliance pii --scan", "PII leak detection"),
            ],
        },
        {
            "title": "Validation & Testing",
            "commands": [
                ("sitecreat --site www.moduleslink.com validate all", "Full validation"),
                ("sitecreat --site www.moduleslink.com validate accessibility", "Accessibility validation"),
                ("sitecreat --site www.moduleslink.com validate links", "Link checking"),
                ("sitecreat --site www.moduleslink.com validate responsive", "Responsive validation"),
            ],
        },
        {
            "title": "Navigation & Forms",
            "commands": [
                ("sitecreat --site www.moduleslink.com navigation 404-generate", "Generate smart 404 pages"),
                ("sitecreat --site www.moduleslink.com navigation list", "View route list"),
                ("sitecreat --site www.moduleslink.com forms create --type contact --name 'contact'", "Create form"),
                ("sitecreat --site www.moduleslink.com forms list", "View form list"),
            ],
        },
        {
            "title": "Server Management",
            "commands": [
                ("sitecreat --site www.moduleslink.com server nginx-config --server prod --domain 'www.example.com'", "Generate Nginx config"),
                ("sitecreat --site www.moduleslink.com deploy dns-check --server prod", "DNS check"),
            ],
        },
        {
            "title": "CI/CD Testing",
            "commands": [
                ("sitecreat --site www.moduleslink.com cicd test --all", "Run all tests"),
                ("sitecreat --site www.moduleslink.com validate visual-regression", "Visual regression testing"),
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
        base_cmd = f"sitecreat --site www.moduleslink.com {group_name} {cmd_name}"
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

        beginners_section = click.style("[Interactive Wizards (Recommended for Beginners)]", fg="cyan", bold=True)
        beginners_section += "\n"
        beginners_section += "\n  " + click.style("sitecreat start new", fg="yellow") + "          # Create new site (4 steps)"
        beginners_section += "\n  " + click.style("sitecreat start clone", fg="yellow") + "        # Clone existing website (4 steps)"
        beginners_section += "\n  " + click.style("sitecreat start optimize", fg="yellow") + "     # SEO/GEO optimization (3 steps)"
        beginners_section += "\n  " + click.style("sitecreat start deploy", fg="yellow") + "       # Deploy to production (4 steps)"
        beginners_section += "\n  " + click.style("sitecreat start workflow", fg="yellow") + "     # Complete end-to-end workflow"
        beginners_section += "\n"
        beginners_section += "\n  " + click.style("Tips:", fg="bright_black") + " Each wizard provides step-by-step guidance,"
        beginners_section += "\n" + " " * 4 + "default values, confirmation before execution,"
        beginners_section += "\n" + " " * 4 + "and next steps after completion."
        sections.append(beginners_section)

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

        help_section = click.style("[How to Get Help]", fg="cyan", bold=True)
        help_section += "\n"
        help_section += "\n  " + click.style("sitecreat --help", fg="yellow") + "                      # Show this help message"
        help_section += "\n  " + click.style("sitecreat start --help", fg="yellow") + "                # View all interactive wizards"
        help_section += "\n  " + click.style("sitecreat start new --help", fg="yellow") + "            # View new site wizard details"
        help_section += "\n  " + click.style("sitecreat start clone --help", fg="yellow") + "          # View clone wizard details"
        help_section += "\n"
        help_section += "\n  " + click.style("sitecreat clone --help", fg="yellow") + "                # View cloning commands"
        help_section += "\n  " + click.style("sitecreat clone from-url --help", fg="yellow") + "       # View from-url command details"
        help_section += "\n  " + click.style("sitecreat init --help", fg="yellow") + "                 # View init command details"
        help_section += "\n  " + click.style("sitecreat build --help", fg="yellow") + "                # View build command details"
        help_section += "\n  " + click.style("sitecreat serve --help", fg="yellow") + "                # View serve command details"
        help_section += "\n"
        help_section += "\n  " + click.style("sitecreat <command-group> --help", fg="yellow") + "  View any command group details"
        help_section += "\n  " + click.style("sitecreat <command> <subcommand> --help", fg="yellow") + "  View any subcommand parameters"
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
