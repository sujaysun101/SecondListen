import sys, unittest
sys.path.insert(0, "tools")
from question_ratio import Turn, is_question, question_ratio, question_counts, discovery_score

TURNS = [
    Turn("rep", "What slows the team down?"),
    Turn("prospect", "Approvals take days."),
    Turn("rep", "We can help with that."),
    Turn("rep", "Who else feels that delay?"),
    Turn("prospect", "Ops does."),
]

class T(unittest.TestCase):
    def test_ratio(self):
        self.assertEqual(question_ratio(TURNS, "rep"), 0.667)
        self.assertEqual(question_ratio(TURNS, "prospect"), 0.0)
        self.assertEqual(question_ratio(TURNS, "ghost"), 0.0)
    def test_counts(self):
        self.assertEqual(question_counts(TURNS)["rep"], {"turns": 3, "questions": 2})
        self.assertTrue(is_question("Ready?"))
        self.assertFalse(is_question("Ready."))
    def test_score(self):
        self.assertEqual(discovery_score(TURNS), 1.0)

if __name__ == "__main__":
    unittest.main()
