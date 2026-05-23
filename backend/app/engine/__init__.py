"""Matching engine: per-lender evaluation, program selection, and fit scoring."""
from . import scoring
from .matcher import (
    LenderMatch,
    ProgramEvaluation,
    evaluate_program,
    match_all,
    match_lender,
)

__all__ = [
    "LenderMatch",
    "ProgramEvaluation",
    "evaluate_program",
    "match_lender",
    "match_all",
    "scoring",
]
