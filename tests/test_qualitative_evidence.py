import unittest
from zcm.qualitative_recorder import assess
class EvidenceTests(unittest.TestCase):
 def test_disjoint(self):
    r=assess({"appearance":"blue","flame":"yellow"})
    self.assertTrue(r["review_required"])
    self.assertEqual(r["status"],"unconfirmed")
    self.assertEqual(r["unmatched_stages_by_candidate"]["Cu2+"],["flame"])
 def test_agreement(self):
    self.assertFalse(assess({"appearance":"blue","flame":"blue_green"})["review_required"])
 def test_unknown(self):
    self.assertFalse(assess({"appearance":"blue","flame":"uncertain"})["review_required"])
