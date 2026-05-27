"""图片 NSFW 检测规则。

本地开发阶段使用桩实现返回固定低分。
接入真实模型时替换 evaluate 方法即可，接口不变。
"""
from app.services.rule_engine.base import BaseRule, RuleResult


class NSFWRule(BaseRule):
    """检测图片中的色情/裸露内容。"""

    def __init__(self, rule_id: str, config: dict):
        super().__init__(rule_id, "nsfw", config)
        self.threshold = config.get("threshold", 0.7)

    async def evaluate(self, text: str | None, image_path: str | None) -> RuleResult:
        if not image_path:
            return RuleResult(rule_id=self.rule_id, rule_type=self.rule_type, matched=False)

        # TODO: 接入 opennsfw2 或 nudenet 模型
        score = 0.0
        matched = score >= self.threshold
        return RuleResult(
            rule_id=self.rule_id,
            rule_type=self.rule_type,
            matched=matched,
            detail={"score": score, "threshold": self.threshold},
        )
