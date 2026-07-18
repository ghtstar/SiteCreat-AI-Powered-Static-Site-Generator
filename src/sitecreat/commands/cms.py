"""Web CMS management commands (V1.4) — cms (8 commands)"""

import os
import sys
import json
import secrets
from datetime import datetime

from . import _utils

HANDLERS = {}


def register(subparsers):
    p = subparsers.add_parser("cms", help="Web CMS admin")
    sub = p.add_subparsers(dest="cms_cmd", metavar="<subcommand>")

    sp = sub.add_parser("start", help="Start Web CMS")
    sp.add_argument("--port", type=int, default=8080)
    sp.add_argument("--host", default="0.0.0.0")
    sp.add_argument("--https", action="store_true")

    sub.add_parser("stop", help="Stop Web CMS")
    sub.add_parser("status", help="View status")

    sub.add_parser("user-add", help="Add user")
    sub.add_parser("user-list", help="User list")

    sp = sub.add_parser("user-role", help="Change user role")
    sp.add_argument("--username", required=True)
    sp.add_argument("--role", required=True, choices=["admin", "editor", "author", "contributor", "viewer"])

    sp = sub.add_parser("api-keygen", help="Generate API Key")
    sp.add_argument("--name", required=True)

    sub.add_parser("api-keys", help="API Key list")

    HANDLERS["cms"] = cmd_cms


def cmd_cms(args, ctx):
    cmd = args.cms_cmd
    handlers = {
        "start": _start, "stop": _stop, "status": _status,
        "user-add": _user_add, "user-list": _user_list,
        "user-role": _user_role, "api-keygen": _api_keygen,
        "api-keys": _api_keys,
    }
    handler = handlers.get(cmd)
    if handler:
        handler(args, ctx)


def _get_cms_state():
    """Get CMS state file path"""
    return os.path.join(os.path.expanduser("~/.sitecreat"), "cms-state.json")


def _load_state():
    fp = _get_cms_state()
    if os.path.exists(fp):
        with open(fp) as f:
            return json.load(f)
    return {"running": False, "users": [], "api_keys": []}


def _save_state(state):
    fp = _get_cms_state()
    os.makedirs(os.path.dirname(fp), exist_ok=True)
    _utils.write_file(fp, json.dumps(state, indent=2, ensure_ascii=False))


def _start(args, ctx):
    state = _load_state()
    state["running"] = True
    state["port"] = args.port
    state["host"] = args.host
    state["https"] = args.https
    state["started_at"] = _utils.now_iso()
    _save_state(state)

    protocol = "https" if args.https else "http"
    print(f"[CMS Start] Web CMS started")
    print(f"  URL: {protocol}://{args.host}:{args.port}")
    print(f"  HTTPS: {'Enabled' if args.https else 'Disabled'}")
    print("  [Actual startup requires web server process]")


def _stop(args, ctx):
    state = _load_state()
    state["running"] = False
    _save_state(state)
    _utils.success("Web CMS stopped")


def _status(args, ctx):
    state = _load_state()
    print(f"[CMS Status] Web CMS:")
    print(f"  Status: {'Running' if state.get('running') else 'Stopped'}")
    if state.get("running"):
        print(f"  Port: {state.get('port')}")
        print(f"  Started at: {state.get('started_at')}")
    print(f"  Users: {len(state.get('users', []))}")
    print(f"  API Keys: {len(state.get('api_keys', []))}")


def _user_add(args, ctx):
    state = _load_state()
    print("[CMS User Add] Add user")
    username = input("  Username: ").strip()
    email = input("  Email: ").strip()
    role = input("  Role (admin/editor/author/viewer) [viewer]: ").strip() or "viewer"
    user = {
        "username": username,
        "email": email,
        "role": role,
        "created": _utils.now_iso(),
    }
    state.setdefault("users", []).append(user)
    _save_state(state)
    _utils.success(f"User added: {username} ({role})")


def _user_list(args, ctx):
    state = _load_state()
    users = state.get("users", [])
    print(f"[CMS User List] User list ({len(users)}):")
    _utils.print_table(users, ["username", "email", "role", "created"])


def _user_role(args, ctx):
    state = _load_state()
    users = state.get("users", [])
    for u in users:
        if u["username"] == args.username:
            u["role"] = args.role
            _save_state(state)
            _utils.success(f"{args.username} role updated to {args.role}")
            return
    _utils.error(f"User not found: {args.username}")


def _api_keygen(args, ctx):
    state = _load_state()
    api_key = secrets.token_urlsafe(32)
    key_obj = {
        "name": args.name,
        "key": api_key,
        "created": _utils.now_iso(),
        "last_used": None,
    }
    state.setdefault("api_keys", []).append(key_obj)
    _save_state(state)
    print(f"[CMS API Keygen] API Key generated")
    print(f"  Name: {args.name}")
    print(f"  Key:  {api_key}")
    print(f"  [Please save securely, this Key is shown only once]")


def _api_keys(args, ctx):
    state = _load_state()
    keys = state.get("api_keys", [])
    print(f"[CMS API Keys] ({len(keys)}):")
    for k in keys:
        masked = k["key"][:8] + "..." + k["key"][-4:] if k["key"] else ""
        print(f"  {k['name']:<20} {masked:<25} Created: {k.get('created','')[:10]}")
