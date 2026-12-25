import unittest,sys; sys.path.insert(0,"tools")
from metrics import analyze,coach_notes
class T(unittest.TestCase):
 def test_ratio_and_next_step(self):
  m=analyze([("rep","What hurts most?"),("prospect","Billing takes days and nobody owns it at all here"),("rep","I will send over a plan and book Tuesday?")])
  self.assertTrue(m["next_steps_agreed"]); self.assertEqual(m["rep_questions"],2)
 def test_monologue_flagged(self):
  m=analyze([("rep","word "*100),("prospect","ok")])
  self.assertTrue(any("65" in n for n in coach_notes(m)))
if __name__=="__main__": unittest.main()
