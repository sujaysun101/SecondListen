import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(__file__),"..","tools"))
from call_metrics import *
def test_talk_ratio_43_57_shape():
    r=analyze([{"speaker":"rep","text":"What hurts?","seconds":43},{"speaker":"prospect","text":"Lots.","seconds":57}])
    assert r["talk_ratio"]==0.43 and r["listen_ratio"]==0.57
def test_objection_detected_and_explored():
    r=analyze([{"speaker":"prospect","text":"That is too expensive for our budget.","seconds":10},
               {"speaker":"rep","text":"What range were you expecting?","seconds":5}])
    assert r["objections"][0]["type"]=="price" and r["objections"][0]["rep_responded_with_question"]
def test_coaching_flags():
    r=analyze([{"speaker":"rep","text":"Let me pitch.","seconds":90},{"speaker":"prospect","text":"Not now, bad timing.","seconds":10}])
    assert "talking_too_much" in r["coaching_flags"] and "few_questions" in r["coaching_flags"]
def test_empty_call():
    assert analyze([])["talk_ratio"]==0.0
