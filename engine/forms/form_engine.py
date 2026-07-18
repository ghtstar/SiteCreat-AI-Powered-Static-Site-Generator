"""engine/forms/form_engine.py — 表单后端engine

FormEngine — 表单validate/存储/通知/集成(邮件/Slack/CRM/Webhook)
support: 联系表单, 询盘表单, 订阅表单
"""

from __future__ import annotations

import json
import re
import smtplib
import uuid
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from pathlib import Path
from typing import Any, Optional

import yaml


class FormEngine:
    """表单processengine"""

    FORM_TYPES = ["contact", "inquiry", "subscribe", "feedback"]

    VALIDATION_RULES = {
        "email": {"regex": r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$", "message": "invalidemail地址"},
        "phone": {"regex": r"^[\d\+\-\(\) ]{7,20}$", "message": "invalid电话号码"},
        "url": {"regex": r"^https?://[^\s]+$", "message": "invalidURL"},
        "name": {"regex": r"^[\w\s\u4e00-\u9fff]{2,50}$", "message": "name至少需要2字符"},
        "company": {"regex": r"^[\w\s\u4e00-\u9fff\-&]{2,100}$", "message": "公司name至少需要2字符"},
    }

    def __init__(self, site_name: str, config: dict = None):
        self.site_name = site_name
        self.config = config or {}
        self._submissions: list[dict] = []
        self._forms: list[dict] = []
        self._load_data()

    def _data_dir(self) -> Path:
        d = Path.home() / ".local" / "lib" / "python3.10" / "site-packages" / "sites" / self.site_name / ".sitecreat" / "forms"
        d.mkdir(parents=True, exist_ok=True)
        return d

    def _submissions_path(self) -> Path:
        return self._data_dir() / "submissions.yaml"

    def _forms_path(self) -> Path:
        return self._data_dir() / "forms.yaml"

    def _load_data(self):
        if self._submissions_path().exists():
            self._submissions = yaml.safe_load(self._submissions_path().read_text(encoding="utf-8")) or []
        if self._forms_path().exists():
            self._forms = yaml.safe_load(self._forms_path().read_text(encoding="utf-8")) or []

    def _save_data(self):
        with open(self._submissions_path(), "w", encoding="utf-8") as f:
            yaml.dump(self._submissions, f, allow_unicode=True, default_flow_style=False)
        with open(self._forms_path(), "w", encoding="utf-8") as f:
            yaml.dump(self._forms, f, allow_unicode=True, default_flow_style=False)

    def register_form(self, form_type: str, name: str, fields: list[dict], config: dict = None) -> dict:
        """register表单"""
        if form_type not in self.FORM_TYPES:
            return {"error": f"知表单type: {form_type}"}

        form = {
            "id": f"form-{uuid.uuid4().hex[:8]}",
            "type": form_type,
            "name": name,
            "fields": fields,
            "config": config or {},
            "created_at": datetime.now().isoformat(timespec="seconds"),
        }
        self._forms.append(form)
        self._save_data()
        return form

    def get_form(self, form_id: str) -> Optional[dict]:
        """get表单configuration"""
        return next((f for f in self._forms if f.get("id") == form_id), None)

    def list_forms(self) -> list[dict]:
        """listall表单"""
        return self._forms

    def validate(self, form_type: str, data: dict) -> dict:
        """validate表单data"""
        errors = []
        warnings = []

        if form_type == "contact":
            required = ["name", "email", "message"]
        elif form_type == "inquiry":
            required = ["name", "email", "company", "message"]
        elif form_type == "subscribe":
            required = ["email"]
        elif form_type == "feedback":
            required = ["name", "email", "rating", "message"]
        else:
            required = []

        for field in required:
            if field not in data or not str(data[field]).strip():
                errors.append(f"{field} 必填项")

        if "email" in data:
            email = data["email"]
            if not re.match(self.VALIDATION_RULES["email"]["regex"], email):
                errors.append(self.VALIDATION_RULES["email"]["message"])

        if "phone" in data and data["phone"]:
            phone = data["phone"]
            if not re.match(self.VALIDATION_RULES["phone"]["regex"], phone):
                warnings.append(self.VALIDATION_RULES["phone"]["message"])

        if "name" in data and data["name"]:
            name = data["name"]
            if not re.match(self.VALIDATION_RULES["name"]["regex"], name):
                errors.append(self.VALIDATION_RULES["name"]["message"])

        if "company" in data and data["company"]:
            company = data["company"]
            if not re.match(self.VALIDATION_RULES["company"]["regex"], company):
                errors.append(self.VALIDATION_RULES["company"]["message"])

        return {"valid": len(errors) == 0, "errors": errors, "warnings": warnings}

    def submit(self, form_type: str, data: dict, source_ip: str = "", user_agent: str = "") -> dict:
        """submit表单"""
        validation = self.validate(form_type, data)
        if not validation["valid"]:
            return {"status": "error", "errors": validation["errors"], "warnings": validation["warnings"]}

        submission = {
            "id": f"sub-{uuid.uuid4().hex[:8]}",
            "form_type": form_type,
            "data": data,
            "source_ip": source_ip,
            "user_agent": user_agent,
            "status": "pending",
            "created_at": datetime.now().isoformat(timespec="seconds"),
        }

        self._submissions.append(submission)
        self._save_data()

        self._send_notifications(submission)

        return {"status": "success", "submission_id": submission["id"], "message": "submitsuccess"}

    def _send_notifications(self, submission: dict):
        """send通知"""
        config = self.config.get("notifications", {})

        if config.get("email"):
            self._send_email_notification(submission, config["email"])

    def _send_email_notification(self, submission: dict, email_config: dict):
        """send邮件通知"""
        try:
            to_email = email_config.get("to", "admin@example.com")
            from_email = email_config.get("from", "noreply@example.com")

            msg = MIMEMultipart()
            msg["From"] = from_email
            msg["To"] = to_email
            msg["Subject"] = f"表单submit - {submission['form_type']}"

            body = f"""表单submit\n\ntype: {submission['form_type']}\ntime: {submission['created_at']}\nID: {submission['id']}\n\ndata:\n"""
            for key, value in submission["data"].items():
                body += f"- {key}: {value}\n"

            msg.attach(MIMEText(body, "plain"))

            if email_config.get("smtp_server"):
                with smtplib.SMTP(email_config["smtp_server"], email_config.get("smtp_port", 587)) as server:
                    server.starttls()
                    server.login(email_config.get("smtp_user", ""), email_config.get("smtp_password", ""))
                    server.sendmail(from_email, to_email, msg.as_string())
        except Exception:
            pass

    def list_submissions(self, form_type: str = None, status: str = None) -> list[dict]:
        """listsubmit记录"""
        results = self._submissions
        if form_type:
            results = [s for s in results if s.get("form_type") == form_type]
        if status:
            results = [s for s in results if s.get("status") == status]
        return sorted(results, key=lambda x: x.get("created_at", ""), reverse=True)

    def get_submission(self, submission_id: str) -> Optional[dict]:
        """getsubmitdetails"""
        return next((s for s in self._submissions if s.get("id") == submission_id), None)

    def update_submission(self, submission_id: str, updates: dict) -> dict:
        """updatesubmitstatus"""
        for i, s in enumerate(self._submissions):
            if s.get("id") == submission_id:
                s.update(updates)
                s["updated_at"] = datetime.now().isoformat(timespec="seconds")
                self._save_data()
                return s
        return {"error": "submitnotexists"}

    def delete_submission(self, submission_id: str) -> dict:
        """deletesubmit记录"""
        for i, s in enumerate(self._submissions):
            if s.get("id") == submission_id:
                self._submissions.pop(i)
                self._save_data()
                return {"status": "deleted", "id": submission_id}
        return {"error": "submitnotexists"}

    def export_submissions(self, form_type: str = None, format: str = "json") -> str:
        """exportsubmit记录"""
        submissions = self.list_submissions(form_type=form_type)
        if format == "json":
            return json.dumps(submissions, indent=2, ensure_ascii=False)
        elif format == "csv":
            if not submissions:
                return ""
            headers = set()
            for s in submissions:
                headers.update(s.get("data", {}).keys())
                headers.update(["id", "form_type", "status", "created_at"])
            rows = [list(headers)]
            for s in submissions:
                row = []
                for h in headers:
                    if h in s:
                        row.append(str(s[h]))
                    elif h in s.get("data", {}):
                        row.append(str(s["data"][h]))
                    else:
                        row.append("")
                rows.append(row)
            return "\n".join([",".join(row) for row in rows])
        return ""

    def stats(self) -> dict:
        """statistical information"""
        total = len(self._submissions)
        by_type = {}
        by_status = {}
        for s in self._submissions:
            t = s.get("form_type", "unknown")
            st = s.get("status", "unknown")
            by_type[t] = by_type.get(t, 0) + 1
            by_status[st] = by_status.get(st, 0) + 1
        return {
            "total_submissions": total,
            "by_type": by_type,
            "by_status": by_status,
            "forms_count": len(self._forms),
        }