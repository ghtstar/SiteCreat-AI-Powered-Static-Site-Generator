#!/usr/bin/env python3
"""Generate all engine/cmds_*.py command group files

Simple and reliable generator: Each subcommand uses @group.command + @click.option standard pattern.
"""

from pathlib import Path
import re

# command组定义
# 格式: (file名, 组名, help text, [command, ...])
# command: (name, help, [option_specs])
# option_spec: "--name"  ("--name", "dest", {kwargs})  ("--name", {kwargs})
#   flag: is_flag=True autoadd
#   type 'json,yaml': auto-convert click.Choice

GROUPS = [
    ("cmds_seo.py", "seo", "SEO optimization", [
        ("audit", "Full SEO audit", []),
        ("sitemap", "Generate sitemap", []),
        ("diagnose", "Google Search Console diagnosis", []),
        ("submit", "Submit sitemap to search engines", []),
        ("keywords", "Keyword engine", [("--page", {})]),
        ("cluster", "Content clustering strategy", []),
        ("semantic", "Semantic SEO & entity building", []),
        ("image-seo", "Image SEO deep optimization", []),
        ("voice-search", "Voice search optimization", []),
        ("report", "SEO report", []),
        ("check-coverage", "Index coverage diagnosis", []),
        ("check-cwv", "Core Web Vitals diagnosis", []),
        ("check-sitemaps", "Sitemap status diagnosis", []),
        ("check-indexing", "Index status diagnosis", []),
        ("check-manual-actions", "Manual actions check", []),
        ("check-security", "Security issues check", []),
        ("check-mobile", "Mobile usability diagnosis", []),
        ("check-structured-data", "Structured data diagnosis", []),
    ]),
    ("cmds_design.py", "design", "Design system", [
        ("audit", "Design system audit", []),
        ("generate", "Generate design system CSS", []),
        ("preview", "Preview design system", []),
        ("export", "Export design tokens", [("--format", {"default": "json"})]),
    ]),
    ("cmds_browser.py", "browser", "Browser engine adaptation", [
        ("audit", "Browser compatibility audit", [("--engine", {}), ("--all", {"flag": True})]),
        ("css-check", "CSS property compatibility check", []),
        ("js-check", "JS API compatibility check", []),
        ("html-check", "HTML5 element compatibility check", []),
        ("screenshot", "Screenshot with specified engine and device", [("--engine", {"required": True}), ("--device", {"required": True})]),
        ("regression", "Full engine rendering regression test", [("--all", {"flag": True})]),
        ("fix", "Auto fix compatibility issues", [("--css", {"flag": True}), ("--js", {"flag": True}), ("--html", {"flag": True}), ("--all", {"flag": True})]),
        ("matrix", "Display browser compatibility matrix", []),
        ("list-engines", "List all supported browser engines", []),
        ("cn-test", "Chinese browser special test", []),
        ("report", "Generate browser compatibility report", [("--format", {"default": "text"})]),
    ]),
    ("cmds_crawl.py", "crawl", "Crawler engine", [
        ("fetch", "Crawl website", [("--url", {"required": True}), ("--depth", {"type": "int", "default": 3})]),
        ("competitor", "Competitor analysis", [("--url", {"required": True})]),
        ("stealth", "Anti-detection evaluation", [("--url", {"required": True})]),
        ("push-adapt", "Push adaptation - submit URL to search engines", [("--url", {"required": True})]),
        ("sitemap", "Crawl via sitemap_index.xml", [("--url", {"required": True})]),
    ]),
    ("cmds_migrate.py", "migrate", "Legacy site migration", [
        ("analyze", "Analyze legacy site", [("--url", {"required": True})]),
        ("import", "Import legacy site content", [("--url", {"required": True})]),
        ("map-urls", "Generate old URL→new URL mapping", []),
        ("generate-redirects", "Generate 301 redirect rules", []),
        ("seo-transfer", "SEO asset transfer", []),
        ("build", "Build from migrated content", [("--from-migration", {"flag": True})]),
        ("verify", "Verify migration results", []),
        ("update", "In-place legacy site update", [("--url", {"required": True}), ("--scope", {"default": "all"})]),
        ("monitor", "Post-migration SEO monitoring", [("--days", {"type": "int", "default": 90})]),
        ("report", "Migration report", []),
    ]),
    ("cmds_promo.py", "promo", "Promotion material auto-generation", [
        ("image", "AI generate promotional images", [("--type", {"default": "product"}), ("--product", {}), ("--style", {}), ("--batch", {"flag": True})]),
        ("video", "AI generate promotional videos", [("--type", {"default": "product"}), ("--product", {}), ("--duration", {"type": "int", "default": 30}), ("--multi-language", {"flag": True}), ("--batch", {"flag": True})]),
        ("copy", "Generate copywriting", [("--type", {"required": True, "type": "social,ad,email,press-release,blog-promo,forum"}), ("--product", {}), ("--platforms", {}), ("--campaign", {}), ("--sequence", {}), ("--topic", {}), ("--slug", {}), ("--batch", {"flag": True}), ("--ab-test", {"type": "int"})]),
        ("asset-list", "List promotion materials", [("--type", {}), ("--product", {})]),
        ("asset-export", "Export promotion materials", [("--id", {"required": True}), ("--format", {"required": True})]),
        ("asset-delete", "Delete promotion materials", [("--id", {"required": True})]),
        ("brand-kit", "Update brand asset package", [("--update", {"flag": True})]),
        ("engine", "Promotion material auto-generation engine", [("--start", {"flag": True})]),
        ("generate", "Generate promotion materials", [("--type", {"default": "all"})]),
        ("engine-start", "Start promotion engine", []),
        ("kit", "Promotion package", [("--type", {"required": True, "type": "product-launch,blog-promo,trend-jacking,case-study"}), ("--product", {}), ("--slug", {}), ("--topic", {}), ("--customer", {}), ("--perfect", {"flag": True})]),
    ]),
    ("cmds_backlink.py", "backlink", "Backlink building", [
        ("audit", "Comprehensive backlink audit", []),
        ("monitor", "Backlink monitoring", [("--start", {"flag": True}), ("--status", {"flag": True})]),
        ("competitor", "Competitor backlink analysis", [("--url", {"required": True})]),
        ("build", "Build backlinks", [("--strategy", {}), ("--all", {"flag": True})]),
        ("outreach", "Outreach", [("--generate", {"flag": True}), ("--send", {}), ("--followup", {"flag": True}), ("--track", {"flag": True}), ("--target-sites", {}), ("--name", {}), ("--template", {})]),
        ("report", "Backlink report", [("--period", {})]),
        ("toxic-check", "Toxic backlink detection", []),
        ("email", "Generate outreach emails", [("--target-site", {"required": True}), ("--template", {})]),
        ("extract-emails", "Extract emails from target site", [("--url", {"required": True})]),
        ("campaigns", "List all outreach campaigns", []),
    ]),
    ("cmds_ai.py", "ai", "AI model management", [
        ("list-models", "List all available models", []),
        ("test", "Test model availability", [("--model", {"required": True})]),
        ("health", "All models health status", []),
        ("cost", "Usage and cost statistics", [("--period", {}), ("--by-model", {"flag": True})]),
        ("budget", "Set budget", [("--set", {"nargs": 2})]),
        ("fallback", "Fallback chain", [("--show", {"flag": True}), ("--set", {"nargs": 2})]),
        ("provider", "Provider management", [("--add", {})]),
        ("models", "List available models (legacy API)", []),
    ]),
    ("cmds_compliance.py", "compliance", "Compliance check", [
        ("check", "Comprehensive compliance check", [("--robots", {"flag": True}), ("--copyright", {"flag": True}), ("--privacy", {"flag": True}), ("--all", {"flag": True}), ("--url", {})]),
        ("pii", "PII detection", [("--scan", {"flag": True})]),
        ("verify", "Information verification", [("--info", {"flag": True})]),
        ("credibility", "Credibility scoring", [("--score", {"flag": True}), ("--content", {})]),
        ("audit-log", "View compliance audit log", [("--show", {"flag": True})]),
        ("report", "Compliance report", []),
    ]),
    ("cmds_deploy.py", "deploy", "Deployment & server management", [
        ("server-add", "Add server", []),
        ("server-list", "List all servers", []),
        ("server-check", "Check server connection", [("--name", {"required": True})]),
        ("server-remove", "Remove server configuration", [("--name", {"required": True})]),
        ("server-config", "Auto configure server environment", [("--name", {"required": True})]),
        ("server-nginx", "Nginx configuration", [("--name", {"required": True}), ("--generate", {"flag": True})]),
        ("server-ssl", "SSL certificate", [("--name", {"required": True}), ("--install", {"flag": True}), ("--renew", {"flag": True})]),
        ("server-firewall", "Firewall", [("--name", {"required": True}), ("--configure", {"flag": True})]),
        ("auto", "One-click auto deployment", [("--server", {"required": True}), ("--strategy", {})]),
        ("rollback", "Rollback", [("--server", {"required": True}), ("--version", {})]),
        ("health-check", "Health check", [("--server", {"required": True})]),
        ("dns-check", "DNS configuration check", [("--server", {"required": True})]),
    ]),
    ("cmds_cms.py", "cms", "Web CMS backend", [
        ("start", "Start Web CMS", [("--port", {"type": "int", "default": 8000}), ("--host", {"default": "127.0.0.1"}), ("--https", {"flag": True})]),
        ("stop", "Stop Web CMS", []),
        ("status", "Check running status", []),
        ("user-add", "Add user", [("--username", {"required": True}), ("--password", {"required": True})]),
        ("user-list", "User list", []),
        ("user-remove", "Remove user", [("--username", {"required": True})]),
        ("user-role", "Modify user role", [("--username", {"required": True}), ("--role", {"required": True})]),
        ("api-keygen", "Generate API Key", [("--name", {})]),
        ("api-keys", "API Key list", []),
        ("api-revoke", "Revoke API Key", [("--key", {"required": True})]),
    ]),
    ("cmds_dev.py", "dev", "Developer tools", [
        ("serve", "Start local preview server", [("--hot", {"flag": True}), ("--port", {"type": "int", "default": 3000})]),
        ("build", "Build (development mode)", [("--incremental", {"flag": True}), ("--debug", {"flag": True}), ("--dry-run", {"flag": True})]),
        ("watch", "File monitoring + auto rebuild", []),
        ("lighthouse", "Lighthouse real-time scoring", [("--url", {"required": True})]),
        ("clean", "Clear cache", [("--cache", {"flag": True})]),
        ("doctor", "Environment diagnosis", []),
    ]),
    ("cmds_git.py", "git", "Git version control", [
        ("commit", "Commit changes", [("--message", {})]),
        ("branch", "Branch management", [("--name", {})]),
        ("merge", "Merge branch", [("--branch", {"required": True})]),
        ("rollback", "Rollback", [("--to", {})]),
        ("tag", "Create tag", [("--name", {})]),
        ("log", "View commit history", []),
        ("changelog", "Generate changelog", []),
        ("status", "Check status", []),
    ]),
    ("cmds_plugin.py", "plugin", "Plugin management", [
        ("list", "List installed plugins", []),
        ("install", "Install plugin", [("--name", {"required": True})]),
        ("uninstall", "Uninstall plugin", [("--name", {"required": True})]),
        ("enable", "Enable plugin", [("--name", {"required": True})]),
        ("disable", "Disable plugin", [("--name", {"required": True})]),
        ("create", "Create plugin skeleton", [("--name", {"required": True})]),
    ]),
    ("cmds_config.py", "config", "Configuration management", [
        ("show", "Show configuration", []),
        ("set", "Set configuration item", [("arg", "key"), ("arg", "value")]),
        ("get", "Get configuration item", [("arg", "key")]),
        ("credentials", "Check credential status", []),
        ("explain", "View linkage rules", []),
    ]),
    ("cmds_audit.py", "audit", "Operation audit & change logs", [
        ("list", "Audit log list", [("--user", {}), ("--action", {}), ("--date", {})]),
        ("export", "Export audit logs", [("--format", {"required": True}), ("--from", {}), ("--to", {})]),
        ("stats", "Audit statistics", []),
        ("search", "Full-text search audit logs", [("arg", "keyword")]),
    ]),
    ("cmds_cicd.py", "cicd", "CI/CD integration & automated testing", [
        ("init", "Initialize CI/CD configuration", [("--platform", {"required": True})]),
        ("test", "Run tests", [("--unit", {"flag": True}), ("--integration", {"flag": True}), ("--visual", {"flag": True}), ("--seo", {"flag": True}), ("--all", {"flag": True})]),
        ("coverage", "Test coverage report", []),
        ("generate", "Generate CI/CD configuration files", [("--platform", {"default": "github"})]),
        ("pipeline-status", "Pipeline status", []),
        ("pipeline-trigger", "Manually trigger pipeline", []),
        ("secrets", "Secrets management", [("--list", {"flag": True}), ("--set", {"nargs": 2})]),
    ]),
    ("cmds_server.py", "server", "Server deep management", [
        ("status", "Server status", []),
        ("ssh-keygen", "Generate SSH key", [("--name", {"required": True})]),
        ("ssh-copy-id", "Upload public key", [("--server", {"required": True})]),
        ("ssh-keys", "Key list", []),
        ("ssh-rotate", "Rotate keys", [("--server", {"required": True})]),
        ("ssh-test", "Connection test", [("--server", {"required": True})]),
        ("ssh-harden", "SSH security hardening", [("--server", {"required": True})]),
        ("info", "System information", [("--server", {"required": True})]),
        ("provision", "One-click environment provisioning", [("--server", {"required": True})]),
        ("nginx-config", "Nginx configuration", [("--server", {"required": True})]),
        ("nginx-test", "Nginx syntax check", [("--server", {"required": True})]),
        ("nginx-reload", "Reload Nginx", [("--server", {"required": True})]),
        ("php-config", "PHP configuration", [("--server", {"required": True})]),
        ("php-test", "PHP test", [("--server", {"required": True})]),
        ("smtp-config", "SMTP configuration", [("--server", {"required": True})]),
        ("smtp-test", "Email sending test", [("--server", {"required": True})]),
        ("firewall-config", "Firewall configuration", [("--server", {"required": True})]),
        ("firewall-audit", "Firewall audit", [("--server", {"required": True})]),
        ("fail2ban-install", "Install Fail2Ban", [("--server", {"required": True})]),
        ("cdn-config", "CDN configuration", [("--server", {"required": True})]),
        ("cdn-purge", "Purge CDN cache", [("--server", {"required": True})]),
        ("health", "Health check", [("--server", {"required": True})]),
        ("top", "Resource usage", [("--server", {"required": True})]),
        ("logs", "View logs", [("--server", {"required": True}), ("--tail", {"type": "int", "default": 50})]),
        ("backup", "Manual backup", [("--server", {"required": True})]),
        ("backup-list", "Backup list", [("--server", {"required": True})]),
        ("restore", "Restore", [("--server", {"required": True}), ("--backup", {"required": True})]),
    ]),
    ("cmds_gsc.py", "gsc", "Google Search Console", [
        ("connect", "Connect to GSC", []),
        ("verify", "Verify GSC connection", []),
        ("diagnose", "Full diagnosis", []),
        ("inspect-url", "URL inspection", [("--url", {"required": True})]),
        ("inspect-urls", "Batch URL inspection", [("--from-sitemap", {"flag": True})]),
        ("fix-issues", "Auto fix repairable issues", []),
        ("submit-sitemap", "Submit sitemap", []),
        ("submit-url", "Request indexing for single URL", [("--url", {"required": True})]),
        ("report", "Generate GSC diagnosis report", []),
    ]),
    ("cmds_rules.py", "rules", "AI adaptive rules engine (V1.4)", [
        ("update", "Fetch and update rules immediately", []),
        ("list", "List all rules", [("--category", {}), ("--status", {})]),
        ("show", "View rule details", [("--id", {"required": True})]),
        ("pending", "Pending rules", []),
        ("apply", "Apply rules", [("--id", {}), ("--all-safe", {"flag": True})]),
        ("dismiss", "Dismiss rules", [("--id", {"required": True}), ("--reason", {})]),
        ("history", "Rule change history", []),
        ("export", "Export rule package", [("--file", {"required": True})]),
        ("import", "Import rule package", [("--file", {"required": True}), ("--force", {"flag": True})]),
        ("sources", "List rule sources", []),
        ("add-source", "Add rule source", [("--url", {"required": True})]),
        ("anomalies", "Anomaly detection", []),
        ("auto-update", "Scheduled rule update management", [("--start", {"flag": True}), ("--status", {"flag": True}), ("--stop", {"flag": True})]),
    ]),
    ("cmds_daemon.py", "daemon", "24/7 daemon process (V1.6)", [
        ("start", "Start 24/7 daemon process", [("--foreground", {"flag": True}), ("--module", {})]),
        ("stop", "Stop daemon process", []),
        ("status", "Check running status", []),
        ("log", "View logs", [("--tail", {"type": "int", "default": 50}), ("--module", {}), ("--level", {}), ("--follow", {"flag": True})]),
        ("config", "Configuration management", [("--show", {"flag": True}), ("--edit", {"flag": True}), ("--set", {"nargs": 2}), ("--reset", {"flag": True})]),
        ("restart", "Restart daemon process", []),
    ]),
    ("cmds_smart.py", "smart", "AI intelligent content deployment", [
        ("deploy", "Smart deploy from multiple sources", [("--from-url", {}), ("--from-text", {}), ("--from-md", {}), ("--from-doc", {}), ("--from-image", {}), ("--from-competitor", {}), ("--from-video", {}), ("--from-mixed", {"flag": True}), ("--type", {"default": "product"}), ("--perfect", {"flag": True}), ("--auto-deploy", {"flag": True}), ("--auto-translate", {"flag": True}), ("--dry-run", {"flag": True})]),
        ("info", "Smart deployment engine info", []),
        ("list", "List deployed content", [("--type", {})]),
        ("watch", "Watch directory for auto-generation", [("--dir", {"required": True}), ("--type", {"default": "product"}), ("--auto-deploy", {"flag": True})]),
        ("batch", "Batch generation", [("--from-doc", {"required": True}), ("--auto-deploy", {"flag": True})]),
        ("quality-check", "Content quality scoring", [("--type", {"required": True}), ("--id", {"required": True})]),
        ("re-generate", "Re-generate", [("--type", {"required": True}), ("--id", {"required": True}), ("--creativity", {})]),
    ]),
    ("cmds_blog.py", "blog", "Blog management", [
        ("generate", "Generate blog post", [("--title", {"required": True}), ("--topic", {"required": True})]),
        ("list", "List blog posts", []),
    ]),
    ("cmds_geo.py", "geo", "GEO generative engine optimization", [
        ("audit", "GEO comprehensive audit", []),
        ("check-visibility", "AI engine visibility check", []),
        ("check-citation", "Keyword citation check", [("--keyword", {"required": True})]),
        ("optimize", "GEO optimization", [("--content", {"flag": True}), ("--schema", {"flag": True})]),
        ("generate-llms-txt", "Generate llms.txt", []),
        ("generate-fact-cards", "Generate fact cards", []),
        ("submit", "Submit to AI search engines", [("--engine", {}), ("--all", {"flag": True})]),
        ("monitor", "GEO monitoring", [("--start", {"flag": True}), ("--status", {"flag": True})]),
        ("report", "GEO report", []),
        ("competitor", "Competitor GEO comparison", []),
    ]),
    ("cmds_distribute.py", "distribute", "Multi-platform distribution", [
        ("all", "Distribute to all platforms", [("--product", {}), ("--auto-schedule", {"flag": True})]),
        ("platforms", "Distribute to specified platforms", [("--list", {"required": True}), ("--product", {})]),
        ("blog", "Blog promotion distribution", [("--slug", {"required": True}), ("--platforms", {})]),
        ("video", "Video distribution", [("--file", {"required": True}), ("--platforms", {})]),
        ("schedule", "Scheduled distribution", [("--time", {}), ("--platforms", {})]),
        ("results", "View distribution results", [("--campaign", {})]),
        ("calendar", "View promotion calendar", []),
        ("publish", "Publish content to multiple platforms", [("--title", {"required": True}), ("--content", {}), ("--platforms", {})]),
        ("engagement", "Auto engagement management", [("--auto-reply", {"flag": True})]),
        ("trend", "Trend", [("--scan", {"flag": True}), ("--auto-promo", {"flag": True})]),
        ("ab-test", "A/B testing", [("--start", {"flag": True}), ("--results", {"flag": True}), ("--campaign", {})]),
        ("platform-config", "Platform configuration management", [("--platform", {"required": True})]),
    ]),
    ("cmds_leads.py", "leads", "Lead conversion & CRM", [
        ("list", "Lead list", [("--status", {}), ("--score-min", {"type": "int"})]),
        ("show", "Lead details", [("--id", {"required": True})]),
        ("score", "AI lead scoring", [("--id", {"required": True})]),
        ("assign", "Assign lead", [("--id", {"required": True}), ("--to", {"required": True})]),
        ("followup", "Start follow-up sequence", [("--id", {"required": True}), ("--sequence", {"flag": True})]),
        ("nurture", "Start nurture sequence", [("--id", {"required": True})]),
        ("stats", "Lead statistics", [("--period", {})]),
        ("funnel", "Conversion funnel", [("--period", {})]),
        ("export", "Export lead data", [("--format", {"required": True})]),
        ("import", "Import lead data", [("--file", {"required": True})]),
        ("crm-sync", "CRM sync", [("--platform", {})]),
        ("auto-reply", "Auto-reply configuration", [("--config", {"flag": True})]),
    ]),
    ("cmds_revenue.py", "revenue", "Revenue tracking & ROI analysis", [
        ("dashboard", "Revenue overview dashboard", []),
        ("roi", "ROI analysis", [("--period", {}), ("--by-channel", {"flag": True})]),
        ("cac", "Customer acquisition cost analysis", [("--period", {})]),
        ("ltv", "Customer lifetime value", [("--period", {})]),
        ("channels", "Channel performance comparison", [("--period", {})]),
        ("funnel", "Conversion funnel analysis", [("--from", {"required": True}), ("--to", {"required": True})]),
        ("optimize", "AI optimization suggestions", [("--auto-apply-safe", {"flag": True})]),
        ("report", "Generate revenue report", [("--period", {}), ("--format", {"default": "text"})]),
        ("attribution", "Attribution analysis", [("--model", {})]),
        ("forecast", "Revenue forecast", [("--period", {})]),
    ]),
    ("cmds_affiliate.py", "affiliate", "Affiliate marketing & partners", [
        ("partner-add", "Add partner", [("--name", {"required": True}), ("--type", {"required": True})]),
        ("partner-list", "Partner list", [("--type", {})]),
        ("partner-link", "Generate exclusive referral link", [("--id", {"required": True})]),
        ("commission", "Commission", [("--calculate", {"flag": True}), ("--report", {"flag": True}), ("--period", {}), ("--partner", {})]),
        ("payout", "Commission payout", [("--partner", {"required": True}), ("--amount", {"type": "int", "required": True})]),
        ("kol-campaign", "KOL marketing campaign", [("--kol-id", {"required": True}), ("--product", {"required": True})]),
        ("dashboard", "Affiliate performance dashboard", []),
    ]),
    ("cmds_stealth.py", "stealth", "Crawler anti-detection", [
        ("check", "Detect target website anti-crawling level", [("--url", {"required": True})]),
        ("scan", "Scan target website protection measures", [("--url", {"required": True})]),
        ("fingerprint", "Browser fingerprint", [("--rotate", {"flag": True}), ("--show", {"flag": True})]),
        ("proxy", "Proxy pool", [("--status", {"flag": True}), ("--health", {"flag": True}), ("--rotate", {"flag": True}), ("--add", {})]),
        ("cleanup", "Erase all crawler traces", []),
        ("honeypot-check", "Honeypot trap detection", [("--url", {"required": True})]),
        ("test", "Test anti-detection effectiveness", [("--url", {"required": True})]),
        ("report", "Anti-detection effectiveness report", []),
    ]),
    ("cmds_push_adapt.py", "push-adapt", "Push adaptation", [
        ("analyze", "Analyze platform profile", [("--platform", {}), ("--all", {"flag": True})]),
        ("match", "Content-platform matching analysis", [("--content", {"required": True}), ("--platform", {"required": True})]),
        ("generate", "Generate platform-adapted version", [("--content", {"required": True}), ("--platform", {}), ("--all", {"flag": True})]),
        ("score", "Credibility scoring", [("--content", {"required": True}), ("--fix", {"flag": True})]),
        ("schedule", "Smart schedule push timing", [("--content", {"required": True}), ("--platform", {}), ("--auto", {"flag": True})]),
        ("track", "Track push effectiveness", [("--campaign", {"required": True})]),
        ("optimize", "Optimize push strategy based on data", [("--platform", {"required": True})]),
        ("report", "Push adaptation effectiveness report", [("--period", {})]),
    ]),
    ("cmds_color.py", "color", "Color cultural adaptation", [
        ("audit", "Color cultural conflict audit", [("--region", {}), ("--all", {"flag": True})]),
        ("check", "Product color scheme detection & suggestions", [("--product", {"required": True})]),
        ("suggest", "Generate color suggestions for specified region", [("--region", {"required": True})]),
        ("holiday", "Holiday color schemes", [("--list", {"flag": True}), ("--apply", {}), ("--auto", {"flag": True}), ("--start", {"flag": True}), ("--status", {"flag": True})]),
        ("generate-css", "Generate color CSS", []),
        ("report", "Color detection report", []),
        ("national-day", "National day color schemes", [("--list", {"flag": True}), ("--apply", {"flag": True}), ("--country", {}), ("--auto", {"flag": True}), ("--start", {"flag": True})]),
    ]),
    ("cmds_layout.py", "layout", "Regional layout adaptation", [
        ("audit", "Layout regional adaptation audit", [("--region", {})]),
        ("adapt", "Adapt layout for specified region", [("--region", {}), ("--all", {"flag": True})]),
        ("preview", "Preview layout for specified region", [("--region", {}), ("--device", {}), ("--all", {"flag": True})]),
        ("density", "Set regional information density", [("--set", {"required": True}), ("--region", {"required": True})]),
        ("cta", "CTA style regional adaptation", [("--adapt", {"flag": True}), ("--region", {"required": True})]),
        ("report", "Layout adaptation report", []),
        ("regional", "Regional layout adaptation", []),
        ("apply", "Apply regional layout", [("--region", {"required": True})]),
        ("regions", "List all regional layout configurations", []),
        ("optimize", "Layout optimization", []),
    ]),
    ("cmds_update.py", "update", "Legacy site incremental update", [
        ("check", "Check updatable items on legacy site", [("--url", {"required": True})]),
        ("apply", "Apply incremental updates to legacy site", [("--url", {"required": True}), ("--scope", {"required": True}), ("--dry-run", {"flag": True})]),
    ]),
    ("cmds_hybrid.py", "hybrid", "Local-AI hybrid execution", [
        ("status", "Show local-AI hybrid execution status", []),
        ("route", "Task routing", [("--show", {"flag": True}), ("--set", {"nargs": 2})]),
        ("cost", "Token cost", [("--estimate", {"flag": True}), ("--report", {"flag": True}), ("--task", {}), ("--period", {})]),
        ("budget", "Budget", [("--set", {"nargs": 2})]),
        ("cache", "Cache", [("--stats", {"flag": True})]),
        ("cost-estimate", "Cost estimation", [("--task", {})]),
    ]),
    ("cmds_optimize.py", "optimize", "Image/CSS/HTML optimization", [
        ("images", "Image optimization", [("--watermark", {"flag": True}), ("--resize", {"flag": True})]),
        ("css", "CSS optimization", []),
        ("html", "HTML optimization", []),
        ("layout", "Layout optimization", [("--auto", {"flag": True}), ("--device", {})]),
        ("typography", "Typography optimization", [("--auto", {"flag": True}), ("--lang", {})]),
        ("style", "AI style optimization", [("--analyze", {"flag": True}), ("--auto", {"flag": True}), ("--dark-mode", {"flag": True}), ("--generate", {"flag": True})]),
        ("all", "Full optimization", [("--auto", {"flag": True})]),
    ]),
    ("cmds_template.py", "template", "Template management", [
        ("clone", "Clone template from target website", [("--url", {"required": True}), ("--name", {})]),
        ("fetch", "Fetch from open-source template source", [("--source", {"required": True}), ("--name", {})]),
        ("scrape", "Scrape raw HTML from URL", [("--url", {"required": True}), ("--name", {})]),
        ("list", "List template library", [("--source", {}), ("--type", {})]),
        ("preview", "Preview template", [("--id", {"required": True})]),
        ("apply", "Install and set as current template", [("--id", {"required": True})]),
        ("remove", "Remove template", [("--id", {"required": True})]),
        ("search", "Search templates", [("--keyword", {"required": True})]),
        ("current", "View current template", []),
        ("sources", "List open-source template sources", []),
        ("generate-from-url", "Generate template by crawling website", [("--url", {"required": True}), ("--depth", {"type": "int", "default": 2}), ("--preview", {"flag": True})]),
        ("extract-design", "Extract design system", [("--url", {"required": True})]),
        ("extract-components", "Extract component structure", [("--url", {"required": True})]),
        ("extract-layout", "Extract layout structure", [("--url", {"required": True})]),
        ("ai-generate", "AI generate template", [("--industry", {"required": True}), ("--brand", {"required": True}), ("--style", {"required": True})]),
        ("hybrid", "Hybrid mode template generation", [("--reference-url", {"required": True}), ("--ai-style", {"required": True})]),
        ("wizard", "Interactive template creation wizard", []),
        ("score", "Template quality scoring", [("--name", {"required": True})]),
        ("compare", "Template comparison", [("--template-a", "template_a", {"required": True}), ("--template-b", "template_b", {"required": True})]),
    ]),
    ("cmds_validate.py", "validate", "Validate website", [
        ("visual-regression", "Multi-device visual regression test", []),
    ]),
    ("cmds_model.py", "model", "AI model management (legacy API)", [
        ("list", "List all available AI models", []),
        ("test", "Test AI model invocation", [("--prompt", {"required": True}), ("--provider", {}), ("--model", {})]),
    ]),
    ("cmds_system.py", "system", "System commands", [
        ("info", "Show system information", []),
        ("version", "Show version", []),
        ("update", "Check for updates", []),
        ("doctor", "Environment diagnosis", []),
    ]),
    ("cmds_fix.py", "fix", "Fix local website source directory", [
        ("fix", "Fix local website source directory", [("--dir", {"required": True}), ("--scope", {"default": "all"}), ("--backup", {"flag": True}), ("--dry-run", {"flag": True})]),
    ]),
    ("cmds_generate.py", "generate", "Generate site search index/sitemap/robots etc.", [
        ("search-index", "Generate site search index JSON", []),
        ("image-sitemap", "Generate image sitemap", []),
        ("sitemap", "Generate sitemap", []),
        ("robots", "Generate robots.txt", []),
        ("error-pages", "Generate error pages (404/500/403)", []),
        ("cookie-banner", "Generate Cookie consent banner", []),
        ("analytics", "Generate analytics tracking code", []),
        ("redirects", "Generate redirect rules", []),
    ]),
    ("cmds_search.py", "search", "Site search index", [
        ("rebuild", "Rebuild search index", []),
    ]),
]

# Python keywords/builtins conflict needs underscore suffix
import keyword as _kw
PY_KEYWORDS = set(_kw.kwlist)
PY_BUILTINS = {"list", "all", "format", "type", "filter", "input", "range", "id", "dir", "hash", "map", "set", "dict", "print", "open", "file", "str", "int", "float", "bool", "bytes"}
PY_RESERVED = PY_KEYWORDS | PY_BUILTINS


def py_name(s: str) -> str:
    """Convert command name to valid Python identifier"""
    n = s.replace("-", "_")
    if n in PY_RESERVED:
        n = n + "_"
    return n


def opt_decl_name(decl: str) -> str:
    """Extract dest name xxx_yyy from --xxx-yyy"""
    return decl.lstrip("-").replace("-", "_")


def render_option(opt_spec):
    """Render single option/argument decorator line

    opt_spec:
        ("--name", kwargs)        -> @click.option("--name", ...)
        ("--name", "dest", kwargs)-> @click.option("--name", "dest", ...)
        ("arg", "name")           -> @click.argument("name")
    """
    if opt_spec[0] == "arg":
        name = opt_spec[1]
        return f'    @click.argument("{name}")', py_name(name)

    if len(opt_spec) == 3:
        decl, dest, kw = opt_spec
    else:
        decl, kw = opt_spec
        dest = opt_decl_name(decl)

    if dest in PY_RESERVED:
        py_dest = dest + "_"
        needs_explicit_dest = True
    else:
        py_dest = dest
        needs_explicit_dest = False

    parts = [f'"{decl}"']
    if len(opt_spec) == 3:
        # Explicit dest provided
        parts.append(f'"{dest}"')
    elif needs_explicit_dest:
        # dest conflicts with Python keyword, need explicit specification
        parts.append(f'"{py_dest}"')

    kw_items = []
    for k, v in kw.items():
        if k == "type":
            if v == "int":
                kw_items.append("type=int")
            elif isinstance(v, str) and "," in v:
                choices = [c.strip() for c in v.split(",")]
                kw_items.append(f"type=click.Choice({choices!r})")
            else:
                kw_items.append(f"type={v!r}")
        elif k == "flag":
            if v:
                kw_items.append("is_flag=True")
        elif k == "nargs":
            kw_items.append(f"nargs={v}")
        else:
            kw_items.append(f"{k}={v!r}")
    if kw_items:
        parts.extend(kw_items)

    line = f'    @click.option({", ".join(parts)})'
    return line, py_dest


def generate_file(filename, group_name, group_help, commands, is_top_level=False):
    """Generate single command group file"""
    lines = [
        f'"""engine/{filename} — {group_name} command group\n\nImplemented per the specification document command list.\n"""\n\n',
        "from __future__ import annotations\n\n",
        "import click\n\n",
        "from .cmds_base import emit, make_group, opt, placeholder, require_site\n\n\n",
        "def register(cli, Ctx, pass_ctx):\n",
    ]
    if is_top_level:
        # 顶级command( fix)
        pass
    else:
        lines.append(f'    group = make_group(cli, "{group_name}", "{group_help}")\n\n')

    for cmd in commands:
        cmd_name, cmd_help, opt_specs = cmd
        func_name = py_name(cmd_name)

        # 装饰器
        if is_top_level:
            lines.append(f'    @cli.command(name="{cmd_name}", help="{cmd_help}")\n')
        else:
            lines.append(f'    @group.command(name="{cmd_name}", help="{cmd_help}")\n')

        # 选项
        param_names = []
        for o in opt_specs:
            line, dest = render_option(o)
            lines.append(line + "\n")
            param_names.append(dest)

        # 函定义
        params_str = "".join(", " + p for p in param_names)
        lines.append("    @click.pass_obj\n")
        lines.append(f"    def {func_name}(ctx{params_str}):\n")
        lines.append("        require_site(ctx)\n")

        # placeholder call
        kw_str = "".join(f", {p}={p}" for p in param_names)
        lines.append(f'        placeholder(ctx, "{group_name} {cmd_name}"{kw_str})\n\n')

    return "".join(lines)


def main():
    engine_dir = Path(__file__).parent
    total_cmds = 0
    for filename, group_name, group_help, commands in GROUPS:
        is_top_level = (filename == "cmds_fix.py")
        content = generate_file(filename, group_name, group_help, commands, is_top_level)
        path = engine_dir / filename
        path.write_text(content, encoding="utf-8")
        total_cmds += len(commands)
        print(f"  ✅ {filename}: {group_name} ({len(commands)} subcommands)")
    print(f"\n  Total: {len(GROUPS)} command groups, {total_cmds} subcommands")


if __name__ == "__main__":
    main()
