"""engine/rule/rule_engine.py — AI adaptiverule engine

RuleEngine — rule学习/matching/optimize
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Optional


class RuleEngine:
    """AI adaptiverule engine"""

    def __init__(self):
        self._rules: list[dict] = []
        self._learned_patterns: dict = {}

    # ----------------------------------------
    # rulemanage
    # ----------------------------------------

    def add_rule(
        self,
        name: str,
        condition: dict,
        action: dict,
        priority: int = 0,
    ) -> dict:
        """addrule"""
        rule = {
            "id": f"rule-{len(self._rules)+1}",
            "name": name,
            "condition": condition,
            "action": action,
            "priority": priority,
            "created_at": datetime.now().isoformat(timespec="seconds"),
            "hits": 0,
        }
        self._rules.append(rule)
        self._rules.sort(key=lambda r: -r["priority"])
        return rule

    def list_rules(self, category: str | None = None) -> list[dict]:
        """listrule"""
        if category:
            return [r for r in self._rules if r["condition"].get("category") == category]
        return self._rules

    def remove_rule(self, rule_id: str) -> dict:
        """deleterule"""
        self._rules = [r for r in self._rules if r["id"] != rule_id]
        return {"removed": rule_id}

    # ----------------------------------------
    # rulematching
    # ----------------------------------------

    def evaluate(self, context: dict) -> list[dict]:
        """evaluate上下文, returnmatching的rule"""
        matched = []
        for rule in self._rules:
            if self._match_condition(rule["condition"], context):
                rule["hits"] += 1
                matched.append(rule)
        return matched

    def apply(self, context: dict) -> dict:
        """apply rules上下文"""
        matched = self.evaluate(context)
        actions = []
        for rule in matched:
            actions.append({
                "rule_id": rule["id"],
                "rule_name": rule["name"],
                "action": rule["action"],
            })
        return {
            "matched_rules": len(matched),
            "actions": actions,
            "context": context,
        }

    def _match_condition(self, condition: dict, context: dict) -> bool:
        """matching件"""
        for key, expected in condition.items():
            if key == "category":
                continue
            actual = context.get(key)
            if isinstance(expected, dict):
                # operation符matching
                if "$eq" in expected and actual != expected["$eq"]:
                    return False
                if "$ne" in expected and actual == expected["$ne"]:
                    return False
                if "$gt" in expected and not (actual and actual > expected["$gt"]):
                    return False
                if "$lt" in expected and not (actual and actual < expected["$lt"]):
                    return False
                if "$in" in expected and actual not in expected["$in"]:
                    return False
                if "$contains" in expected and not (actual and expected["$contains"] in actual):
                    return False
            elif actual != expected:
                return False
        return True

    # ----------------------------------------
    # 学习
    # ----------------------------------------

    def learn(self, examples: list[dict]) -> dict:
        """从example学习rule"""
        learned = 0
        for example in examples:
            pattern = self._extract_pattern(example)
            if pattern:
                self._learned_patterns[pattern["key"]] = pattern
                # auto-generaterule
                self.add_rule(
                    name=f"learned-{pattern['key']}",
                    condition=pattern["condition"],
                    action=pattern["action"],
                    priority=1,
                )
                learned += 1
        return {"learned": learned, "total_patterns": len(self._learned_patterns)}

    def _extract_pattern(self, example: dict) -> dict | None:
        """extractmode"""
        # simplify: based on输入输出extractmode
        inputs = example.get("input", {})
        output = example.get("output", {})

        if not inputs or not output:
            return None

        # 找出最有区度的字段
        key_field = next(iter(inputs.keys()))

        return {
            "key": f"{key_field}_{inputs[key_field]}",
            "condition": {key_field: inputs[key_field]},
            "action": output,
        }

    # ----------------------------------------
    # optimize
    # ----------------------------------------

    def optimize(self) -> dict:
        """optimizerule集"""
        # remove低命rule
        before = len(self._rules)
        self._rules = [r for r in self._rules if r["hits"] > 0 or r["priority"] >= 5]
        after = len(self._rules)

        # 命re-sort
        self._rules.sort(key=lambda r: (-r["priority"], -r["hits"]))

        return {
            "before": before,
            "after": after,
            "removed": before - after,
        }

    def stats(self) -> dict:
        """rulestatistics"""
        total_hits = sum(r["hits"] for r in self._rules)
        return {
            "total_rules": len(self._rules),
            "total_hits": total_hits,
            "learned_patterns": len(self._learned_patterns),
            "top_rules": sorted(self._rules, key=lambda r: -r["hits"])[:5],
        }

    # ----------------------------------------
    # import/export
    # ----------------------------------------

    def export_rules(self) -> list[dict]:
        """exportrule"""
        return self._rules

    def import_rules(self, rules: list[dict]) -> dict:
        """importrule"""
        imported = 0
        for rule in rules:
            self._rules.append(rule)
            imported += 1
        self._rules.sort(key=lambda r: -r["priority"])
        return {"imported": imported}
