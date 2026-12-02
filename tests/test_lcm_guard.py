import unittest
from zcm.lcm_guard import authorize
class GuardTests(unittest.TestCase):
 def test_unknown(self): self.assertFalse(authorize("unknown",{},True)["execute"])
 def test_missing(self): self.assertFalse(authorize("molarity",{"moles":1},True)["execute"])
 def test_confirmation(self): self.assertFalse(authorize("molarity",{"moles":1,"litres":2})["execute"])
 def test_complete(self): self.assertTrue(authorize("molarity",{"moles":1,"litres":2},True)["execute"])
