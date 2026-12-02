import unittest
from zcm.temperature_units import kelvin
class TemperatureTests(unittest.TestCase):
    def test_absolute(self): self.assertAlmostEqual(kelvin(0,"°C","absolute"),273.15)
    def test_interval(self): self.assertEqual(kelvin(-10,"degC","interval"),-10)
    def test_zero(self): self.assertEqual(kelvin(-273.15,"degC","absolute"),0)
    def test_invalid(self):
        for args in [(-1,"K","absolute"),(20,"C","absolute"),(20,"K",None),(float("nan"),"K","interval"),(True,"K","absolute")]:
            with self.assertRaises(ValueError): kelvin(*args)
