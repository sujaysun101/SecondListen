"""Follow-up email completeness checker."""
import re

REQUIRED = ("recap", "next_step", "owner", "date", "thanks")

PATTERNS = {
    "recap": r"\b(recap|summary|we discussed|as discussed)\b",
    "next_step": r"\b(next step|next steps|action item|follow[- ]up)\b",
    "owner": r"\b(i will|you will|owner|responsible)\b",
    "date": r"\b(by|on|before)\s+(monday|tuesday|wednesday|thursday|friday|\d{1,2}/\d{1,2}|jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)",
    "thanks": r"\b(thank|thanks|appreciate)\b",
}

def check_email(text):
    low = (text or "").lower()
    found = {k: bool(re.search(p, low)) for k, p in PATTERNS.items()}
    missing = [k for k in REQUIRED if not found[k]]
    score = round(100 * (len(REQUIRED) - len(missing)) / len(REQUIRED))
    return {"found": found, "missing": missing, "score": score,
            "complete": not missing}

def is_sendable(text, min_score=100):
    return check_email(text)["score"] >= min_score
