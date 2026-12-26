
import unittest,sys; sys.path.insert(0,"tools")
from scorecard import talk_ratio, scorecard
class T(unittest.TestCase):
 def test_ratio(self): self.assertEqual(talk_ratio(300,100),75.0)
 def test_notes(self):
  out=scorecard(300,100,0,2)
  self.assertEqual(len(out["notes"]),3)
if __name__=="__main__": unittest.main()
