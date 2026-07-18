"""Command registration system — Register all 500+ commands"""

from . import (
    core, template_design, content, i18n as i18n_cmd,
    seo_adapt, ai_model, migration, promo_backlink,
    crawler, compliance_ops, ops_git, global_cmds,
    server, cms, cicd, audit, gsc, config_cmd, rules, daemon,
    clone,
)

# Commands requiring site → handler functions
HANDLERS = {}

# Global commands not requiring site
GLOBAL_HANDLERS = {}


def register_all(subparsers):
    """Register all command groups to argparse"""
    core.register(subparsers)
    template_design.register(subparsers)
    content.register(subparsers)
    i18n_cmd.register(subparsers)
    seo_adapt.register(subparsers)
    ai_model.register(subparsers)
    migration.register(subparsers)
    promo_backlink.register(subparsers)
    crawler.register(subparsers)
    compliance_ops.register(subparsers)
    ops_git.register(subparsers)
    global_cmds.register(subparsers)
    server.register(subparsers)
    cms.register(subparsers)
    cicd.register(subparsers)
    audit.register(subparsers)
    gsc.register(subparsers)
    config_cmd.register(subparsers)
    rules.register(subparsers)
    daemon.register(subparsers)
    clone.register(subparsers)

    # Aggregate handler mappings
    for mod in (core, template_design, content, i18n_cmd, seo_adapt,
                ai_model, migration, promo_backlink, crawler,
                compliance_ops, ops_git, server, cms, cicd, audit, gsc,
                config_cmd, rules, daemon, clone):
        HANDLERS.update(getattr(mod, "HANDLERS", {}))

    for mod in (global_cmds, ai_model, daemon):
        GLOBAL_HANDLERS.update(getattr(mod, "GLOBAL_HANDLERS", {}))