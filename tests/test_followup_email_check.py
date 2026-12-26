import sys; sys.path.insert(0, "tools")
from followup_email_check import check_email, is_sendable

FULL = ("Thanks for the call. Recap: we discussed pricing. Next step: I will send the "
        "deck by Friday. Appreciate your time.")

def test_complete_email():
    out = check_email(FULL)
    assert out["complete"] is True and out["score"] == 100 and out["missing"] == []
    assert is_sendable(FULL) is True

def test_missing_pieces():
    out = check_email("Hello, good chat.")
    assert out["complete"] is False
    assert set(out["missing"]) == {"recap", "next_step", "owner", "date", "thanks"}
    assert out["score"] == 0

def test_partial_score():
    out = check_email("Thanks for your time.")
    assert out["score"] == 20 and out["missing"] == ["recap", "next_step", "owner", "date"]
