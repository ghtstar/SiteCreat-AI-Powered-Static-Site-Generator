"""engine/cmds_leads.py — leads command group (Lead conversion and CRM)

Plan V1.5 §20.5: Lead conversion
Local YAML storage for lead data, providing scoring/assignment/followup/funnel/CRUD features
"""

from __future__ import annotations

import csv
import json
import uuid
from datetime import datetime, timedelta
from pathlib import Path

import click
import yaml

from .cmds_base import emit, make_group, require_site
from .core.utils import dump_yaml, load_yaml, site_path


def _leads_dir(ctx) -> Path:
    d = site_path(ctx.site) / ".sitecreat" / "leads"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _leads_path(ctx) -> Path:
    return _leads_dir(ctx) / "leads.yaml"


def _sequences_path(ctx) -> Path:
    return _leads_dir(ctx) / "sequences.yaml"


def _load_leads(ctx) -> list:
    return load_yaml(_leads_path(ctx)) or []


def _save_leads(ctx, leads: list) -> None:
    dump_yaml(leads, _leads_path(ctx))


def _find_lead(leads: list, lead_id: str) -> tuple[int, dict] | None:
    for i, lead in enumerate(leads):
        if lead.get("id") == lead_id:
            return i, lead
    return None


def _score_lead(lead: dict) -> int:
    """AI lead scoring (rule-based simulation)"""
    score = 50
    # Company size
    if lead.get("company_size", 0) > 500:
        score += 20
    elif lead.get("company_size", 0) > 100:
        score += 10
    # Budget
    if lead.get("budget", 0) > 10000:
        score += 15
    elif lead.get("budget", 0) > 1000:
        score += 8
    # Source
    source_bonus = {"referral": 15, "search": 10, "social": 5, "ads": 3, "direct": 8}
    score += source_bonus.get(lead.get("source", ""), 0)
    # Engagement
    if lead.get("message_length", 0) > 100:
        score += 5
    if lead.get("phone"):
        score += 5
    return min(100, score)


def register(cli, Ctx, pass_ctx):
    group = make_group(cli, "leads", "Lead conversion and CRM")

    @group.command(name="list", help="List leads")
    @click.option("--status")
    @click.option("--score-min", type=int)
    @click.pass_obj
    def list_(ctx, status, score_min):
        require_site(ctx)
        leads = _load_leads(ctx)
        if status:
            leads = [l for l in leads if l.get("status") == status]
        if score_min is not None:
            leads = [l for l in leads if l.get("score", 0) >= score_min]
        # Sort by creation time desc
        leads = sorted(leads, key=lambda x: x.get("created_at", ""), reverse=True)
        emit(ctx, {"leads": leads, "total": len(leads)})

    @group.command(name="show", help="Show lead details")
    @click.option("--id", "id_", required=True)
    @click.pass_obj
    def show(ctx, id_):
        require_site(ctx)
        leads = _load_leads(ctx)
        found = _find_lead(leads, id_)
        if not found:
            emit(ctx, {"error": "Lead not found"})
            return
        _, lead = found
        # Add followup history
        seq_path = _sequences_path(ctx)
        seqs = load_yaml(seq_path) or []
        lead["sequences"] = [s for s in seqs if s.get("lead_id") == id_]
        emit(ctx, lead)

    @group.command(name="score", help="AI lead scoring")
    @click.option("--id", "id_", required=True)
    @click.pass_obj
    def score(ctx, id_):
        require_site(ctx)
        leads = _load_leads(ctx)
        found = _find_lead(leads, id_)
        if not found:
            emit(ctx, {"error": "Lead not found"})
            return
        i, lead = found
        score_val = _score_lead(lead)
        lead["score"] = score_val
        # 评级
        if score_val >= 80:
            lead["grade"] = "A"
            lead["priority"] = "high"
        elif score_val >= 60:
            lead["grade"] = "B"
            lead["priority"] = "medium"
        else:
            lead["grade"] = "C"
            lead["priority"] = "low"
        leads[i] = lead
        _save_leads(ctx, leads)
        emit(ctx, {"id": id_, "score": score_val, "grade": lead["grade"], "priority": lead["priority"]})

    @group.command(name="assign", help="Assign lead")
    @click.option("--id", "id_", required=True)
    @click.option("--to", "to_", required=True, help="Assign to (salesperson)")
    @click.pass_obj
    def assign(ctx, id_, to_):
        require_site(ctx)
        leads = _load_leads(ctx)
        found = _find_lead(leads, id_)
        if not found:
            emit(ctx, {"error": "Lead not found"})
            return
        i, lead = found
        lead["assigned_to"] = to_
        lead["assigned_at"] = datetime.now().isoformat(timespec="seconds")
        if lead.get("status") == "new":
            lead["status"] = "assigned"
        leads[i] = lead
        _save_leads(ctx, leads)
        emit(ctx, {"id": id_, "assigned_to": to_, "assigned_at": lead["assigned_at"]})

    @group.command(name="followup", help="Start followup sequence")
    @click.option("--id", "id_", required=True)
    @click.option("--sequence", is_flag=True, help="Use preset sequence")
    @click.pass_obj
    def followup(ctx, id_, sequence):
        require_site(ctx)
        leads = _load_leads(ctx)
        found = _find_lead(leads, id_)
        if not found:
            emit(ctx, {"error": "Lead not found"})
            return
        _, lead = found
        seq_path = _sequences_path(ctx)
        seqs = load_yaml(seq_path) or []
        # Standard followup sequence
        steps = [
            {"step": 1, "action": "Initial email greeting", "delay_hours": 0, "template": "intro_email"},
            {"step": 2, "action": "Phone call followup", "delay_hours": 24, "template": "phone_followup"},
            {"step": 3, "action": "Product introduction email", "delay_hours": 72, "template": "product_intro"},
            {"step": 4, "action": "Case study sharing", "delay_hours": 168, "template": "case_study"},
            {"step": 5, "action": "Final followup", "delay_hours": 336, "template": "final_followup"},
        ]
        seq = {
            "id": f"seq-{uuid.uuid4().hex[:8]}",
            "lead_id": id_,
            "type": "followup",
            "steps": steps,
            "current_step": 1,
            "started_at": datetime.now().isoformat(timespec="seconds"),
            "status": "active",
        }
        seqs.append(seq)
        dump_yaml(seqs, seq_path)
        # update询盘status
        lead["status"] = "followup"
        _save_leads(ctx, leads)
        emit(ctx, {"id": id_, "sequence": seq})

    @group.command(name="nurture", help="Start nurture sequence")
    @click.option("--id", "id_", required=True)
    @click.pass_obj
    def nurture(ctx, id_):
        require_site(ctx)
        leads = _load_leads(ctx)
        found = _find_lead(leads, id_)
        if not found:
            emit(ctx, {"error": "Lead not found"})
            return
        _, lead = found
        seq_path = _sequences_path(ctx)
        seqs = load_yaml(seq_path) or []
        steps = [
            {"step": 1, "action": "Industry insight email", "delay_hours": 0, "template": "industry_insight"},
            {"step": 2, "action": "Tech article push", "delay_hours": 168, "template": "tech_article"},
            {"step": 3, "action": "Customer success story", "delay_hours": 336, "template": "success_story"},
            {"step": 4, "action": "Webinar invitation", "delay_hours": 504, "template": "webinar_invite"},
            {"step": 5, "action": "Reactivation email", "delay_hours": 720, "template": "reactivation"},
        ]
        seq = {
            "id": f"nurture-{uuid.uuid4().hex[:8]}",
            "lead_id": id_,
            "type": "nurture",
            "steps": steps,
            "current_step": 1,
            "started_at": datetime.now().isoformat(timespec="seconds"),
            "status": "active",
        }
        seqs.append(seq)
        dump_yaml(seqs, seq_path)
        lead["status"] = "nurturing"
        _save_leads(ctx, leads)
        emit(ctx, {"id": id_, "sequence": seq})

    @group.command(name="stats", help="Lead statistics")
    @click.option("--period")
    @click.pass_obj
    def stats(ctx, period):
        require_site(ctx)
        leads = _load_leads(ctx)
        # Group by status
        by_status = {}
        for l in leads:
            s = l.get("status", "new")
            by_status[s] = by_status.get(s, 0) + 1
        # Average score
        scored = [l for l in leads if "score" in l]
        avg_score = (sum(l["score"] for l in scored) / len(scored)) if scored else 0
        # Conversion rate
        converted = len([l for l in leads if l.get("status") == "converted"])
        conversion_rate = (converted / len(leads) * 100) if leads else 0
        emit(ctx, {
            "period": period,
            "total": len(leads),
            "by_status": by_status,
            "avg_score": round(avg_score, 2),
            "converted": converted,
            "conversion_rate_percent": round(conversion_rate, 2),
        })

    @group.command(name="funnel", help="Conversion funnel")
    @click.option("--period")
    @click.pass_obj
    def funnel(ctx, period):
        require_site(ctx)
        leads = _load_leads(ctx)
        stages = ["new", "assigned", "followup", "nurturing", "qualified", "converted"]
        stage_counts = {}
        for s in stages:
            stage_counts[s] = len([l for l in leads if l.get("status") == s])
        # Calculate conversion rates
        transitions = {}
        for i in range(len(stages) - 1):
            cur = stage_counts[stages[i]]
            nxt = stage_counts[stages[i + 1]]
            # Cumulative downstream stages count as conversion
            cumulative_nxt = sum(stage_counts[stages[j]] for j in range(i + 1, len(stages)))
            rate = (cumulative_nxt / cur * 100) if cur > 0 else 0
            transitions[f"{stages[i]}→{stages[i+1]}"] = round(rate, 2)
        emit(ctx, {"stages": stage_counts, "transitions_percent": transitions})

    @group.command(name="export", help="Export lead data")
    @click.option("--format", "format_", required=True, type=click.Choice(["csv", "json", "yaml"]))
    @click.pass_obj
    def export(ctx, format_):
        require_site(ctx)
        leads = _load_leads(ctx)
        out_dir = _leads_dir(ctx) / "exports"
        out_dir.mkdir(parents=True, exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        out_path = out_dir / f"leads_{ts}.{format_}"
        if format_ == "csv":
            with out_path.open("w", newline="", encoding="utf-8") as f:
                if not leads:
                    f.write("")
                else:
                    writer = csv.DictWriter(f, fieldnames=leads[0].keys())
                    writer.writeheader()
                    for l in leads:
                        writer.writerow(l)
        elif format_ == "json":
            out_path.write_text(json.dumps(leads, indent=2, ensure_ascii=False), encoding="utf-8")
        elif format_ == "yaml":
            out_path.write_text(yaml.dump(leads, allow_unicode=True, default_flow_style=False), encoding="utf-8")
        emit(ctx, {"status": "exported", "format": format_, "path": str(out_path), "count": len(leads)})

    @group.command(name="import", help="Import lead data")
    @click.option("--file", "file_", required=True)
    @click.pass_obj
    def import_(ctx, file_):
        require_site(ctx)
        f = Path(file_)
        if not f.exists():
            emit(ctx, {"error": f"File not found: {file_}"})
            return
        leads = _load_leads(ctx)
        imported = 0
        suffix = f.suffix.lower()
        if suffix == ".json":
            new_leads = json.loads(f.read_text(encoding="utf-8"))
        elif suffix in (".yaml", ".yml"):
            new_leads = yaml.safe_load(f.read_text(encoding="utf-8")) or []
        elif suffix == ".csv":
            with f.open("r", encoding="utf-8") as fp:
                reader = csv.DictReader(fp)
                new_leads = list(reader)
        else:
            emit(ctx, {"error": f"Unsupported format: {suffix}"})
            return
        for nl in new_leads:
            if not nl.get("id"):
                nl["id"] = f"lead-{uuid.uuid4().hex[:8]}"
            nl.setdefault("created_at", datetime.now().isoformat(timespec="seconds"))
            nl.setdefault("status", "new")
            leads.append(nl)
            imported += 1
        _save_leads(ctx, leads)
        emit(ctx, {"status": "imported", "imported": imported, "total": len(leads)})

    @group.command(name="crm-sync", help="CRM sync")
    @click.option("--platform", default="hubspot", type=click.Choice(["hubspot", "salesforce", "pipedrive", "zoho"]))
    @click.pass_obj
    def crm_sync(ctx, platform):
        require_site(ctx)
        leads = _load_leads(ctx)
        # Simulate sync
        synced = 0
        for l in leads:
            l.setdefault("crm", {})
            if l["crm"].get(platform) != "synced":
                l["crm"][platform] = "synced"
                l["crm"][f"{platform}_id"] = f"{platform}-{uuid.uuid4().hex[:12]}"
                synced += 1
        _save_leads(ctx, leads)
        emit(ctx, {"platform": platform, "synced": synced, "total": len(leads)})

    @group.command(name="auto-reply", help="Auto-reply configuration")
    @click.option("--config", is_flag=True, help="View/set configuration")
    @click.pass_obj
    def auto_reply(ctx, config):
        require_site(ctx)
        cfg_path = _leads_dir(ctx) / "auto_reply.yaml"
        if config:
            # settingsdefaultconfiguration
            default_cfg = {
                "enabled": True,
                "immediate_reply": {
                    "enabled": True,
                    "template": "Thank you for your inquiry, we will respond within 24 hours.",
                    "delay_minutes": 0,
                },
                "followup_24h": {
                    "enabled": True,
                    "template": "Hello, do you need more information?",
                    "delay_hours": 24,
                },
                "followup_72h": {
                    "enabled": True,
                    "template": "We would like to know if your needs have been resolved.",
                    "delay_hours": 72,
                },
            }
            dump_yaml(default_cfg, cfg_path)
            emit(ctx, {"status": "configured", "config": default_cfg})
        else:
            cfg = load_yaml(cfg_path) or {}
            emit(ctx, {"config": cfg})
