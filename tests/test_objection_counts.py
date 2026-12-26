import unittest, sys; sys.path.insert(0, "tools")
from objection_counts import classify_note, count_objections, top_category

N = ["The price is too expensive for our budget.",
     "Call me later, next quarter we are busy.",
     "We already use a competitor and my boss needs approval.",
     "Great call, no concerns raised."]

class T(unittest.TestCase):
    def test_classify(self):
        self.assertEqual(classify_note(N[0]), ["price"])
        self.assertEqual(classify_note(N[2]), ["authority", "competitor"])
        self.assertEqual(classify_note(N[3]), [])
    def test_counts(self):
        r = count_objections(N)
        self.assertEqual(r["counts"], {"authority": 1, "competitor": 1, "price": 1, "timing": 1})
        self.assertEqual(r["total_notes"], 4); self.assertEqual(r["notes_with_objections"], 3)
    def test_top_tiebreak_alphabetical(self): self.assertEqual(top_category(N), ("authority", 1))
    def test_top_clear_winner(self): self.assertEqual(top_category(N + ["way too expensive"]), ("price", 2))
    def test_empty(self): self.assertIsNone(top_category([])); self.assertEqual(count_objections([])["counts"], {})

if __name__ == "__main__": unittest.main()
