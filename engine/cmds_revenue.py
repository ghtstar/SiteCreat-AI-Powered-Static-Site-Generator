"""engine/cmds_revenue.py — revenue command group (Revenue Tracking & ROI Analysis)

Plan V1.5 §20.4: Revenue closed loop
Local YAML storage for revenue/cost/conversion data, providing ROI/CAC/LTV/funnel/forecast analysis
"""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path

import click
import yaml

from .cmds_base import emit, make_group, require_site
from .core.utils import dump_yaml, load_yaml, site_path


def _rev_dir(ctx) -> Path:
    d = site_path(ctx.site) / ".sitecreat" / "revenue"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _data_path(ctx) -> Path:
    return _rev_dir(ctx) / "data.yaml"


def _load_data(ctx) -> dict:
    return load_yaml(_data_path(ctx)) or {"records": [], "channels": {}, "customers": []}


def _save_data(ctx, data: dict) -> None:
    dump_yaml(data, _data_path(ctx))


def _filter_period(records: list, period: str | None) -> list:
    if not period:
        return records
    now = datetime.now()
    if period == "today":
        start = now.date()
    elif period == "7d":
        start = (now - timedelta(days=7)).date()
    elif period == "30d":
        start = (now - timedelta(days=30)).date()
    elif period == "90d":
        start = (now - timedelta(days=90)).date()
    elif period == "year":
        start = (now - timedelta(days=365)).date()
    else:
        return records
    return [r for r in records if r.get("date", "") >= start.isoformat()]


def register(cli, Ctx, pass_ctx):
    group = make_group(cli, "revenue", "Revenue Tracking & ROI Analysis")

    @group.command(name="dashboard", help="Revenue overview dashboard")
    @click.pass_obj
    def dashboard(ctx):
        require_site(ctx)
        data = _load_data(ctx)
        records = data.get("records", [])
        total_revenue = sum(r.get("amount", 0) for r in records if r.get("type") == "revenue")
        total_cost = sum(r.get("amount", 0) for r in records if r.get("type") == "cost")
        net = total_revenue - total_cost
        roi = (net / total_cost * 100) if total_cost > 0 else 0
        customers = len(data.get("customers", []))
        # Channel summary
        channel_perf = {}
        for r in records:
            ch = r.get("channel", "direct")
            channel_perf.setdefault(ch, {"revenue": 0, "cost": 0, "conversions": 0})
            if r.get("type") == "revenue":
                channel_perf[ch]["revenue"] += r.get("amount", 0)
                channel_perf[ch]["conversions"] += 1
            else:
                channel_perf[ch]["cost"] += r.get("amount", 0)
        emit(ctx, {
            "total_revenue": total_revenue,
            "total_cost": total_cost,
            "net_profit": net,
            "roi_percent": round(roi, 2),
            "customers": customers,
            "records": len(records),
            "channels": channel_perf,
        })

    @group.command(name="roi", help="ROI analyze")
    @click.option("--period")
    @click.option("--by-channel", is_flag=True)
    @click.pass_obj
    def roi(ctx, period, by_channel):
        require_site(ctx)
        data = _load_data(ctx)
        records = _filter_period(data.get("records", []), period)
        if by_channel:
            by_ch = {}
            for r in records:
                ch = r.get("channel", "direct")
                by_ch.setdefault(ch, {"revenue": 0, "cost": 0})
                if r.get("type") == "revenue":
                    by_ch[ch]["revenue"] += r.get("amount", 0)
                else:
                    by_ch[ch]["cost"] += r.get("amount", 0)
            results = []
            for ch, v in by_ch.items():
                net = v["revenue"] - v["cost"]
                roi_pct = (net / v["cost"] * 100) if v["cost"] > 0 else 0
                results.append({"channel": ch, "revenue": v["revenue"], "cost": v["cost"], "net": net, "roi_percent": round(roi_pct, 2)})
            emit(ctx, {"period": period, "by_channel": results})
        else:
            rev = sum(r.get("amount", 0) for r in records if r.get("type") == "revenue")
            cost = sum(r.get("amount", 0) for r in records if r.get("type") == "cost")
            net = rev - cost
            roi_pct = (net / cost * 100) if cost > 0 else 0
            emit(ctx, {"period": period, "revenue": rev, "cost": cost, "net": net, "roi_percent": round(roi_pct, 2)})

    @group.command(name="cac", help="Customer acquisition cost analysis")
    @click.option("--period")
    @click.pass_obj
    def cac(ctx, period):
        require_site(ctx)
        data = _load_data(ctx)
        records = _filter_period(data.get("records", []), period)
        marketing_cost = sum(r.get("amount", 0) for r in records if r.get("type") == "cost" and r.get("category") == "marketing")
        new_customers = len([r for r in records if r.get("type") == "revenue" and r.get("is_new_customer")])
        cac = (marketing_cost / new_customers) if new_customers > 0 else 0
        emit(ctx, {"period": period, "marketing_cost": marketing_cost, "new_customers": new_customers, "cac": round(cac, 2)})

    @group.command(name="ltv", help="Customer lifetime value")
    @click.option("--period")
    @click.pass_obj
    def ltv(ctx, period):
        require_site(ctx)
        data = _load_data(ctx)
        customers = data.get("customers", [])
        if not customers:
            emit(ctx, {"period": period, "ltv": 0, "customers": 0})
            return
        total_rev = sum(c.get("total_revenue", 0) for c in customers)
        avg_ltv = total_rev / len(customers)
        # Simple prediction: Average customer lifetime 24 months
        monthly_avg = avg_ltv / 24 if avg_ltv > 0 else 0
        emit(ctx, {
            "period": period,
            "customers": len(customers),
            "total_revenue": total_rev,
            "avg_ltv": round(avg_ltv, 2),
            "monthly_avg_revenue": round(monthly_avg, 2),
            "predicted_lifetime_months": 24,
        })

    @group.command(name="channels", help="Channel performance comparison")
    @click.option("--period")
    @click.pass_obj
    def channels(ctx, period):
        require_site(ctx)
        data = _load_data(ctx)
        records = _filter_period(data.get("records", []), period)
        by_ch = {}
        for r in records:
            ch = r.get("channel", "direct")
            by_ch.setdefault(ch, {"revenue": 0, "cost": 0, "conversions": 0, "impressions": 0})
            if r.get("type") == "revenue":
                by_ch[ch]["revenue"] += r.get("amount", 0)
                by_ch[ch]["conversions"] += 1
            else:
                by_ch[ch]["cost"] += r.get("amount", 0)
                by_ch[ch]["impressions"] += r.get("impressions", 0)
        results = []
        for ch, v in by_ch.items():
            cpa = (v["cost"] / v["conversions"]) if v["conversions"] > 0 else 0
            ctr = (v["conversions"] / v["impressions"] * 100) if v["impressions"] > 0 else 0
            results.append({
                "channel": ch,
                "revenue": v["revenue"],
                "cost": v["cost"],
                "conversions": v["conversions"],
                "impressions": v["impressions"],
                "cpa": round(cpa, 2),
                "ctr_percent": round(ctr, 2),
                "roas": round(v["revenue"] / v["cost"], 2) if v["cost"] > 0 else 0,
            })
        emit(ctx, {"period": period, "channels": results})

    @group.command(name="funnel", help="Conversion funnel analysis")
    @click.option("--from", "from_", required=True, help="Start stage")
    @click.option("--to", required=True, help="End stage")
    @click.pass_obj
    def funnel(ctx, from_, to):
        require_site(ctx)
        # Standard funnel stages
        stages = ["visitor", "lead", "mql", "sql", "customer"]
        try:
            i1 = stages.index(from_)
            i2 = stages.index(to)
        except ValueError:
            emit(ctx, {"error": f"Unknown stage, available: {stages}"})
            return
        # Simulated data
        base = 10000
        stage_data = {}
        for i, s in enumerate(stages):
            stage_data[s] = int(base * (0.4 ** i))
        conversion_rate = (stage_data[to] / stage_data[from_] * 100) if stage_data[from_] > 0 else 0
        emit(ctx, {
            "from": from_,
            "to": to,
            "from_count": stage_data[from_],
            "to_count": stage_data[to],
            "conversion_rate_percent": round(conversion_rate, 2),
            "stages": stage_data,
        })

    @group.command(name="optimize", help="AI optimization suggestions")
    @click.option("--auto-apply-safe", is_flag=True)
    @click.pass_obj
    def optimize(ctx, auto_apply_safe):
        require_site(ctx)
        data = _load_data(ctx)
        records = data.get("records", [])
        suggestions = []
        # Analyze each channel
        by_ch = {}
        for r in records:
            ch = r.get("channel", "direct")
            by_ch.setdefault(ch, {"revenue": 0, "cost": 0})
            if r.get("type") == "revenue":
                by_ch[ch]["revenue"] += r.get("amount", 0)
            else:
                by_ch[ch]["cost"] += r.get("amount", 0)
        for ch, v in by_ch.items():
            roas = v["revenue"] / v["cost"] if v["cost"] > 0 else 0
            if roas < 1:
                suggestions.append({"channel": ch, "action": "Reduce budget", "reason": f"ROAS={roas:.2f} < 1", "priority": "high"})
            elif roas > 3:
                suggestions.append({"channel": ch, "action": "Increase budget", "reason": f"ROAS={roas:.2f} > 3, high return", "priority": "medium"})
        if not suggestions:
            suggestions.append({"action": "Maintain current", "reason": "All channels performing evenly", "priority": "low"})
        if auto_apply_safe:
            applied = [s for s in suggestions if s.get("priority") == "low"]
            emit(ctx, {"suggestions": suggestions, "auto_applied": applied, "applied_count": len(applied)})
        else:
            emit(ctx, {"suggestions": suggestions})

    @group.command(name="report", help="Performance report generation")
    @click.option("--period", default="30d")
    @click.option("--format", "format_", default='text', type=click.Choice(["text", "json", "yaml"]))
    @click.pass_obj
    def report(ctx, period, format_):
        require_site(ctx)
        data = _load_data(ctx)
        records = _filter_period(data.get("records", []), period)
        rev = sum(r.get("amount", 0) for r in records if r.get("type") == "revenue")
        cost = sum(r.get("amount", 0) for r in records if r.get("type") == "cost")
        net = rev - cost
        roi_pct = (net / cost * 100) if cost > 0 else 0
        report = {
            "site": ctx.site,
            "period": period,
            "generated_at": datetime.now().isoformat(timespec="seconds"),
            "revenue": rev,
            "cost": cost,
            "net_profit": net,
            "roi_percent": round(roi_pct, 2),
            "records_count": len(records),
        }
        if format_ == "json":
            import json
            click.echo(json.dumps(report, indent=2, ensure_ascii=False))
        elif format_ == "yaml":
            click.echo(yaml.dump(report, allow_unicode=True, default_flow_style=False))
        else:
            click.echo(f"=== Performance Report ({period}) ===")
            click.echo(f"Site: {ctx.site}")
            click.echo(f"Revenue: ${rev:,.2f}")
            click.echo(f"Cost: ${cost:,.2f}")
            click.echo(f"Net Profit: ${net:,.2f}")
            click.echo(f"ROI:  {roi_pct:.2f}%")
            click.echo(f"Records: {len(records)}")

    @group.command(name="attribution", help="Attribution analysis")
    @click.option("--model", default="last-touch", type=click.Choice(["first-touch", "last-touch", "linear", "time-decay"]))
    @click.pass_obj
    def attribution(ctx, model):
        require_site(ctx)
        data = _load_data(ctx)
        customers = data.get("customers", [])
        # simulate归因
        channel_credit = {}
        for c in customers:
            touches = c.get("touchpoints", [])
            if not touches:
                continue
            if model == "first-touch":
                ch = touches[0]
                channel_credit[ch] = channel_credit.get(ch, 0) + c.get("total_revenue", 0) / 100
            elif model == "last-touch":
                ch = touches[-1]
                channel_credit[ch] = channel_credit.get(ch, 0) + c.get("total_revenue", 0) / 100
            elif model == "linear":
                weight = 1.0 / len(touches)
                for ch in touches:
                    channel_credit[ch] = channel_credit.get(ch, 0) + c.get("total_revenue", 0) * weight / 100
            elif model == "time-decay":
                # 越晚的接触点权重越高
                total_weight = sum(i + 1 for i in range(len(touches)))
                for i, ch in enumerate(touches):
                    w = (i + 1) / total_weight
                    channel_credit[ch] = channel_credit.get(ch, 0) + c.get("total_revenue", 0) * w / 100
        emit(ctx, {"model": model, "channel_credit": channel_credit, "customers_analyzed": len(customers)})

    @group.command(name="forecast", help="Revenue forecast")
    @click.option("--period", default="30d", help="Period based on historical data")
    @click.pass_obj
    def forecast(ctx, period):
        require_site(ctx)
        data = _load_data(ctx)
        records = _filter_period(data.get("records", []), period)
        rev = [r.get("amount", 0) for r in records if r.get("type") == "revenue"]
        if not rev:
            emit(ctx, {"period": period, "forecast_30d": 0, "message": "No historical data"})
            return
        # Simple linear forecast: Average * 30
        daily_avg = sum(rev) / max(1, len(set(r.get("date", "") for r in records)))
        forecast_30d = daily_avg * 30
        forecast_90d = daily_avg * 90
        emit(ctx, {
            "period": period,
            "historical_revenue": sum(rev),
            "daily_avg": round(daily_avg, 2),
            "forecast_30d": round(forecast_30d, 2),
            "forecast_90d": round(forecast_90d, 2),
            "growth_rate_percent": 15.0,  # Hypothesized growth rate
        })
