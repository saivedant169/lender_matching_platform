"""Rule engine foundations: the criterion result, the Rule base class, and the registry.

Extensibility model
-------------------
Every credit check is a subclass of :class:`Rule` decorated with :func:`register`.
A check is therefore added in exactly one place — no edits to the matcher, the API,
or the database schema. Each rule declares ``param_specs`` so the UI can render a
generic editor for it, and produces a :class:`CriterionResult` explaining itself in
plain language ("Minimum FICO is 700 but applicant FICO is 650").
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, ClassVar, Optional

from .context import ApplicationContext


def clamp01(value: float) -> float:
    return max(0.0, min(1.0, value))


@dataclass
class ParamSpec:
    name: str
    type: str  # "number" | "string" | "boolean" | "string[]"
    required: bool = True
    description: str = ""


@dataclass
class CriterionResult:
    """The outcome of evaluating one rule against one application."""

    rule_type: str
    label: str
    passed: bool
    is_hard: bool
    message: str
    required: Optional[str] = None
    actual: Optional[str] = None
    weight: float = 1.0
    # 0..1 "how comfortably" the criterion was met — drives the fit score.
    strength: float = 0.0
    # False when the rule does not apply to this application (excluded from scoring).
    applicable: bool = True


class UnknownRuleType(KeyError):
    """Raised when a rule_type has no registered evaluator."""


class Rule(ABC):
    """Base class for all credit checks."""

    rule_type: ClassVar[str]
    label: ClassVar[str]
    description: ClassVar[str] = ""
    param_specs: ClassVar[list[ParamSpec]] = []

    def __init__(
        self,
        params: Optional[dict[str, Any]] = None,
        *,
        label: Optional[str] = None,
        message_template: Optional[str] = None,
        weight: float = 1.0,
        hard: bool = True,
    ) -> None:
        self.params: dict[str, Any] = params or {}
        self.label_override = label
        self.message_template = message_template
        self.weight = weight
        self.hard = hard

    # -- helpers ---------------------------------------------------------------
    @property
    def display_label(self) -> str:
        return self.label_override or self.label

    def _result(
        self,
        *,
        passed: bool,
        message: str,
        required: Any = None,
        actual: Any = None,
        strength: Optional[float] = None,
        applicable: bool = True,
    ) -> CriterionResult:
        if self.message_template:
            try:
                message = self.message_template.format(
                    required=required, actual=actual, label=self.display_label
                )
            except (KeyError, IndexError, ValueError):
                pass  # fall back to the evaluator's own message
        if strength is None:
            strength = 1.0 if passed else 0.0
        return CriterionResult(
            rule_type=self.rule_type,
            label=self.display_label,
            passed=passed,
            is_hard=self.hard,
            message=message,
            required=None if required is None else str(required),
            actual=None if actual is None else str(actual),
            weight=self.weight,
            strength=clamp01(strength),
            applicable=applicable,
        )

    @abstractmethod
    def evaluate(self, ctx: ApplicationContext) -> CriterionResult:  # pragma: no cover
        ...


# ---- Registry ---------------------------------------------------------------

_REGISTRY: dict[str, type[Rule]] = {}


def register(cls: type[Rule]) -> type[Rule]:
    """Class decorator that registers an evaluator under its ``rule_type``."""
    if not getattr(cls, "rule_type", None):
        raise ValueError(f"{cls.__name__} must define a rule_type")
    if cls.rule_type in _REGISTRY:
        raise ValueError(f"Duplicate rule_type registered: {cls.rule_type}")
    _REGISTRY[cls.rule_type] = cls
    return cls


def get_rule_class(rule_type: str) -> type[Rule]:
    try:
        return _REGISTRY[rule_type]
    except KeyError as exc:
        raise UnknownRuleType(rule_type) from exc


def build_rule(
    rule_type: str,
    params: Optional[dict[str, Any]] = None,
    *,
    label: Optional[str] = None,
    message_template: Optional[str] = None,
    weight: float = 1.0,
    hard: bool = True,
) -> Rule:
    """Instantiate a rule from its persisted definition."""
    return get_rule_class(rule_type)(
        params,
        label=label,
        message_template=message_template,
        weight=weight,
        hard=hard,
    )


def known_rule_types() -> list[str]:
    return sorted(_REGISTRY)


def registry_info() -> list[dict[str, Any]]:
    """Machine-readable catalog of every registered rule type (drives the editor)."""
    info: list[dict[str, Any]] = []
    for rule_type in known_rule_types():
        cls = _REGISTRY[rule_type]
        info.append(
            {
                "rule_type": cls.rule_type,
                "label": cls.label,
                "description": cls.description,
                "params": [
                    {
                        "name": p.name,
                        "type": p.type,
                        "required": p.required,
                        "description": p.description,
                    }
                    for p in cls.param_specs
                ],
            }
        )
    return info
