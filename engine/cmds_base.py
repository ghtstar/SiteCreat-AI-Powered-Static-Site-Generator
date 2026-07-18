"""engine/cmds_base.py — Shared auxiliary for command groups

Provides common tools for command registration, keeping all cmds_*.py modules clean and consistent.
"""

from __future__ import annotations

from typing import Any, Callable

import click

from .cli_group import SiteCreatGroup


def make_group(
    cli: click.Group,
    name: str,
    help_text: str,
) -> click.Group:
    """Create subcommand group under cli"""
    @cli.group(name=name, help=help_text, cls=SiteCreatGroup)
    def _group():
        pass
    return _group


def command(
    group: click.Group,
    name: str,
    help_text: str,
    options: list[click.Parameter] | None = None,
    callback: Callable | None = None,
) -> click.Command:
    """Register subcommand under group

    Args:
        group: parent command group
        name: subcommand name( 'audit')
        help_text: help text
        options: list of click.Options
        callback: command callback (ctx, **kwargs) -> None
    """
    def _wrapped(ctx, **kwargs):
        try:
            if callback:
                callback(ctx, **kwargs)
        except Exception as e:
            click.echo(f"❌ error: {e}", err=True)
            raise click.exceptions.Exit(1)

    params = options or []
    decorators = [
        group.command(name=name, help=help_text),
        click.pass_obj,
    ]
    fn = _wrapped
    for opt in reversed(params):
        fn = opt(fn)
    for dec in reversed(decorators):
        fn = dec(fn)
    return fn


def opt(*param_decls, **kwargs) -> click.Parameter:
    """Create click.Option"""
    return click.option(*param_decls, **kwargs)


def arg(*param_decls, **kwargs) -> click.Parameter:
    """Create click.Argument"""
    return click.argument(*param_decls, **kwargs)


def emit(ctx, data: Any, force_format: str | None = None) -> None:
    """Output data in context format"""
    # ctx is a Ctx object (pass_obj decorator)
    if hasattr(ctx, "output"):
        ctx.output(data, force_format=force_format)
    else:
        click.echo(data)


def require_site(ctx) -> None:
    """Require site to exist"""
    if hasattr(ctx, "require_site"):
        ctx.require_site()


def placeholder(ctx, action_name: str, **kwargs):
    """Placeholder callback: output parameters the command would execute (for debugging)"""
    payload = {"action": action_name, "site": getattr(ctx, "site", None), **kwargs}
    emit(ctx, payload)
    if getattr(ctx, "dry_run", False):
        click.echo("[dryrun] No actual operation performed")
        return
    click.echo(f"✅ {action_name} executed(placeholder implementation)")
