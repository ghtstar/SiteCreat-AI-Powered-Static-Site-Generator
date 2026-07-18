"""engine/core/token_budget.py — Token 预算manage"""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from .utils import dump_json, load_json


class TokenBudget:
    """Token 预算manage器"""

    def __init__(self, state_file: Path | str):
        self.state_file = Path(state_file)
        self.state: dict[str, Any] = self._load_state()

    def _load_state(self) -> dict[str, Any]:
        if self.state_file.exists():
            return load_json(self.state_file)
        return {
            "daily_budget": 100000,
            "monthly_budget": 2000000,
            "spent_today": 0,
            "spent_month": 0,
            "last_reset_day": "",
            "last_reset_month": "",
            "history": [],
        }

    def _save_state(self) -> None:
        self.state_file.parent.mkdir(parents=True, exist_ok=True)
        dump_json(self.state, self.state_file)

    def _maybe_reset(self) -> None:
        today = datetime.now().strftime("%Y-%m-%d")
        month = datetime.now().strftime("%Y-%m")
        if self.state["last_reset_day"] != today:
            self.state["spent_today"] = 0
            self.state["last_reset_day"] = today
        if self.state["last_reset_month"] != month:
            self.state["spent_month"] = 0
            self.state["last_reset_month"] = month

    # ----------------------------------------
    # 预算settings
    # ----------------------------------------

    def set_daily_budget(self, amount: int) -> None:
        self.state["daily_budget"] = amount
        self._save_state()

    def set_monthly_budget(self, amount: int) -> None:
        self.state["monthly_budget"] = amount
        self._save_state()

    # ----------------------------------------
    # consume
    # ----------------------------------------

    def spend(self, tokens: int, task: str = "") -> bool:
        """consume token, return预算内"""
        self._maybe_reset()
        new_daily = self.state["spent_today"] + tokens
        new_monthly = self.state["spent_month"] + tokens
        if new_daily > self.state["daily_budget"]:
            return False
        if new_monthly > self.state["monthly_budget"]:
            return False
        self.state["spent_today"] = new_daily
        self.state["spent_month"] = new_monthly
        self.state["history"].append(
            {
                "date": datetime.now().isoformat(timespec="seconds"),
                "task": task,
                "tokens": tokens,
            }
        )
        # keep recent 1000 记录
        if len(self.state["history"]) > 1000:
            self.state["history"] = self.state["history"][-1000:]
        self._save_state()
        return True

    # ----------------------------------------
    # query
    # ----------------------------------------

    def remaining_daily(self) -> int:
        self._maybe_reset()
        return max(0, self.state["daily_budget"] - self.state["spent_today"])

    def remaining_monthly(self) -> int:
        self._maybe_reset()
        return max(0, self.state["monthly_budget"] - self.state["spent_month"])

    def report(self, period: str = "today") -> dict:
        """generateconsumereport"""
        self._maybe_reset()
        if period == "today":
            return {
                "period": "today",
                "budget": self.state["daily_budget"],
                "spent": self.state["spent_today"],
                "remaining": self.remaining_daily(),
                "utilization": f"{self.state['spent_today'] / max(1, self.state['daily_budget']) * 100:.1f}%",
            }
        if period == "month":
            return {
                "period": "month",
                "budget": self.state["monthly_budget"],
                "spent": self.state["spent_month"],
                "remaining": self.remaining_monthly(),
                "utilization": f"{self.state['spent_month'] / max(1, self.state['monthly_budget']) * 100:.1f}%",
            }
        # history 7 天
        seven_days_ago = datetime.now() - timedelta(days=7)
        history = [
            h for h in self.state["history"]
            if datetime.fromisoformat(h["date"]) >= seven_days_ago
        ]
        return {"period": "7d", "records": len(history), "history": history}
