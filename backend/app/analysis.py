"""Deterministic, rule-based analysis of a transcript.

This is deliberately simple and honest about what it is: sentence-level
extraction, not a model. Action items are commitment sentences, questions
are interrogative sentences, the summary is the opening sentence.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

_COMMITMENT_MARKERS = ("i will", "we will", "please send", "please confirm", "i'll", "we'll")


@dataclass
class AnalysisResult:
    summary: str
    action_items: list[str]
    questions: list[str]


def _sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.?!])\s+", text.strip())
    return [p.strip() for p in parts if p.strip()]


def analyse(text: str) -> AnalysisResult:
    sentences = _sentences(text)
    action_items = [s for s in sentences if any(m in s.lower() for m in _COMMITMENT_MARKERS)]
    questions = [s for s in sentences if s.endswith("?")]
    summary = sentences[0] if sentences else ""
    return AnalysisResult(summary=summary, action_items=action_items, questions=questions)
