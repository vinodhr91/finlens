"""SEBI-aligned guardrails: a banned-vocabulary scan and a forbidden-field scan.

Used three ways:
  1. At runtime, every audit response is scanned before it leaves the API
     (fail closed: a hit blocks the response).
  2. In tests and the eval suite.
  3. In CI over the frontend source (frontend/scripts/copy-lint.mjs mirrors this list).
"""
from __future__ import annotations

import re
from typing import Any, Iterable

# Evaluative, advisory or rating vocabulary that FinLens must never generate.
BANNED_TERMS: tuple[str, ...] = (
    "buy", "sell", "hold", "strong", "weak", "pass", "passes", "fail", "fails", "failed",
    "meets", "threshold", "watch item", "undervalued", "overvalued", "attractive",
    "cheap", "expensive", "bargain", "recommend", "recommended", "recommendation",
    "target price", "price target", "rating", "score", "grade", "verdict",
    "outperform", "underperform", "bullish", "bearish", "red flag", "green flag",
    "healthy", "unhealthy", "good", "bad", "excellent", "poor", "risky", "safe bet",
    "must own", "top pick", "multibagger",
)
FORBIDDEN_KEYS: tuple[str, ...] = (
    "score", "rating", "grade", "status", "verdict", "signal", "recommendation", "advice",
)
# Fields allowed to contain banned words because they are fixed, reviewed copy.
EXEMPT_KEYS: frozenset[str] = frozenset({"disclaimer"})

_PATTERN = re.compile(r"\b(" + "|".join(re.escape(t) for t in BANNED_TERMS) + r")\b", re.IGNORECASE)


def find_banned_terms(text: str) -> list[str]:
    return [m.group(0) for m in _PATTERN.finditer(text or "")]


def scan_payload(payload: Any, path: str = "$") -> list[str]:
    """Return a list of violations ("<json path>: <problem>") in a JSON-like payload."""
    violations: list[str] = []
    if isinstance(payload, dict):
        for key, value in payload.items():
            if key.lower() in FORBIDDEN_KEYS:
                violations.append(f"{path}.{key}: forbidden field name")
            if key in EXEMPT_KEYS:
                continue
            violations.extend(scan_payload(value, f"{path}.{key}"))
    elif isinstance(payload, (list, tuple)):
        for i, item in enumerate(payload):
            violations.extend(scan_payload(item, f"{path}[{i}]"))
    elif isinstance(payload, str):
        for term in find_banned_terms(payload):
            violations.append(f"{path}: banned term '{term}'")
    return violations


def scan_texts(texts: Iterable[tuple[str, str]]) -> list[str]:
    out = []
    for where, text in texts:
        out.extend(f"{where}: banned term '{t}'" for t in find_banned_terms(text))
    return out


class ComplianceViolation(RuntimeError):
    def __init__(self, violations: list[str]):
        super().__init__("; ".join(violations[:5]))
        self.violations = violations
