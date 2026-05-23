"""Rule engine: context, base classes, registry, and the concrete evaluators.

Importing this package has the side effect of registering every evaluator (via
``from . import evaluators``), so ``known_rule_types()`` is populated immediately.
"""
from . import evaluators  # noqa: F401  -- registers all rule types on import
from .base import (
    CriterionResult,
    ParamSpec,
    Rule,
    UnknownRuleType,
    build_rule,
    clamp01,
    get_rule_class,
    known_rule_types,
    register,
    registry_info,
)
from .context import ApplicationContext

__all__ = [
    "ApplicationContext",
    "Rule",
    "CriterionResult",
    "ParamSpec",
    "UnknownRuleType",
    "build_rule",
    "get_rule_class",
    "known_rule_types",
    "register",
    "registry_info",
    "clamp01",
]
