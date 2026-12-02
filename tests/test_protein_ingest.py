import unittest
from zcm.protein_ingest import annotations
class ProteinTests(unittest.TestCase):
 def test_provenance(self):
    a=annotations({"primaryAccession":"P69905","comments":[{"commentType":"FUNCTION","texts":[{"value":"Synthetic fixture","evidences":[{"evidenceCode":"ECO:0000269"}]}]}]},"fixture")[0]
    self.assertEqual(a["status"],"pending_review")
    self.assertEqual(a["evidence"][0]["evidenceCode"],"ECO:0000269")
 def test_missing_evidence(self):
    a=annotations({"primaryAccession":"P69905","comments":[{"texts":[{"value":"Fixture"}]}]},"fixture")[0]
    self.assertEqual(a["evidence"],[])
 def test_release(self):
    with self.assertRaises(ValueError): annotations({},"")
