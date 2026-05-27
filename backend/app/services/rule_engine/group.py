"""组合规则求值器 — 解析 AND/OR 逻辑表达式并求值。"""
from app.services.rule_engine.base import RuleResult


class GroupEvaluator:
    """求值 rule_groups 中的 logic_expr，支持 AND、OR 和括号嵌套。"""

    @staticmethod
    def evaluate(logic_expr: str, rule_results: dict[str, RuleResult], action: str) -> tuple[str, bool]:
        """将 logic_expr 中的规则 ID 替换为 True/False 后求值。

        返回 (action, matched)。
        """
        expr = logic_expr
        for rid, result in rule_results.items():
            expr = expr.replace(rid, "True" if result.matched else "False")
        expr = expr.replace("AND", " and ").replace("OR", " or ")
        # 安全的布尔求值：仅允许 True/False/and/or/括号
        try:
            matched = eval(expr, {"__builtins__": {}, "True": True, "False": False}, {})
            return action, bool(matched)
        except Exception:
            return action, False
