"""Tests for transcript PII redaction helper."""
from tools.redact_transcript import redact_transcript


def test_redacts_email_phone_ssn_and_card():
    raw = (
        "Reach Alex at alex.smith@example.com or (212) 555-0199. "
        "SSN 123-45-6789 and card 4111 1111 1111 1111."
    )
    res = redact_transcript(raw, names=["Alex", "Alex Smith"])
    assert "[EMAIL]" in res["redacted_text"]
    assert "[PHONE]" in res["redacted_text"]
    assert "[SSN]" in res["redacted_text"]
    assert "[CARD]" in res["redacted_text"]
    assert "[NAME]" in res["redacted_text"]
    assert "alex.smith@example.com" not in res["redacted_text"]
    assert "555-0199" not in res["redacted_text"]
    assert "123-45-6789" not in res["redacted_text"]
    assert res["counts"]["email"] == 1
    assert res["counts"]["phone"] == 1
    assert res["counts"]["ssn"] == 1
    assert res["counts"]["card"] == 1
    assert res["counts"]["name"] == 1
    assert res["total_redactions"] == 5


def test_redacts_amounts_only_when_requested():
    raw = "Budget is $12,500 per quarter."
    default_res = redact_transcript(raw)
    assert "$12,500" in default_res["redacted_text"]
    assert default_res["counts"]["amount"] == 0

    strict_res = redact_transcript(raw, redact_amounts=True)
    assert "[AMOUNT]" in strict_res["redacted_text"]
    assert strict_res["counts"]["amount"] == 1


def test_empty_transcript_and_case_insensitive_names():
    empty = redact_transcript("")
    assert empty["redacted_text"] == ""
    assert empty["total_redactions"] == 0

    res = redact_transcript("Rep: JORDAN called jordan.", names=["Jordan"])
    assert res["redacted_text"] == "Rep: [NAME] called [NAME]."
    assert res["counts"]["name"] == 2
