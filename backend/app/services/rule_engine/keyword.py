"""基于 Aho-Corasick 自动机的关键词匹配规则。"""
import ahocorasick

from app.services.rule_engine.base import BaseRule, RuleResult


class KeywordRule(BaseRule):
    """使用 AC 自动机进行 O(n) 多模式关键词匹配。"""

    def __init__(self, rule_id: str, config: dict):
        super().__init__(rule_id, "keyword", config)
        self.mode = config.get("mode", "black")  # "black" 或 "white"
        self._automaton = None
        self._build_automaton()

    def _build_automaton(self):
        """构建 AC 自动机。"""
        self._automaton = ahocorasick.Automaton()
        for kw in self.config.get("keywords", []):
            self._automaton.add_word(kw, kw)
        self._automaton.make_automaton()

    async def evaluate(self, text: str | None, image_path: str | None) -> RuleResult:
        if not text:
            return RuleResult(rule_id=self.rule_id, rule_type=self.rule_type, matched=False)
        matched_keywords = [kw for _, kw in self._automaton.iter(text)]
        matched = len(matched_keywords) > 0
        return RuleResult(
            rule_id=self.rule_id,
            rule_type=self.rule_type,
            matched=matched,
            detail={"matched_keywords": matched_keywords, "mode": self.mode},
        )
