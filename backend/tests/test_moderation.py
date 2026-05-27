"""审核编排器测试。"""
import pytest
from app.services.moderation import ModerationOrchestrator
from app.services.rule_engine.keyword import KeywordRule


class TestModerationOrchestrator:
    @pytest.mark.asyncio
    async def test_text_with_keyword_hit(self):
        """文本命中黑名单关键词 → flagged。"""
        rules = [
            KeywordRule("r1", {"keywords": ["违禁词"], "mode": "black"}),
        ]
        rule_groups = []
        orchestrator = ModerationOrchestrator(rules, rule_groups)
        verdict, detail = await orchestrator.moderate(text="这段文字包含违禁词", image_path=None)
        assert verdict == "flagged"
        assert len(detail["rule_results"]) == 1
        assert detail["rule_results"][0]["matched"] is True

    @pytest.mark.asyncio
    async def test_text_clean(self):
        """干净文本 → passed。"""
        rules = [
            KeywordRule("r1", {"keywords": ["违禁词"], "mode": "black"}),
        ]
        rule_groups = []
        orchestrator = ModerationOrchestrator(rules, rule_groups)
        verdict, detail = await orchestrator.moderate(text="正常内容", image_path=None)
        assert verdict == "passed"

    @pytest.mark.asyncio
    async def test_group_triggers_reject(self):
        """组合规则触发 → rejected。"""
        rule_id = "r1"
        rules = [KeywordRule(rule_id, {"keywords": ["敏感词"], "mode": "black"})]
        rule_groups = [{
            "id": "g1",
            "logic_expr": "r1",
            "action": "reject",
            "enabled": True,
        }]
        orchestrator = ModerationOrchestrator(rules, rule_groups)
        verdict, _ = await orchestrator.moderate(text="包含敏感词", image_path=None)
        assert verdict == "rejected"
