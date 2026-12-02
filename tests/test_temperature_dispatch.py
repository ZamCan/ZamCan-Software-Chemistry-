import unittest
from zcm.runtime import Runtime
class TemperatureDispatchTests(unittest.TestCase):
    def setUp(self):
        self.r=Runtime(":memory:")
    def tearDown(self):
        self.r.close()
    def test_semantics(self):
        for kind,expected in [("absolute",298.15),("interval",25)]:
            self.assertAlmostEqual(self.r.compute("temperature_to_kelvin",{"temperature":{"value":25,"unit":"degC"},"kind":kind},True)["result"],expected)
    def test_confirmation(self):
        p={"temperature":{"value":25,"unit":"degC"},"kind":"absolute"}
        for confirmation in [False,"false",1]:
            self.assertFalse(self.r.compute("temperature_to_kelvin",p,confirmation)["execute"])
    def test_missing_kind(self):
        self.assertEqual(self.r.compute("temperature_to_kelvin",{"temperature":{"value":25,"unit":"degC"}},True)["status"],"clarification_required")
    def test_invalid_absolute(self):
        self.assertFalse(self.r.compute("temperature_to_kelvin",{"temperature":{"value":-1,"unit":"K"},"kind":"absolute"},True)["execute"])
