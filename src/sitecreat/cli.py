"""SiteCreat CLI — AI-powered static website generator

Full implementation of 170+ subcommands defined in the architecture document.
"""

import argparse
import json
import os
import sys

from . import commands


# ============================================================
# Global Context — Shared across all commands
# ============================================================

class Context:
    """Command execution context, carrying global options and site information"""

    def __init__(self, args):
        self.site = getattr(args, "site", None)
        self.lang = getattr(args, "lang", None)
        self.region = getattr(args, "region", None)
        self.debug = getattr(args, "debug", False)
        self.no_ai = getattr(args, "no_ai", False)
        self.dry_run = getattr(args, "dry_run", False)
        self.verbose = getattr(args, "verbose", False)
        self.quiet = getattr(args, "quiet", False)
        self.format = getattr(args, "format", "text")
        self.perfect = getattr(args, "perfect", False)
        self.auto = getattr(args, "auto", False)
        self.site_dir = None
        if self.site:
            sites_base = os.environ.get("SITECREAT_SITES_DIR", "sites")
            self.site_dir = os.path.join(sites_base, self.site)

    def require_site(self):
        """Require site to exist, exit otherwise"""
        if not self.site:
            print("Error: --site <name> is required")
            sys.exit(1)
        if not self.site_dir or not os.path.isdir(self.site_dir):
            print(f"Error: Site does not exist: {self.site_dir or self.site}")
            print(f"Use 'sitecreat init --name {self.site}' to create the site")
            sys.exit(1)

    def output(self, data, force_format=None):
        """Output data in specified format"""
        fmt = force_format or self.format
        if fmt == "json":
            print(json.dumps(data, indent=2, ensure_ascii=False, default=str))
        elif fmt == "yaml":
            import yaml
            print(yaml.dump(data, allow_unicode=True, default_flow_style=False, sort_keys=False))
        else:
            if isinstance(data, (dict, list)):
                print(json.dumps(data, indent=2, ensure_ascii=False, default=str))
            else:
                print(data)


def get_sites_base():
    return os.environ.get("SITECREAT_SITES_DIR", "sites")


# ============================================================
# Main Entry
# ============================================================

def main():
    epilog = """
[Command Structure]
  sitecreat [global options] <command group> <subcommand> [options]

──────────────────────────────────────────────────────────────────────────────

[Global Options]
  --site Specify site name (e.g.: --site moduleslink)
  --lang Specify language code (e.g.: zh, en, de, ja)
  --region Specify region code (e.g.: CN, US, DE, JP)
  --debug Debug mode (skip AI/detailed logs/template override)
  --no-ai Local execution only (no AI calls)
  --dry-run Dry run (preview operations, don't execute)
  --verbose Verbose output (show complete execution process)
  --quiet Quiet mode (show only critical information)
  --format Output format (json/table/text/yaml)
  --config Specify config file path
  --perfect Perfect mode (full dimension checks + auto-fix)
  --auto Fully automatic mode (no interactive confirmation)

──────────────────────────────────────────────────────────────────────────────

[Common Usage Examples]

  1. Create and deploy new site
    $ sitecreat init --name moduleslink  # Initialize site
    $ sitecreat --site moduleslink content add-product --slug 'my-product' --title 'My Product'  # Add product
    $ sitecreat --site moduleslink build  # Build website
    $ sitecreat --site moduleslink deploy auto  # Auto deploy

  2. AI Smart Content Deployment
    $ sitecreat --site moduleslink smart deploy --from-text 'New product description...' --type product --perfect  # 7-step perfect workflow

  3. Multi-language Translation
    $ sitecreat --site moduleslink i18n enable zh de ja  # Enable multi-language
    $ sitecreat --site moduleslink i18n translate --all  # Translate all content

  4. SEO Optimization
    $ sitecreat --site moduleslink seo sitemap  # Generate sitemap
    $ sitecreat --site moduleslink seo audit  # SEO audit report
    $ sitecreat --site moduleslink seo keywords --page 'my-product'  # Keyword analysis

  5. Promo Asset Generation & Distribution
    $ sitecreat --site moduleslink promo generate --type product  # Generate assets
    $ sitecreat --site moduleslink distribute publish --title 'New Product' --content 'Details' --platforms 'linkedin,twitter'  # Multi-platform distribution

  6. Server Management
    $ sitecreat --site moduleslink server nginx-config --server prod --domain 'www.moduleslink.com'  # Generate Nginx config
    $ sitecreat --site moduleslink deploy dns-check --server prod  # DNS check

  7. CI/CD Testing
    $ sitecreat --site moduleslink cicd test --all  # Run all tests
    $ sitecreat --site moduleslink validate visual-regression  # Visual regression testing

  8. One-Click New Site Creation
    $ sitecreat clone from-url --url 'https://www.moduleslink.com/sitemap_index.xml' --name moduleslink  # Create from website
    $ sitecreat clone from-local --path ./moduleslink --name moduleslink  # Create from local directory

  9. Version Control & Deployment
    $ sitecreat --site moduleslink git init  # Initialize Git repository
    $ sitecreat --site moduleslink git commit -m 'Update content'  # Commit changes
    $ sitecreat --site moduleslink git deploy  # Git deploy

  10. Advanced Features
    $ sitecreat stealth check --url 'https://www.moduleslink.com'  # Anti-detection assessment
    $ sitecreat compliance check --site moduleslink  # Compliance check
    $ sitecreat daemon status  # Daemon status

──────────────────────────────────────────────────────────────────────────────

[Command Group Categories]

  Core Features: init  build  serve  clean  validate  clone
  Content Management: content  blog
  AI Intelligence: smart  ai  model
  SEO Optimization: seo  gsc  search  backlink
  Promo Marketing: promo  distribute  leads  revenue  affiliate
  Internationalization: i18n  color  layout  geo
  Optimization Engine: optimize  design  template
  Operations: server  deploy  audit  cicd  git  ops
  Advanced: crawl  compliance  rule  rules  stealth  push-adapt
  Utilities: config  cms  dev  plugin  migrate  update  hybrid  daemon  system  fix  generate  browser

──────────────────────────────────────────────────────────────────────────────

[Global Commands (no --site required)]
  system  dev  plugin  ai  model  hybrid  cicd  config  audit  gsc  cms  server  daemon  clean  design  template  stealth  update
"""

    parser = argparse.ArgumentParser(
        prog="sitecreat",
        description="SiteCreat — AI-powered static website generator (170+ commands fully implemented)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=epilog,
    )

    # Global options
    parser.add_argument("--site", help="Specify site name (required, e.g.: --site moduleslink)")
    parser.add_argument("--lang", help="Specify language code (e.g.: zh, en, de, ja)")
    parser.add_argument("--region", help="Specify region code (e.g.: CN, US, DE, JP)")
    parser.add_argument("--debug", action="store_true", help="Debug mode (skip AI/detailed logs/template override)")
    parser.add_argument("--no-ai", action="store_true", help="Local execution only (no AI calls)")
    parser.add_argument("--dry-run", action="store_true", help="Dry run (preview operations, don't execute)")
    parser.add_argument("--verbose", action="store_true", help="Verbose output (show complete execution process)")
    parser.add_argument("--quiet", action="store_true", help="Quiet mode (show only critical information)")
    parser.add_argument("--format", choices=["json", "table", "text", "yaml"], default="text", help="Output format (json/table/text/yaml)")
    parser.add_argument("--config", help="Specify config file path")
    parser.add_argument("--perfect", action="store_true", help="Perfect mode (full dimension checks + auto-fix)")
    parser.add_argument("--auto", action="store_true", help="Fully automatic mode (no interactive confirmation)")
    parser.add_argument("--version", action="version", version="sitecreat 2.0.0")

    subparsers = parser.add_subparsers(dest="command", metavar="<command>")

    # Register all command groups
    commands.register_all(subparsers)

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    ctx = Context(args)

    # init command doesn't require an existing site
    if args.command == "init":
        commands.core.cmd_init(args, ctx)
        return

    # fix command doesn't require a site
    if args.command == "fix":
        commands.migration.cmd_fix(args, ctx)
        return

    # Global commands don't require site: system/dev/plugin/ai/model/hybrid/cicd/config/audit/gsc/cms/server/daemon/clean/design/template/stealth/update
    GLOBAL_NO_SITE = ("system", "dev", "plugin", "ai", "model", "hybrid",
                      "cicd", "config", "audit", "gsc", "cms", "server", "daemon", "clean", "design", "template", "stealth", "update")
    if args.command in GLOBAL_NO_SITE:
        handler = commands.GLOBAL_HANDLERS.get(args.command) or commands.HANDLERS.get(args.command)
        if handler:
            handler(args, ctx)
            return

    # Other commands require site
    handler = commands.HANDLERS.get(args.command)
    if handler:
        if args.command not in ("init", "fix") and args.command not in GLOBAL_NO_SITE:
            ctx.require_site()
        handler(args, ctx)
    else:
        print(f"Unknown command: {args.command}")
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()