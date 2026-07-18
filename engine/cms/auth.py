"""engine/cms/auth.py — user authentication与授权(V1.4)

Auth — JWT authentication + RBAC permission + password哈希 + rate limit + audit logs
"""

from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Optional

from ..core.utils import site_path


# ----------------------------------------
# role / permission matrix
# ----------------------------------------

ROLES = ["admin", "editor", "author", "deployer", "viewer"]

PERMISSION_MATRIX = {
    "admin": {
        # admin 拥有allpermission
        "content_read", "content_crud", "content_crud_own", "content_review",
        "content_submit_review",
        "design_read", "design_edit",
        "seo_read", "seo_manage",
        "deploy", "server_read", "server_manage",
        "user_manage", "rule_read", "rule_manage", "report_view",
        "settings_manage",
    },
    "editor": {
        "content_read", "content_crud", "content_review",
        "design_read", "design_edit",
        "seo_read", "seo_manage",
        "rule_read", "rule_manage", "report_view",
    },
    "author": {
        "content_read", "content_crud_own", "content_submit_review",
        "report_view",
    },
    "deployer": {
        "deploy", "server_read", "server_manage", "report_view",
    },
    "viewer": {
        "content_read", "design_read", "seo_read", "server_read",
        "rule_read", "report_view",
    },
}


class Auth:
    """user authentication与授权"""

    # JWT configuration
    JWT_ALGORITHM = "HS256"
    JWT_EXPIRE_HOURS = 24
    JWT_ISSUER = "sitecreat-cms"

    # rate limit
    RATE_LIMIT_WINDOW = 60  # 60 秒窗口
    RATE_LIMIT_MAX_LOGIN = 10  # 每窗口最多 10 login

    def __init__(self, site_name: str, secret: str | None = None):
        self.site_name = site_name
        self.site_dir = site_path(site_name)
        self.secret = secret or self._load_or_create_secret()
        self._users_file = self.site_dir / "cms_users.json"
        self._audit_file = self.site_dir / "cms_audit.log"
        self._login_attempts: dict[str, list[float]] = {}
        self._revoked_tokens: set[str] = set()

    # ----------------------------------------
    # user management
    # ----------------------------------------

    def add_user(
        self,
        username: str,
        password: str,
        email: str = "",
        role: str = "viewer",
    ) -> dict:
        """adduser"""
        if role not in ROLES:
            return {"error": f"效role: {role}, 可选: {ROLES}"}
        if not username or not password:
            return {"error": "username和passwordcannot为空"}

        users = self._load_users()
        if username in users:
            return {"error": f"userexists: {username}"}

        users[username] = {
            "username": username,
            "email": email,
            "role": role,
            "password_hash": self._hash_password(password),
            "created_at": datetime.now().isoformat(timespec="seconds"),
            "active": True,
            "last_login": None,
        }
        self._save_users(users)
        self._audit("user.add", username, f"adduser {username} role {role}")
        return {"status": "created", "username": username, "role": role}

    def remove_user(self, username: str) -> dict:
        """deleteuser"""
        users = self._load_users()
        if username not in users:
            return {"error": f"usernotexists: {username}"}
        del users[username]
        self._save_users(users)
        self._audit("user.remove", username, f"deleteuser {username}")
        return {"status": "removed", "username": username}

    def list_users(self) -> list[dict]:
        """listuser(hidepassword)"""
        users = self._load_users()
        return [
            {
                "username": u["username"],
                "email": u["email"],
                "role": u["role"],
                "active": u["active"],
                "created_at": u["created_at"],
                "last_login": u["last_login"],
            }
            for u in users.values()
        ]

    def update_role(self, username: str, role: str) -> dict:
        """修change role"""
        if role not in ROLES:
            return {"error": f"效role: {role}"}
        users = self._load_users()
        if username not in users:
            return {"error": f"usernotexists: {username}"}
        users[username]["role"] = role
        self._save_users(users)
        self._audit("user.role", username, f"modify {username} role为 {role}")
        return {"status": "updated", "username": username, "role": role}

    def reset_password(self, username: str, new_password: str) -> dict:
        """重置password"""
        users = self._load_users()
        if username not in users:
            return {"error": f"usernotexists: {username}"}
        users[username]["password_hash"] = self._hash_password(new_password)
        self._save_users(users)
        self._audit("user.password_reset", username, f"重置 {username} password")
        return {"status": "reset", "username": username}

    # ----------------------------------------
    # authentication
    # ----------------------------------------

    def login(self, username: str, password: str) -> dict:
        """login, return JWT"""
        # rate limit(仅check, login successfulnot计)
        if not self._check_rate_limit(username, increment=False):
            self._audit("login.rate_limited", username, "login rate limit exceeded")
            return {"error": "login rate limit exceeded, 请稍后再试"}

        users = self._load_users()
        user = users.get(username)
        if not user or not user["active"]:
            self._audit("login.failed", username, "usernotexistsdisable")
            self._record_failed_attempt(username)  # 仅failed计
            return {"error": "usernamepassworderror"}

        if not self._verify_password(password, user["password_hash"]):
            self._audit("login.failed", username, "passworderror")
            self._record_failed_attempt(username)  # 仅failed计
            return {"error": "usernamepassworderror"}

        # generate JWT
        token = self._generate_jwt(username, user["role"])
        users[username]["last_login"] = datetime.now().isoformat(timespec="seconds")
        self._save_users(users)
        self._audit("login.success", username, "login successful")
        # 清failed计
        self._login_attempts.pop(username, None)
        return {
            "token": token,
            "username": username,
            "role": user["role"],
            "expires_in": self.JWT_EXPIRE_HOURS * 3600,
        }

    def logout(self, token: str) -> dict:
        """登出(revoke token)"""
        payload = self._decode_jwt(token)
        if not payload:
            return {"error": "效 token"}
        self._revoked_tokens.add(token)
        self._audit("logout", payload.get("username", ""), "登出")
        return {"status": "logged_out"}

    def verify_token(self, token: str) -> dict:
        """validate JWT"""
        if token in self._revoked_tokens:
            return {"valid": False, "error": "token revoke"}
        payload = self._decode_jwt(token)
        if not payload:
            return {"valid": False, "error": "效 token"}
        if payload.get("exp", 0) < time.time():
            return {"valid": False, "error": "token 过期"}
        return {"valid": True, "username": payload.get("username"), "role": payload.get("role")}

    def refresh_token(self, token: str) -> dict:
        """refresh token"""
        result = self.verify_token(token)
        if not result["valid"]:
            return result
        # revoke旧 token, 签发 token
        self._revoked_tokens.add(token)
        new_token = self._generate_jwt(result["username"], result["role"])
        return {"token": new_token, "expires_in": self.JWT_EXPIRE_HOURS * 3600}

    # ----------------------------------------
    # permissioncheck
    # ----------------------------------------

    def check_permission(self, role: str, permission: str) -> bool:
        """checkrole拥有permission"""
        permissions = PERMISSION_MATRIX.get(role, set())
        return permission in permissions

    def require_permission(self, token: str, permission: str) -> dict:
        """要求 token 拥有某permission, 则returnerror"""
        result = self.verify_token(token)
        if not result["valid"]:
            return result
        if not self.check_permission(result["role"], permission):
            self._audit("permission.denied", result["username"], f"缺少permission {permission}")
            return {"valid": False, "error": f"permissioninsufficient: 需要 {permission}"}
        return result

    def list_roles(self) -> list[str]:
        """listallrole"""
        return ROLES

    def list_permissions(self, role: str) -> list[str]:
        """listrole的allpermission"""
        return sorted(PERMISSION_MATRIX.get(role, set()))

    # ----------------------------------------
    # API Key
    # ----------------------------------------

    def generate_api_key(self, name: str, permissions: list[str], role: str = "viewer") -> dict:
        """generate API Key"""
        key = f"sk_{secrets.token_urlsafe(32)}"
        api_keys = self._load_api_keys()
        api_keys.append({
            "id": f"key-{len(api_keys)+1}",
            "name": name,
            "key_hash": self._hash_password(key),
            "key_prefix": key[:10] + "...",
            "permissions": permissions,
            "role": role,
            "created_at": datetime.now().isoformat(timespec="seconds"),
            "active": True,
            "last_used": None,
        })
        self._save_api_keys(api_keys)
        self._audit("api_key.generate", "system", f"generate API Key {name}")
        return {"id": api_keys[-1]["id"], "key": key, "name": name}

    def list_api_keys(self) -> list[dict]:
        """list API Key(notreturn完整 key)"""
        return [
            {
                "id": k["id"],
                "name": k["name"],
                "key_prefix": k["key_prefix"],
                "permissions": k["permissions"],
                "role": k["role"],
                "created_at": k["created_at"],
                "active": k["active"],
                "last_used": k["last_used"],
            }
            for k in self._load_api_keys()
        ]

    def revoke_api_key(self, key_id: str) -> dict:
        """revoke API Key"""
        api_keys = self._load_api_keys()
        for k in api_keys:
            if k["id"] == key_id:
                k["active"] = False
                self._save_api_keys(api_keys)
                self._audit("api_key.revoke", "system", f"revoke API Key {key_id}")
                return {"status": "revoked", "id": key_id}
        return {"error": f"API Key notexists: {key_id}"}

    def verify_api_key(self, key: str) -> dict:
        """validate API Key"""
        api_keys = self._load_api_keys()
        for k in api_keys:
            if k["active"] and self._verify_password(key, k["key_hash"]):
                k["last_used"] = datetime.now().isoformat(timespec="seconds")
                self._save_api_keys(api_keys)
                return {"valid": True, "id": k["id"], "permissions": k["permissions"], "role": k["role"]}
        return {"valid": False}

    # ----------------------------------------
    # audit logs
    # ----------------------------------------

    def audit_log(self, limit: int = 100, action: str | None = None) -> list[dict]:
        """queryaudit logs"""
        if not self._audit_file.exists():
            return []
        logs = []
        with open(self._audit_file, encoding="utf-8") as f:
            for line in f:
                try:
                    entry = json.loads(line)
                    if action and entry.get("action") != action:
                        continue
                    logs.append(entry)
                except json.JSONDecodeError:
                    continue
        return list(reversed(logs))[:limit]

    # ----------------------------------------
    # 内部 — password哈希
    # ----------------------------------------

    def _hash_password(self, password: str) -> str:
        """PBKDF2-HMAC-SHA256 哈希"""
        salt = secrets.token_bytes(16)
        iterations = 100000
        dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, iterations)
        return f"pbkdf2${iterations}${salt.hex()}${dk.hex()}"

    def _verify_password(self, password: str, stored: str) -> bool:
        """validatepassword"""
        try:
            algo, iterations, salt_hex, hash_hex = stored.split("$")
            if algo != "pbkdf2":
                return False
            dk = hashlib.pbkdf2_hmac(
                "sha256", password.encode(), bytes.fromhex(salt_hex), int(iterations)
            )
            return hmac.compare_digest(dk.hex(), hash_hex)
        except Exception:
            return False

    # ----------------------------------------
    # 内部 — JWT
    # ----------------------------------------

    def _generate_jwt(self, username: str, role: str) -> str:
        """generate JWT(simplify版 HS256)"""
        header = {"alg": self.JWT_ALGORITHM, "typ": "JWT"}
        now = time.time()
        payload = {
            "iss": self.JWT_ISSUER,
            "sub": username,
            "username": username,
            "role": role,
            "iat": int(now),
            "exp": int(now) + self.JWT_EXPIRE_HOURS * 3600,
            "jti": secrets.token_hex(8),  # 唯一 ID, 防止同秒generate相同 token
        }
        header_b64 = self._b64(json.dumps(header, separators=(",", ":")))
        payload_b64 = self._b64(json.dumps(payload, separators=(",", ":")))
        signing_input = f"{header_b64}.{payload_b64}"
        signature = hmac.new(self.secret.encode(), signing_input.encode(), hashlib.sha256).digest()
        sig_b64 = self._b64(signature)
        return f"{signing_input}.{sig_b64}"

    def _decode_jwt(self, token: str) -> dict | None:
        """解码 JWT"""
        try:
            parts = token.split(".")
            if len(parts) != 3:
                return None
            header_b64, payload_b64, sig_b64 = parts
            signing_input = f"{header_b64}.{payload_b64}"
            expected_sig = hmac.new(self.secret.encode(), signing_input.encode(), hashlib.sha256).digest()
            actual_sig = self._b64_decode(sig_b64)
            if not hmac.compare_digest(expected_sig, actual_sig):
                return None
            payload = json.loads(self._b64_decode(payload_b64))
            return payload
        except Exception:
            return None

    @staticmethod
    def _b64(data: str | bytes) -> str:
        import base64
        if isinstance(data, str):
            data = data.encode()
        return base64.urlsafe_b64encode(data).rstrip(b"=").decode()

    @staticmethod
    def _b64_decode(data: str) -> bytes:
        import base64
        padding = 4 - len(data) % 4
        if padding != 4:
            data += "=" * padding
        return base64.urlsafe_b64decode(data)

    # ----------------------------------------
    # 内部 — rate limit
    # ----------------------------------------

    def _check_rate_limit(self, username: str, increment: bool = True) -> bool:
        """checkloginrate limit

        Args:
            increment: True=同时记录一try, False=只checknot记录
        """
        now = time.time()
        window_start = now - self.RATE_LIMIT_WINDOW
        attempts = [t for t in self._login_attempts.get(username, []) if t > window_start]
        if len(attempts) >= self.RATE_LIMIT_MAX_LOGIN:
            return False
        if increment:
            attempts.append(now)
            self._login_attempts[username] = attempts
        return True

    def _record_failed_attempt(self, username: str) -> None:
        """记录failedlogintry"""
        now = time.time()
        window_start = now - self.RATE_LIMIT_WINDOW
        attempts = [t for t in self._login_attempts.get(username, []) if t > window_start]
        attempts.append(now)
        self._login_attempts[username] = attempts

    # ----------------------------------------
    # 内部 — persist
    # ----------------------------------------

    def _load_or_create_secret(self) -> str:
        """loadcreate JWT 密钥"""
        secret_file = Path.home() / ".sitecreat" / "jwt_secret"
        secret_file.parent.mkdir(parents=True, exist_ok=True)
        if secret_file.exists():
            return secret_file.read_text().strip()
        secret = secrets.token_urlsafe(64)
        secret_file.write_text(secret)
        secret_file.chmod(0o600)
        return secret

    def _load_users(self) -> dict:
        if not self._users_file.exists():
            return {}
        try:
            return json.loads(self._users_file.read_text(encoding="utf-8"))
        except Exception:
            return {}

    def _save_users(self, users: dict) -> None:
        self._users_file.parent.mkdir(parents=True, exist_ok=True)
        self._users_file.write_text(json.dumps(users, ensure_ascii=False, indent=2), encoding="utf-8")
        self._users_file.chmod(0o600)

    def _load_api_keys(self) -> list[dict]:
        api_keys_file = self.site_dir / "cms_api_keys.json"
        if not api_keys_file.exists():
            return []
        try:
            return json.loads(api_keys_file.read_text(encoding="utf-8"))
        except Exception:
            return []

    def _save_api_keys(self, keys: list[dict]) -> None:
        api_keys_file = self.site_dir / "cms_api_keys.json"
        api_keys_file.parent.mkdir(parents=True, exist_ok=True)
        api_keys_file.write_text(json.dumps(keys, ensure_ascii=False, indent=2), encoding="utf-8")
        api_keys_file.chmod(0o600)

    def _audit(self, action: str, username: str, message: str) -> None:
        """写audit logs"""
        entry = {
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "action": action,
            "username": username,
            "message": message,
            "ip": "local",
        }
        self._audit_file.parent.mkdir(parents=True, exist_ok=True)
        with open(self._audit_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
