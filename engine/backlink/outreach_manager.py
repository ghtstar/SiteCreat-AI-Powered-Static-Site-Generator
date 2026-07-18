"""engine/backlink/outreach_manager.py — 链建设manage器

OutreachManager — 链机会/邮件联/合作manage
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any, Optional


class OutreachManager:
    """链建设manage器"""

    # 联status
    STATUS = ["pending", "contacted", "replied", "negotiating", "approved", "rejected", "published", "expired"]

    def __init__(self, site_name: str):
        self.site_name = site_name
        self._opportunities: list[dict] = []
        self._contacts: list[dict] = []
        self._campaigns: list[dict] = []

    # ----------------------------------------
    # 机会发现
    # ----------------------------------------

    def discover_opportunities(
        self,
        keywords: list[str],
        competitors: list[str] | None = None,
        max_results: int = 50,
    ) -> dict:
        """发现链机会"""
        opportunities = []

        # based onkeywords发现(placeholder)
        for kw in keywords:
            for i in range(max_results // len(keywords) if keywords else 0):
                opportunities.append({
                    "id": f"opp-{len(opportunities)+1}",
                    "keyword": kw,
                    "url": f"https://example-{len(opportunities)+1}.com/resource",
                    "domain_authority": 30 + (i * 5) % 70,
                    "page_authority": 20 + (i * 3) % 60,
                    "type": "resource_page",
                    "relevance_score": 70 + (i * 7) % 30,
                    "contact_email": f"contact@example-{len(opportunities)+1}.com",
                    "status": "pending",
                    "discovered_at": datetime.now().isoformat(timespec="seconds"),
                })

        # competitor链analyze
        if competitors:
            for comp in competitors:
                for i in range(5):
                    opportunities.append({
                        "id": f"opp-{len(opportunities)+1}",
                        "competitor": comp,
                        "url": f"https://example-comp-{i}.com",
                        "type": "competitor_backlink",
                        "relevance_score": 80,
                        "status": "pending",
                        "discovered_at": datetime.now().isoformat(timespec="seconds"),
                    })

        self._opportunities.extend(opportunities)

        return {
            "total_found": len(opportunities),
            "opportunities": opportunities,
            "keywords": keywords,
            "competitors": competitors or [],
        }

    # ----------------------------------------
    # 联
    # ----------------------------------------

    def contact(self, opportunity_id: str, template: str = "default", custom_message: str | None = None) -> dict:
        """联系机会"""
        opp = self._find_opportunity(opportunity_id)
        if not opp:
            return {"error": "机会notexists"}

        message = custom_message or self._generate_message(opp, template)

        contact = {
            "opportunity_id": opportunity_id,
            "template": template,
            "message": message,
            "contacted_at": datetime.now().isoformat(timespec="seconds"),
            "status": "contacted",
        }

        # update机会status
        opp["status"] = "contacted"
        opp["last_contact"] = contact["contacted_at"]

        self._contacts.append(contact)
        return contact

    def bulk_contact(self, template: str = "default", filter_status: str = "pending") -> dict:
        """batch联系"""
        contacted = 0
        for opp in self._opportunities:
            if opp["status"] == filter_status:
                self.contact(opp["id"], template)
                contacted += 1
        return {"contacted": contacted, "template": template}

    def follow_up(self, opportunity_id: str) -> dict:
        """跟进"""
        opp = self._find_opportunity(opportunity_id)
        if not opp:
            return {"error": "机会notexists"}

        opp["follow_up_count"] = opp.get("follow_up_count", 0) + 1
        opp["last_follow_up"] = datetime.now().isoformat(timespec="seconds")

        return {
            "opportunity_id": opportunity_id,
            "follow_up_count": opp["follow_up_count"],
            "status": opp["status"],
        }

    # ----------------------------------------
    # template
    # ----------------------------------------

    def _generate_message(self, opportunity: dict, template: str) -> str:
        """generate联邮件"""
        templates = {
            "default": f"""Hi,

I hope this email finds you well. I came across your page {opportunity.get('url', '')} and found it very helpful.

I wanted to reach out because I think our content on {self.site_name} would be a valuable addition to your resource list. We've created comprehensive guides that your readers might find useful.

Would you be open to adding a link to our resource? I'd be happy to reciprocate or provide any value in return.

Best regards,
{self.site_name} Team""",

            "guest_post": f"""Hi,

I'm a writer at {self.site_name} and I'd love to contribute a guest post to your blog.

I've been following your content on {opportunity.get('keyword', 'industry topics')} and I have some ideas for articles that would resonate with your audience:

1. "10 Industry Trends to Watch in 2024"
2. "A Complete Guide to Getting Started"

Each post would be 1500+ words, original, and include actionable insights.

Would you be interested? I'd love to hear your thoughts.

Best regards,
{self.site_name} Team""",

            "broken_link": f"""Hi,

I was reading your great article at {opportunity.get('url', '')} and noticed a broken link pointing to [old-url].

I have a similar resource on {self.site_name} that might be a good replacement: [our-url]

Would you consider updating the link? It would help your readers find relevant information.

Thank you!
{self.site_name} Team""",
        }
        return templates.get(template, templates["default"])

    # ----------------------------------------
    # manage
    # ----------------------------------------

    def update_status(self, opportunity_id: str, status: str, notes: str = "") -> dict:
        """update机会status"""
        if status not in self.STATUS:
            return {"error": f"效status: {status}"}

        opp = self._find_opportunity(opportunity_id)
        if not opp:
            return {"error": "机会notexists"}

        opp["status"] = status
        opp["updated_at"] = datetime.now().isoformat(timespec="seconds")
        if notes:
            opp["notes"] = notes

        return {"opportunity_id": opportunity_id, "status": status}

    def list_opportunities(self, status: str | None = None) -> list[dict]:
        """列机会"""
        if status:
            return [o for o in self._opportunities if o["status"] == status]
        return self._opportunities

    # ----------------------------------------
    # statistics
    # ----------------------------------------

    def stats(self) -> dict:
        """链statistics"""
        by_status = {}
        for opp in self._opportunities:
            by_status[opp["status"]] = by_status.get(opp["status"], 0) + 1

        success_rate = 0
        if self._opportunities:
            success = by_status.get("published", 0) + by_status.get("approved", 0)
            success_rate = (success / len(self._opportunities)) * 100

        return {
            "total_opportunities": len(self._opportunities),
            "by_status": by_status,
            "contacts_made": len(self._contacts),
            "success_rate": round(success_rate, 2),
        }

    # ----------------------------------------
    # helper
    # ----------------------------------------

    def _find_opportunity(self, opp_id: str) -> dict | None:
        for opp in self._opportunities:
            if opp["id"] == opp_id:
                return opp
        return None
