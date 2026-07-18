"""engine/promo/promotion_engine.py — promotion engine

PromotionEngine — 多platformcontent发/社交媒体推广/邮件营销
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any, Optional


class PromotionEngine:
    """promotion engine"""

    # platform
    PLATFORMS = {
        "twitter": {"name": "Twitter/X", "max_length": 280, "api": "twitter_api"},
        "linkedin": {"name": "LinkedIn", "max_length": 3000, "api": "linkedin_api"},
        "facebook": {"name": "Facebook", "max_length": 63206, "api": "facebook_api"},
        "medium": {"name": "Medium", "max_length": None, "api": "medium_api"},
        "reddit": {"name": "Reddit", "max_length": 40000, "api": "reddit_api"},
        "telegram": {"name": "Telegram", "max_length": 4096, "api": "telegram_bot"},
        "weibo": {"name": "Weibo", "max_length": 140, "api": "weibo_api"},
        "wechat": {"name": "WeChat公众号", "max_length": 20000, "api": "wechat_api"},
        "email": {"name": "邮件", "max_length": None, "api": "smtp"},
        "rss": {"name": "RSS", "max_length": None, "api": "rss_feed"},
    }

    def __init__(self, site_name: str):
        self.site_name = site_name
        self._campaigns: list[dict] = []

    # ----------------------------------------
    # 推广
    # ----------------------------------------

    def promote(
        self,
        content: dict,
        platforms: list[str],
        schedule: str | None = None,
        customize: bool = True,
    ) -> dict:
        """推广content多platform"""
        results = []

        for platform in platforms:
            if platform not in self.PLATFORMS:
                results.append({"platform": platform, "status": "error", "message": "notsupport的platform"})
                continue

            platform_info = self.PLATFORMS[platform]

            # 定制content
            if customize:
                post = self._customize_content(content, platform)
            else:
                post = content

            # 长度check
            if platform_info["max_length"]:
                text = post.get("text", "")
                if len(text) > platform_info["max_length"]:
                    post["text"] = text[:platform_info["max_length"] - 3] + "..."
                    post["truncated"] = True

            # 发布(placeholder)
            result = {
                "platform": platform,
                "content": post,
                "scheduled_at": schedule,
                "status": "published" if not schedule else "scheduled",
                "published_at": datetime.now().isoformat(timespec="seconds") if not schedule else None,
            }
            results.append(result)

        return {
            "content_id": content.get("id"),
            "platforms": len(platforms),
            "results": results,
            "timestamp": datetime.now().isoformat(timespec="seconds"),
        }

    def schedule_campaign(
        self,
        content: dict,
        platforms: list[str],
        start_date: str,
        interval_hours: int = 24,
        duration_days: int = 7,
    ) -> dict:
        """schedule promotion"""
        start = datetime.fromisoformat(start_date)
        schedule = []

        for day in range(duration_days):
            for platform in platforms:
                publish_time = start + timedelta(days=day, hours=interval_hours * day)
                schedule.append({
                    "platform": platform,
                    "scheduled_at": publish_time.isoformat(timespec="seconds"),
                })

        campaign = {
            "content_id": content.get("id"),
            "start_date": start_date,
            "duration_days": duration_days,
            "interval_hours": interval_hours,
            "schedule": schedule,
            "total_posts": len(schedule),
        }
        self._campaigns.append(campaign)
        return campaign

    # ----------------------------------------
    # content定制
    # ----------------------------------------

    def _customize_content(self, content: dict, platform: str) -> dict:
        """为platform定制content"""
        title = content.get("title", "")
        url = content.get("url", "")
        description = content.get("description", "")

        if platform == "twitter":
            hashtags = " ".join(f"#{t}" for t in content.get("tags", [])[:3])
            text = f"{title}\n\n{url}\n\n{hashtags}"
            return {"text": text, "url": url}
        if platform == "linkedin":
            text = f"{title}\n\n{description}\n\n{url}\n\n#industry #professional"
            return {"text": text, "url": url}
        if platform == "facebook":
            text = f"📖 {title}\n\n{description}\n\n🔗 {url}"
            return {"text": text, "url": url, "image": content.get("image")}
        if platform == "medium":
            return {"title": title, "content": content.get("body", description), "tags": content.get("tags", [])}
        if platform == "reddit":
            return {"title": title, "content": f"{description}\n\n{url}", "subreddit": content.get("subreddit", "general")}
        if platform == "email":
            return {
                "subject": title,
                "body": f"{description}\n\n阅读全文: {url}",
                "to": content.get("email_list", []),
            }
        if platform == "rss":
            return {"title": title, "description": description, "link": url, "pub_date": datetime.now().isoformat()}
        return {"text": f"{title}\n{url}", "url": url}

    # ----------------------------------------
    # analyze
    # ----------------------------------------

    def analytics(self, campaign_id: str | None = None) -> dict:
        """推广analyze"""
        return {
            "total_campaigns": len(self._campaigns),
            "total_posts": sum(c["total_posts"] for c in self._campaigns),
            "platforms_used": list(set(p for c in self._campaigns for p in [s["platform"] for s in c["schedule"]])),
            "metrics": {
                "impressions": 0,
                "clicks": 0,
                "shares": 0,
                "engagement_rate": 0,
            },
            "status": "placeholder",
        }

    def list_campaigns(self) -> list[dict]:
        """list活动"""
        return self._campaigns

    def get_platform_info(self, platform: str) -> dict:
        """getplatforminfo"""
        return self.PLATFORMS.get(platform, {})

    def list_platforms(self) -> dict:
        """listallplatform"""
        return self.PLATFORMS
