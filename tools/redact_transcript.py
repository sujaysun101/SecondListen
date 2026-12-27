"""Redact names, emails, phone numbers, and ID numbers from call transcripts before sharing."""
import re

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
SSN_RE = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")
CARD_RE = re.compile(r"\b(?:\d[ -]*?){13,16}\b")
PHONE_RE = re.compile(r"(?<!\w)(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]\d{3}[-.\s]\d{4}(?!\w)")


def redact_transcript(text, names=None, redact_amounts=False):
    """Return redacted transcript text and redaction counts by category.

    Args:
        text: Raw transcript string.
        names: Optional iterable of person/company names to redact (case-insensitive).
        redact_amounts: When True, also redact dollar amounts like $12,500.
    """
    out = text or ""
    counts = {
        "email": 0,
        "ssn": 0,
        "card": 0,
        "phone": 0,
        "name": 0,
        "amount": 0,
    }

    def _sub(pattern, label, replacement, current):
        matches = list(pattern.finditer(current))
        counts[label] += len(matches)
        return pattern.sub(replacement, current)

    out = _sub(EMAIL_RE, "email", "[EMAIL]", out)
    out = _sub(SSN_RE, "ssn", "[SSN]", out)
    out = _sub(CARD_RE, "card", "[CARD]", out)
    out = _sub(PHONE_RE, "phone", "[PHONE]", out)

    if redact_amounts:
        amount_re = re.compile(r"\$\d{1,3}(?:,\d{3})*(?:\.\d{2})?|\$\d+(?:\.\d{2})?")
        out = _sub(amount_re, "amount", "[AMOUNT]", out)

    if names:
        cleaned = sorted(
            {str(n).strip() for n in names if str(n).strip()},
            key=len,
            reverse=True,
        )
        for name in cleaned:
            name_re = re.compile(rf"(?<!\w){re.escape(name)}(?!\w)", re.IGNORECASE)
            out = _sub(name_re, "name", "[NAME]", out)

    return {
        "redacted_text": out,
        "counts": counts,
        "total_redactions": sum(counts.values()),
    }
