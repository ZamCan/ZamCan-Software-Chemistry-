import unittest
from zcm.split_audit import audit,require_disjoint
class SplitTests(unittest.TestCase):
    def test_disjoint(self): self.assertEqual(require_disjoint(["a","a"],["b"])["test_groups"],1)
    def test_leak(self):
        with self.assertRaises(ValueError): require_disjoint(["a"],["a"])
    def test_empty(self):
        with self.assertRaises(ValueError): audit([],["a"])
