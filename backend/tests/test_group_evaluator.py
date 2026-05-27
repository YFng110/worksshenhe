"""组合规则求值器测试。"""
import pytest
from app.services.rule_engine.base import RuleResult
from app.services.rule_engine.group import GroupEvaluator


class TestGroupEvaluator:
    def test_single_condition_true(self):
        results = {"r1": RuleResult("r1", "keyword", True, {"hits": 2})}
        expr = "r1"
        action, matched = GroupEvaluator.evaluate(expr, results, "flag")
        assert matched is True
        assert action == "flag"

    def test_and_both_true(self):
        results = {
            "r1": RuleResult("r1", "keyword", True, {}),
            "r2": RuleResult("r2", "nsfw", True, {"score": 0.9}),
        }
        expr = "r1 AND r2"
        action, matched = GroupEvaluator.evaluate(expr, results, "reject")
        assert matched is True

    def test_and_one_false(self):
        results = {
            "r1": RuleResult("r1", "keyword", True, {}),
            "r2": RuleResult("r2", "nsfw", False, {}),
        }
        expr = "r1 AND r2"
        _, matched = GroupEvaluator.evaluate(expr, results, "reject")
        assert matched is False

    def test_or_one_true(self):
        results = {
            "r1": RuleResult("r1", "keyword", False, {}),
            "r2": RuleResult("r2", "nsfw", True, {}),
        }
        expr = "r1 OR r2"
        _, matched = GroupEvaluator.evaluate(expr, results, "flag")
        assert matched is True

    def test_nested_expr(self):
        results = {
            "r1": RuleResult("r1", "keyword", False, {}),
            "r2": RuleResult("r2", "nsfw", True, {}),
            "r3": RuleResult("r3", "nlp", True, {"score": 0.9}),
        }
        expr = "r1 OR (r2 AND r3)"
        _, matched = GroupEvaluator.evaluate(expr, results, "flag")
        assert matched is True
