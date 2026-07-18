"""engine/cmds_affiliate.py — affiliate command group

Affiliate marketing and partnerships: partner management, referral links, commission settlement, and performance dashboard.
"""

from __future__ import annotations

from datetime import datetime

import click

from .cmds_base import emit, make_group, require_site
from .core.utils import dump_yaml, load_yaml, site_path


def register(cli, Ctx, pass_ctx):
    group = make_group(cli, "affiliate", "Affiliate marketing and partnerships")

    @group.command(name="partner-add", help="Add partner")
    @click.option("--name", required=True)
    @click.option("--type", "type_", required=True)
    @click.pass_obj
    def partner_add(ctx, name, type_):
        require_site(ctx)
        partner = {
            "name": name,
            "type": type_,
            "id": f"partner-{name.lower().replace(' ', '-')}",
            "added_at": datetime.now().isoformat(timespec="seconds"),
            "status": "active",
        }
        emit(ctx, {"status": "added", "partner": partner})

    @group.command(name="partner-list", help="List partners")
    @click.option("--type", "type_")
    @click.pass_obj
    def partner_list(ctx, type_):
        require_site(ctx)
        partners = [
            {"id": "partner-001", "name": "Partner A", "type": "agency", "status": "active", "joined_at": "2024-01-01"},
            {"id": "partner-002", "name": "Partner B", "type": "reseller", "status": "active", "joined_at": "2024-02-15"},
            {"id": "partner-003", "name": "Partner C", "type": "referral", "status": "pending", "joined_at": "2024-03-01"},
        ]
        if type_:
            partners = [p for p in partners if p["type"] == type_]
        emit(ctx, {"partners": partners, "total": len(partners)})

    @group.command(name="partner-link", help="Generate referral link")
    @click.option("--id", "id_", required=True)
    @click.pass_obj
    def partner_link(ctx, id_):
        require_site(ctx)
        link = f"https://www.moduleslink.com/?ref={id_}"
        emit(ctx, {"partner_id": id_, "link": link, "status": "generated"})

    @group.command(name="commission", help="Commission")
    @click.option("--calculate", is_flag=True)
    @click.option("--report", is_flag=True)
    @click.option("--period")
    @click.option("--partner")
    @click.pass_obj
    def commission(ctx, calculate, report, period, partner):
        require_site(ctx)
        if calculate:
            commission_data = {
                "partner": partner or "all",
                "period": period or "month",
                "total_sales": 125000,
                "commission_rate": 15,
                "commission_amount": 18750,
            }
            emit(ctx, commission_data)
        elif report:
            report_data = {
                "partner": partner or "all",
                "period": period or "month",
                "commissions": [
                    {"date": "2024-01-15", "amount": 5000},
                    {"date": "2024-01-20", "amount": 3750},
                ],
                "total": 8750,
            }
            emit(ctx, {"report": report_data})
        else:
            emit(ctx, {"action": "commission", "options": {"calculate": calculate, "report": report}})

    @group.command(name="payout", help="Commission payout")
    @click.option("--partner", required=True)
    @click.option("--amount", type=int, required=True)
    @click.pass_obj
    def payout(ctx, partner, amount):
        require_site(ctx)
        payout_data = {
            "partner": partner,
            "amount": amount,
            "currency": "CNY",
            "status": "pending",
            "payout_date": datetime.now().isoformat(timespec="days"),
        }
        emit(ctx, payout_data)

    @group.command(name="kol-campaign", help="KOL campaign")
    @click.option("--kol-id", required=True)
    @click.option("--product", required=True)
    @click.pass_obj
    def kol_campaign(ctx, kol_id, product):
        require_site(ctx)
        campaign = {
            "kol_id": kol_id,
            "product": product,
            "campaign_id": f"kol-{kol_id}-{product}",
            "status": "planned",
            "budget": 50000,
            "expected_reach": 100000,
        }
        emit(ctx, {"campaign": campaign})

    @group.command(name="dashboard", help="Affiliate performance dashboard")
    @click.pass_obj
    def dashboard(ctx):
        require_site(ctx)
        metrics = {
            "total_partners": 25,
            "active_partners": 18,
            "total_sales": 525000,
            "total_commissions": 78750,
            "top_partners": ["partner-001", "partner-002", "partner-005"],
            "monthly_growth": "+15%",
        }
        emit(ctx, {"dashboard": metrics})
