"""图片 OCR 文本提取规则。

本地开发阶段返回空文本。
接入 PaddleOCR / EasyOCR 后替换 ocr_text 获取逻辑。
"""
from app.services.rule_engine.base import BaseRule, RuleResult


class OCRRule(BaseRule):
    """从图片中提取文本，返回提取的文本内容（不单独判定，供组合规则使用）。"""

    def __init__(self, rule_id: str, config: dict):
        super().__init__(rule_id, "ocr", config)

    async def evaluate(self, text: str | None, image_path: str | None) -> RuleResult:
        if not image_path:
            return RuleResult(rule_id=self.rule_id, rule_type=self.rule_type, matched=False)

        # TODO: 接入 PaddleOCR / EasyOCR
        ocr_text = ""
        return RuleResult(
            rule_id=self.rule_id,
            rule_type=self.rule_type,
            matched=bool(ocr_text.strip()),
            detail={"ocr_text": ocr_text},
        )
