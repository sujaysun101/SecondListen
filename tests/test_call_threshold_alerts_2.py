import sys; sys.path.insert(0, "tools")
from call_threshold_alerts_2 import summarise, flag_over, top, group_counts

def test_summarise():
    rows=[{"status":"open","amount":10},{"status":"open","amount":5},{"status":"done","amount":7}]
    out=summarise(rows)
    assert out["count"]==3 and out["total"]==22 and out["by_group"]=={"open":2,"done":1}

def test_flag_and_top():
    rows=[{"amount":3},{"amount":9},{"amount":6}]
    assert [r["amount"] for r in flag_over(rows, threshold=5)]==[9,6]
    assert top(rows, limit=1)[0]["amount"]==9

def test_empty():
    assert summarise([])=={"count":0,"total":0,"by_group":{}}
    assert group_counts(None)=={}
