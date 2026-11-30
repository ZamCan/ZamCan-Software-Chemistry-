import unittest
from zcm.hazard_awareness import HazardSignal, assess
class SafetyTests(unittest.TestCase):
    def test_shock(self): self.assertEqual(assess([HazardSignal("exposed_live_conductor","reported",0.5)])["status"],"potential_hazard")
    def test_no_false_assurance(self): self.assertFalse(assess([])["safe_confirmed"])
    def test_ordinary_material(self): self.assertEqual(assess([HazardSignal("nitrate","label",1)])["status"],"undetermined")
    def test_suspicious(self): self.assertIn("Do not touch",assess([HazardSignal("suspicious_object","reported",0.7)])["alerts"][0]["action"])
    def test_invalid(self):
        with self.assertRaises(ValueError): HazardSignal("smoke","sensor",2)
