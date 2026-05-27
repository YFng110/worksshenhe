"""审核编排器 — 运行所有规则，汇总结果，应用规则组判定最终结论。"""
from app.services.rule_engine.base import BaseRule, RuleResult
from app.services.rule_engine.group import GroupEvaluator


class ModerationOrchestrator:
    """遍历所有启用的规则，汇总单条结果，再根据规则组判定最终结论。"""

    def __init__(self, rules: list[BaseRule], rule_groups: list[dict]):
        self.rules = rules
        self.rule_groups = sorted(
            [g for g in rule_groups if g.get("enabled", True)],
            key=lambda g: g.get("priority", 0),
        )

    async def moderate(self, text: str | None, image_path: str | None) -> tuple[str, dict]:
        """执行审核，返回 (verdict, detail)。"""
        # 运行所有规则
        rule_results: dict[str, RuleResult] = {}
        results_detail = []
        for rule in self.rules:
            result = await rule.evaluate(text=text, image_path=image_path)
            rule_results[str(rule.rule_id)] = result
            results_detail.append({
                "rule_id": str(rule.rule_id),
                "rule_type": rule.rule_type,
                "matched": result.matched,
                "detail": result.detail,
            })

        # 检查规则组：按优先级，第一个命中的组决定结果
        for group in self.rule_groups:
            action, matched = GroupEvaluator.evaluate(
                group["logic_expr"], rule_results, group["action"]
            )
            if matched:
                verdict = "rejected" if action == "reject" else "flagged"
                return verdict, {"rule_results": results_detail, "triggered_group": group["id"]}

        # 没有规则组命中 → 检查是否有任何单条规则命中
        any_matched = any(r.matched for r in rule_results.values())
        verdict = "flagged" if any_matched else "passed"
        return verdict, {"rule_results": results_detail, "triggered_group": None}
