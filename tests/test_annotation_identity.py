import unittest
from zcm.annotation_identity import annotation_key
class IdentityTests(unittest.TestCase):
    def test_stable(self):
        self.assertEqual(annotation_key("P69905","FUNCTION","oxygen transport"),annotation_key("P69905","FUNCTION"," oxygen transport "))
    def test_distinct(self):
        self.assertNotEqual(annotation_key("P69905","FUNCTION","A"),annotation_key("P69905","FUNCTION","B"))
    def test_unicode(self):
        self.assertEqual(annotation_key("X","T","é"),annotation_key("X","T","e\u0301"))
    def test_empty(self):
        with self.assertRaises(ValueError): annotation_key("X","T"," ")
