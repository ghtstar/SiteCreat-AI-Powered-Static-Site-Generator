"""engine/cmds_cms.py — cms command group

Implemented according to Plan Document Section 19.4 Web CMS backend requirements.
All commands actually call engine.cms.CMSApp.
"""

from __future__ import annotations

import click

from .cmds_base import emit, make_group, opt, require_site
from .cms.cms_app import CMSApp
from .cms.auth import ROLES


def register(cli, Ctx, pass_ctx):
    group = make_group(cli, "cms", "Web CMS Backend")

    def _app(ctx):
        """Create CMSApp instance"""
        return CMSApp(ctx.site)

    # ----------------------------------------
    # Start/Stop Status
    # ----------------------------------------

    @group.command(name="start", help="Start Web CMS (background by default)")
    @click.option("--port", type=int, default=8080, help="Port (default 8080)")
    @click.option("--host", default="127.0.0.1", help="Bind address (default 127.0.0.1)")
    @click.option("--https", is_flag=True, help="HTTPS mode (self-signed cert)")
    @click.option("--foreground", is_flag=True, help="Run in foreground (block current terminal)")
    @click.pass_obj
    def start(ctx, port, host, https, foreground):
        require_site(ctx)
        app = CMSApp(ctx.site, host=host, port=port)
        result = app.start(https=https, background=not foreground)
        emit(ctx, result)
        if "error" in result:
            return
        if result.get("default_admin"):
            click.echo("\n⚠️  First launch: default admin account")
            click.echo(f"   Username: {result['default_admin']['username']}")
            click.echo(f"   Password: {result['default_admin']['password']}")
            click.echo("   Please change it as soon as possible!")
        click.echo(f"\n🌐 Access: {result.get('url', '')}")
        if foreground:
            click.echo("   (Ctrl+C to stop)")

    @group.command(name="stop", help="Stop Web CMS")
    @click.pass_obj
    def stop(ctx):
        require_site(ctx)
        app = _app(ctx)
        emit(ctx, app.stop())

    @group.command(name="status", help="Check running status")
    @click.pass_obj
    def status(ctx):
        require_site(ctx)
        app = _app(ctx)
        emit(ctx, app.status())

    # ----------------------------------------
    # User Management
    # ----------------------------------------

    @group.command(name="user-add", help="Add user")
    @click.option("--username", required=True)
    @click.option("--password", required=True)
    @click.option("--role", type=click.Choice(ROLES), default="viewer")
    @click.option("--email", default="")
    @click.pass_obj
    def user_add(ctx, username, password, role, email):
        require_site(ctx)
        app = _app(ctx)
        emit(ctx, app.user_add(username, password, role=role, email=email))

    @group.command(name="user-list", help="List users")
    @click.pass_obj
    def user_list(ctx):
        require_site(ctx)
        app = _app(ctx)
        emit(ctx, app.user_list())

    @group.command(name="user-remove", help="Remove user")
    @click.option("--username", required=True)
    @click.pass_obj
    def user_remove(ctx, username):
        require_site(ctx)
        app = _app(ctx)
        emit(ctx, app.user_remove(username))

    @group.command(name="user-role", help="Change user role")
    @click.option("--username", required=True)
    @click.option("--role", type=click.Choice(ROLES), required=True)
    @click.pass_obj
    def user_role(ctx, username, role):
        require_site(ctx)
        app = _app(ctx)
        emit(ctx, app.user_role(username, role))

    @group.command(name="password-reset", help="Reset password")
    @click.option("--username", required=True)
    @click.option("--password", required=True)
    @click.pass_obj
    def password_reset(ctx, username, password):
        require_site(ctx)
        app = _app(ctx)
        emit(ctx, app.password_reset(username, password))

    # ----------------------------------------
    # API Key
    # ----------------------------------------

    @group.command(name="api-keygen", help="Generate API key")
    @click.option("--name", required=True, help="Key name")
    @click.option("--role", type=click.Choice(ROLES), default="viewer")
    @click.pass_obj
    def api_keygen(ctx, name, role):
        require_site(ctx)
        app = _app(ctx)
        emit(ctx, app.api_keygen(name, role=role))

    @group.command(name="api-keys", help="List API keys")
    @click.pass_obj
    def api_keys(ctx):
        require_site(ctx)
        app = _app(ctx)
        emit(ctx, app.api_keys())

    @group.command(name="api-revoke", help="Revoke API key")
    @click.option("--key-id", required=True, help="Key ID")
    @click.pass_obj
    def api_revoke(ctx, key_id):
        require_site(ctx)
        app = _app(ctx)
        emit(ctx, app.api_revoke(key_id))

    # ----------------------------------------
    # Roles and Permissions
    # ----------------------------------------

    @group.command(name="roles", help="List all roles")
    @click.pass_obj
    def roles(ctx):
        require_site(ctx)
        app = _app(ctx)
        emit(ctx, {"roles": app.list_roles()})

    @group.command(name="permissions", help="View role permissions")
    @click.option("--role", type=click.Choice(ROLES), required=True)
    @click.pass_obj
    def permissions(ctx, role):
        require_site(ctx)
        app = _app(ctx)
        emit(ctx, {"role": role, "permissions": app.list_permissions(role)})

    # ----------------------------------------
    # Dashboard
    # ----------------------------------------

    @group.command(name="dashboard", help="View dashboard data")
    @click.pass_obj
    def dashboard(ctx):
        require_site(ctx)
        app = _app(ctx)
        emit(ctx, app.dashboard())

    # ----------------------------------------
    # Audit Log
    # ----------------------------------------

    @group.command(name="audit-log", help="View audit log")
    @click.option("--limit", type=int, default=50)
    @click.option("--action", default=None, help="Filter by action")
    @click.pass_obj
    def audit_log(ctx, limit, action):
        require_site(ctx)
        app = _app(ctx)
        emit(ctx, app.audit_log(limit=limit, action=action))

    # ----------------------------------------
    # API Routes
    # ----------------------------------------

    @group.command(name="routes", help="List all REST API routes")
    @click.pass_obj
    def routes(ctx):
        require_site(ctx)
        app = _app(ctx)
        emit(ctx, app.list_api_routes())
