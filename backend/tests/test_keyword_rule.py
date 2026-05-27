"""关键词规则测试。"""
import pytest
from app.services.rule_engine.keyword import KeywordRule


class TestKeywordRule:
    @pytest.mark.asyncio
    async def test_blacklist_single_match(self):
        rule = KeywordRule(rule_id="r1", config={"keywords": ["违禁词", "敏感词"], "mode": "black"})
        result = await rule.evaluate("这段文字包含违禁词", None)
        assert result.matched is True
        assert "违禁词" in result.detail["matched_keywords"]

    @pytest.mark.asyncio
    async def test_blacklist_no_match(self):
        rule = KeywordRule(rule_id="r1", config={"keywords": ["违禁词"], "mode": "black"})
        result = await rule.evaluate("这是一段正常文字", None)
        assert result.matched is False

    @pytest.mark.asyncio
    async def test_whitelist_overrides(self):
        rule = KeywordRule(rule_id="r2", config={"keywords": ["允许词"], "mode": "white"})
        result = await rule.evaluate("包含允许词的内容", None)
        assert result.matched is True

    @pytest.mark.asyncio
    async def test_multiple_keywords(self):
        rule = KeywordRule(rule_id="r3", config={"keywords": ["A", "B", "C"], "mode": "black"})
        result = await rule.evaluate("A B C 都出现了", None)
        assert result.matched is True
        assert len(result.detail["matched_keywords"]) == 3
