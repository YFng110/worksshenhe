"""NLP 语义分析规则。

本地开发阶段返回固定低分。
接入 HuggingFace 模型后替换 score 计算逻辑。
"""
from app.services.rule_engine.base import BaseRule, RuleResult


class NLPRule(BaseRule):
    """检测歧视、辱骂、诱导等语义层面问题。"""

    def __init__(self, rule_id: str, config: dict):
        super().__init__(rule_id, "nlp_semantic", config)
        self.threshold = config.get("threshold", 0.8)

    async def evaluate(self, text: str | None, image_path: str | None) -> RuleResult:
        if not text:
            return RuleResult(rule_id=self.rule_id, rule_type=self.rule_type, matched=False)

        # TODO: 接入 HuggingFace 文本分类模型
        score = 0.0
        matched = score >= self.threshold
        return RuleResult(
            rule_id=self.rule_id,
            rule_type=self.rule_type,
            matched=matched,
            detail={"score": score, "threshold": self.threshold},
        )
