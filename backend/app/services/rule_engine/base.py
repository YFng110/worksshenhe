"""规则引擎抽象基类。"""
from dataclasses import dataclass, field
from abc import ABC, abstractmethod
from typing import Any


@dataclass
class RuleResult:
    """单条规则的求值结果。"""
    rule_id: str
    rule_type: str
    matched: bool
    detail: dict[str, Any] = field(default_factory=dict)


class BaseRule(ABC):
    """所有规则的抽象基类。"""

    def __init__(self, rule_id: str, rule_type: str, config: dict):
        self.rule_id = rule_id
        self.rule_type = rule_type
        self.config = config

    @abstractmethod
    async def evaluate(self, text: str | None, image_path: str | None) -> RuleResult:
        """对输入内容求值，返回 RuleResult。"""
        ...
