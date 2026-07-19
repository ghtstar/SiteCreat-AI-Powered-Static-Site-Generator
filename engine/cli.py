"""engine/cli.py — sitecreat unified CLI entry point (click framework)

Specification 23.10 / 23.11.1:
- Command structure: sitecreat <category> --<action> [--<option> <value>] [--flag]
- Global options: --site / --lang / --region / --debug / --no-ai / --dry-run / --verbose / --quiet / --format / --config / --perfect / --auto
- Command categories: 57 categories, 544+ subcommands
"""

from __future__ import annotations

import sys

import click

from .cli_group import SiteCreatGroup
from .core.config_loader import ConfigLoader
from .core.utils import error, echo


# ============================================================
# Global context object
# ============================================================

class Ctx:
    """Context passed to all commands"""

    def __init__(self, click_ctx: click.Context):
        self.click_ctx = click_ctx
        opts = click_ctx.params or {}
        self.site = opts.get("site")
        self.lang = opts.get("lang")
        self.region = opts.get("region")
        self.debug = opts.get("debug", False)
        self.no_ai = opts.get("no_ai", False)
        self.dry_run = opts.get("dry_run", False)
        self.verbose = opts.get("verbose", False)
        self.quiet = opts.get("quiet", False)
        self.format = opts.get("format", "text")
        self.config_path = opts.get("config")
        self.perfect = opts.get("perfect", False)
        self.auto = opts.get("auto", False)

        # Load merged configuration
        self.config = ConfigLoader(site=self.site, config_path=self.config_path).all()

    def output(self, data, force_format: str | None = None):
        """Output data in specified format"""
        fmt = force_format or self.format
        if fmt == "json":
            import json
            click.echo(json.dumps(data, indent=2, ensure_ascii=False, default=str))
        elif fmt == "yaml":
            import yaml
            click.echo(yaml.dump(data, allow_unicode=True, default_flow_style=False, sort_keys=False))
        elif fmt == "table" and isinstance(data, list) and data and isinstance(data[0], dict):
            from .core.utils import table
            table(data)
        else:
            if isinstance(data, (dict, list)):
                import json
                click.echo(json.dumps(data, indent=2, ensure_ascii=False, default=str))
            else:
                click.echo(data)

    def require_site(self):
        """Require site to exist"""
        if not self.site:
            error("Please specify --site <name>")
            sys.exit(1)
        from .core.utils import site_path
        if not site_path(self.site).exists():
            error(f"Site does not exist: {self.site}")
            click.echo(f"Use 'sitecreat init --name {self.site}' to create site")
            sys.exit(1)


pass_ctx = click.make_pass_decorator(Ctx)


# ============================================================
# Main command group + global options
# ============================================================

@click.group(cls=SiteCreatGroup, context_settings={"help_option_names": ["-h", "--help"]})
@click.option("--site", default=None, help="Specify site name (required, e.g.: www.moduleslink.com)")
@click.option("--lang", default=None, help="Specify language code (e.g.: zh, en, de)")
@click.option("--region", default=None, help="Specify region code (e.g.: CN, US, DE)")
@click.option("--debug", is_flag=True, help="Debug mode (no AI calls/verbose logging/template substitution)")
@click.option("--no-ai", "no_ai", is_flag=True, help="Local execution only (skip all AI calls)")
@click.option("--dry-run", "dry_run", is_flag=True, help="Dry run (preview operations, no actual execution)")
@click.option("--verbose", is_flag=True, help="Verbose output (show full execution process)")
@click.option("--quiet", is_flag=True, help="Quiet mode (show only critical information)")
@click.option(
    "--format",
    type=click.Choice(["json", "table", "text", "yaml"]),
    default="text",
    help="Output format (json/table/text/yaml)",
)
@click.option("--config", "config", default=None, type=click.Path(), help="Specify configuration file path")
@click.option("--perfect", is_flag=True, help="Perfect mode (full-dimension checks + auto-fix)")
@click.option("--auto", "auto", is_flag=True, help="Fully automatic mode (no interactive confirmation)")
@click.version_option(version="2.0.0", prog_name="sitecreat")
@click.pass_context
def cli(ctx, site, lang, region, debug, no_ai, dry_run, verbose, quiet, format, config, perfect, auto):
    """SiteCreat AI-Powered Static Site Generator

Quick Start Guide for Beginners:
  1. Create a new site:          sitecreat init --name www.moduleslink.com --type industrial-b2b
  2. Clone an existing website:  sitecreat clone from-url --name www.moduleslink.com --url https://example.com
  3. Build your site:            sitecreat --site www.moduleslink.com build
  4. Preview locally:            sitecreat --site www.moduleslink.com serve
  5. Deploy to production:       sitecreat --site www.moduleslink.com deploy

Interactive Wizards (Recommended for Beginners):
  sitecreat start new          # Guided site creation (4 steps)
  sitecreat start clone        # Guided website cloning (4 steps)
  sitecreat start optimize     # Guided SEO/GEO optimization (3 steps)
  sitecreat start deploy       # Guided deployment (4 steps)
  sitecreat start workflow     # Complete end-to-end workflow

How to Get Help:
  sitecreat --help                      # Show this help message
  sitecreat start --help                # View all interactive wizards
  sitecreat start new --help            # View new site wizard details
  sitecreat start clone --help          # View clone wizard details
  sitecreat clone --help                # View cloning commands
  sitecreat clone from-url --help       # View from-url command details
  sitecreat init --help                 # View init command details
  sitecreat build --help                # View build command details
  sitecreat serve --help                # View serve command details
  sitecreat --site www.moduleslink.com build --help  # View build with site context

Common Workflows:
  # Create site → build → preview → deploy
  sitecreat init --name www.moduleslink.com
  sitecreat --site www.moduleslink.com build
  sitecreat --site www.moduleslink.com serve
  sitecreat --site www.moduleslink.com deploy

  # Clone website → build → optimize → deploy
  sitecreat clone from-url --name www.moduleslink.com --url https://example.com --languages en,zh
  sitecreat --site www.moduleslink.com seo optimize
  sitecreat --site www.moduleslink.com build
  sitecreat --site www.moduleslink.com deploy

  # Using interactive wizard (recommended for beginners)
  sitecreat start workflow
  # Follow prompts to complete the entire workflow

Global Options:
  --site <name>     - Specify site name (required for build/serve/deploy)
  --lang <code>     - Specify language code (e.g., zh, en, de)
  --region <code>   - Specify region code (e.g., CN, US, DE)
  --debug           - Enable debug mode
  --no-ai           - Skip all AI calls (local execution only)
  --dry-run         - Preview operations without execution
  --verbose         - Show detailed output
  --quiet           - Show only critical information
  --format <fmt>    - Output format: json/table/text/yaml
  --config <path>   - Specify custom config file
  --perfect         - Enable perfect mode (auto-fix issues)
  --auto            - Fully automatic mode (no confirmation)

Version: 2.0.0
"""
    ctx.obj = Ctx(ctx)


# ============================================================
# Register all command groups
# ============================================================

def _register_all():
    """Register all command groups to cli"""
    from .cmds_core import register as r_core
    from .cmds_content import register as r_content
    from .cmds_i18n import register as r_i18n
    from .cmds_seo import register as r_seo
    from .cmds_design import register as r_design
    from .cmds_browser import register as r_browser
    from .cmds_crawl import register as r_crawl
    from .cmds_migrate import register as r_migrate
    from .cmds_promo import register as r_promo
    from .cmds_backlink import register as r_backlink
    from .cmds_ai import register as r_ai
    from .cmds_compliance import register as r_compliance
    from .cmds_deploy import register as r_deploy
    from .cmds_cms import register as r_cms
    from .cmds_dev import register as r_dev
    from .cmds_git import register as r_git
    from .cmds_plugin import register as r_plugin
    from .cmds_config import register as r_config
    from .cmds_audit import register as r_audit
    from .cmds_cicd import register as r_cicd
    from .cmds_server import register as r_server
    from .cmds_gsc import register as r_gsc
    from .cmds_rules import register as r_rules
    from .cmds_daemon import register as r_daemon
    from .cmds_smart import register as r_smart
    from .cmds_blog import register as r_blog
    from .cmds_geo import register as r_geo
    from .cmds_distribute import register as r_distribute
    from .cmds_leads import register as r_leads
    from .cmds_revenue import register as r_revenue
    from .cmds_affiliate import register as r_affiliate
    from .cmds_stealth import register as r_stealth
    from .cmds_push_adapt import register as r_push_adapt
    from .cmds_color import register as r_color
    from .cmds_layout import register as r_layout
    from .cmds_update import register as r_update
    from .cmds_hybrid import register as r_hybrid
    from .cmds_optimize import register as r_optimize
    from .cmds_template import register as r_template
    from .cmds_validate import register as r_validate
    from .cmds_model import register as r_model
    from .cmds_system import register as r_system
    from .cmds_fix import register as r_fix
    from .cmds_generate import register as r_generate
    from .cmds_search import register as r_search
    from .cmds_forms import register as r_forms
    from .cmds_navigation import register as r_navigation
    from .cmds_security import register as r_security
    from .cmds_clone import register as r_clone
    from .cmds_start import register as r_start

    for r in [
        r_core, r_content, r_i18n, r_seo, r_design, r_browser, r_crawl, r_migrate,
        r_promo, r_backlink, r_ai, r_compliance, r_deploy, r_cms, r_dev,
        r_git, r_plugin, r_config, r_audit, r_cicd, r_server, r_gsc, r_rules,
        r_daemon, r_smart, r_blog, r_geo, r_distribute, r_leads, r_revenue,
        r_affiliate, r_stealth, r_push_adapt, r_color, r_layout, r_update,
        r_hybrid, r_optimize, r_template, r_validate, r_model, r_system, r_fix,
        r_generate, r_search, r_forms, r_navigation, r_security, r_clone, r_start,
    ]:
        r(cli, Ctx, pass_ctx)


_register_all()


def main():
    """CLI entry point"""
    cli()


if __name__ == "__main__":
    main()
