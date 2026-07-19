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
    group = make_group(cli, "cms", """
Web CMS Backend

\b
Quick Start:
  sitecreat --site www.moduleslink.com cms start    # Start CMS server on port 8080
  sitecreat --site www.moduleslink.com cms status   # Check running status
  sitecreat --site www.moduleslink.com cms stop     # Stop CMS server

\b
Features:
  - Web-based content management interface
  - User authentication and role-based access control
  - REST API for programmatic access
  - Audit logging for all operations
  - Dashboard with site statistics

\b
Available Commands:
  start          - Start Web CMS server
  stop           - Stop Web CMS server
  status         - Check CMS running status
  user-add       - Add new CMS user
  user-list      - List all users
  user-remove    - Remove user
  user-role      - Change user role
  password-reset - Reset user password
  api-keygen     - Generate API key
  api-keys       - List all API keys
  api-revoke     - Revoke API key
  roles          - List available roles
  permissions    - View role permissions
  dashboard      - View CMS dashboard
  audit-log      - View audit log
  routes         - List API routes

\b
Roles:
  admin    - Full access to all features
  editor   - Content editing permissions
  viewer   - Read-only access

\b
Example:
  sitecreat --site www.moduleslink.com cms start --port 8080 --host 0.0.0.0
  sitecreat --site www.moduleslink.com cms user-add --username admin --password secret123 --role admin
""")

    def _app(ctx):
        """Create CMSApp instance"""
        return CMSApp(ctx.site)

    # ----------------------------------------
    # Start/Stop Status
    # ----------------------------------------

    @group.command(name="start", help="""
Start Web CMS server

\b
Execution Flow:
  Step 1: Check site configuration
  Step 2: Initialize CMS database
  Step 3: Create default admin account (first launch)
  Step 4: Start HTTP/HTTPS server
  Step 5: Show access URL and credentials

\b
Options:
  --port        - Server port (default: 8080)
  --host        - Bind address (default: 127.0.0.1, use 0.0.0.0 for public access)
  --https       - Enable HTTPS with self-signed certificate
  --foreground  - Run in foreground (blocks terminal)

\b
Example:
  sitecreat --site www.moduleslink.com cms start
  sitecreat --site www.moduleslink.com cms start --port 8080 --host 0.0.0.0
  sitecreat --site www.moduleslink.com cms start --https --foreground

\b
Access: http://localhost:8080
First launch credentials will be displayed in console.
""")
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

    @group.command(name="stop", help="""
Stop Web CMS server

\b
Example:
  sitecreat --site www.moduleslink.com cms stop
""")
    @click.pass_obj
    def stop(ctx):
        require_site(ctx)
        app = _app(ctx)
        emit(ctx, app.stop())

    @group.command(name="status", help="""
Check CMS running status

\b
Example:
  sitecreat --site www.moduleslink.com cms status

\b
Output includes:
  - Running state (started/stopped)
  - Port number
  - URL
  - PID
  - Start time
""")
    @click.pass_obj
    def status(ctx):
        require_site(ctx)
        app = _app(ctx)
        emit(ctx, app.status())

    # ----------------------------------------
    # User Management
    # ----------------------------------------

    @group.command(name="user-add", help="""
Add new CMS user

\b
Required Options:
  --username*   - Username for login
  --password*   - Password (min 8 characters)

\b
Optional Options:
  --role        - User role: admin / editor / viewer (default: viewer)
  --email       - User email address

\b
Example:
  sitecreat --site www.moduleslink.com cms user-add --username admin --password secure123 --role admin
  sitecreat --site www.moduleslink.com cms user-add --username editor --password editor456 --role editor --email editor@example.com
  sitecreat --site www.moduleslink.com cms user-add --username viewer --password viewer789 --role viewer

\b
Roles:
  admin    - Full access to all features
  editor   - Content editing permissions
  viewer   - Read-only access
""")
    @click.option("--username", required=True)
    @click.option("--password", required=True)
    @click.option("--role", type=click.Choice(ROLES), default="viewer")
    @click.option("--email", default="")
    @click.pass_obj
    def user_add(ctx, username, password, role, email):
        require_site(ctx)
        app = _app(ctx)
        emit(ctx, app.user_add(username, password, role=role, email=email))

    @group.command(name="user-list", help="""
List all CMS users

\b
Example:
  sitecreat --site www.moduleslink.com cms user-list

\b
Output includes:
  - Username
  - Role
  - Email (if set)
  - Created time
  - Last login
""")
    @click.pass_obj
    def user_list(ctx):
        require_site(ctx)
        app = _app(ctx)
        emit(ctx, app.user_list())

    @group.command(name="user-remove", help="""
Remove CMS user

\b
Required Options:
  --username*   - Username of user to remove

\b
Example:
  sitecreat --site www.moduleslink.com cms user-remove --username olduser

\b
Warning: This action cannot be undone.
""")
    @click.option("--username", required=True)
    @click.pass_obj
    def user_remove(ctx, username):
        require_site(ctx)
        app = _app(ctx)
        emit(ctx, app.user_remove(username))

    @group.command(name="user-role", help="""
Change user role

\b
Required Options:
  --username*   - Username of user
  --role*       - New role: admin / editor / viewer

\b
Example:
  sitecreat --site www.moduleslink.com cms user-role --username editor --role admin
  sitecreat --site www.moduleslink.com cms user-role --username viewer --role editor

\b
Roles:
  admin    - Full access to all features
  editor   - Content editing permissions
  viewer   - Read-only access
""")
    @click.option("--username", required=True)
    @click.option("--role", type=click.Choice(ROLES), required=True)
    @click.pass_obj
    def user_role(ctx, username, role):
        require_site(ctx)
        app = _app(ctx)
        emit(ctx, app.user_role(username, role))

    @group.command(name="password-reset", help="""
Reset user password

\b
Required Options:
  --username*   - Username
  --password*   - New password (min 8 characters)

\b
Example:
  sitecreat --site www.moduleslink.com cms password-reset --username admin --password newsecure123

\b
Note: The user will need to use the new password on next login.
""")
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

    @group.command(name="api-keygen", help="""
Generate API key for programmatic access

\b
Required Options:
  --name*   - Key name/description

\b
Optional Options:
  --role    - Key role: admin / editor / viewer (default: viewer)

\b
Example:
  sitecreat --site www.moduleslink.com cms api-keygen --name 'my-app-key' --role admin
  sitecreat --site www.moduleslink.com cms api-keygen --name 'read-only-key' --role viewer

\b
Note: Save the generated key immediately - it will not be shown again!

\b
Roles:
  admin    - Full API access
  editor   - Content editing API access
  viewer   - Read-only API access
""")
    @click.option("--name", required=True, help="Key name")
    @click.option("--role", type=click.Choice(ROLES), default="viewer")
    @click.pass_obj
    def api_keygen(ctx, name, role):
        require_site(ctx)
        app = _app(ctx)
        emit(ctx, app.api_keygen(name, role=role))

    @group.command(name="api-keys", help="""
List all API keys

\b
Example:
  sitecreat --site www.moduleslink.com cms api-keys

\b
Output includes:
  - Key ID (for revocation)
  - Key name
  - Role
  - Created time
  - Last used time
  - Status (active/revoked)
""")
    @click.pass_obj
    def api_keys(ctx):
        require_site(ctx)
        app = _app(ctx)
        emit(ctx, app.api_keys())

    @group.command(name="api-revoke", help="""
Revoke API key

\b
Required Options:
  --key-id*   - ID of the key to revoke

\b
Example:
  sitecreat --site www.moduleslink.com cms api-revoke --key-id 'sk-abc123'

\b
Warning: Revoked keys cannot be restored. Generate a new key if needed.
""")
    @click.option("--key-id", required=True, help="Key ID")
    @click.pass_obj
    def api_revoke(ctx, key_id):
        require_site(ctx)
        app = _app(ctx)
        emit(ctx, app.api_revoke(key_id))

    # ----------------------------------------
    # Roles and Permissions
    # ----------------------------------------

    @group.command(name="roles", help="""
List all available roles

\b
Example:
  sitecreat --site www.moduleslink.com cms roles

\b
Available Roles:
  admin    - Full access to all features
  editor   - Content editing permissions
  viewer   - Read-only access

\b
Use 'sitecreat --site www.moduleslink.com cms permissions --role <role>' to see detailed permissions.
""")
    @click.pass_obj
    def roles(ctx):
        require_site(ctx)
        app = _app(ctx)
        emit(ctx, {"roles": app.list_roles()})

    @group.command(name="permissions", help="""
View role permissions

\b
Required Options:
  --role*   - Role name: admin / editor / viewer

\b
Example:
  sitecreat --site www.moduleslink.com cms permissions --role admin
  sitecreat --site www.moduleslink.com cms permissions --role editor
  sitecreat --site www.moduleslink.com cms permissions --role viewer

\b
Available Roles:
  admin    - Full access to all features
  editor   - Content editing permissions
  viewer   - Read-only access
""")
    @click.option("--role", type=click.Choice(ROLES), required=True)
    @click.pass_obj
    def permissions(ctx, role):
        require_site(ctx)
        app = _app(ctx)
        emit(ctx, {"role": role, "permissions": app.list_permissions(role)})

    # ----------------------------------------
    # Dashboard
    # ----------------------------------------

    @group.command(name="dashboard", help="""
View CMS dashboard data

\b
Example:
  sitecreat --site www.moduleslink.com cms dashboard

\b
Output includes:
  - Site statistics
  - Content overview
  - User activity
  - API usage
  - Recent changes
""")
    @click.pass_obj
    def dashboard(ctx):
        require_site(ctx)
        app = _app(ctx)
        emit(ctx, app.dashboard())

    # ----------------------------------------
    # Audit Log
    # ----------------------------------------

    @group.command(name="audit-log", help="""
View audit log

\b
Optional Options:
  --limit    - Number of entries to show (default: 50)
  --action   - Filter by action type (e.g., login, create, update, delete)

\b
Example:
  sitecreat --site www.moduleslink.com cms audit-log
  sitecreat --site www.moduleslink.com cms audit-log --limit 100
  sitecreat --site www.moduleslink.com cms audit-log --action 'login'

\b
Output includes:
  - Timestamp
  - User/API key
  - Action type
  - Resource
  - IP address
  - Status (success/failure)
""")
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

    @group.command(name="routes", help="""
List all REST API routes

\b
Example:
  sitecreat --site www.moduleslink.com cms routes

\b
Output includes:
  - HTTP Method (GET/POST/PUT/DELETE)
  - Route path
  - Description
  - Required role
  - Status (enabled/disabled)

\b
Use this to understand the CMS API endpoints available for programmatic access.
""")
    @click.pass_obj
    def routes(ctx):
        require_site(ctx)
        app = _app(ctx)
        emit(ctx, app.list_api_routes())
