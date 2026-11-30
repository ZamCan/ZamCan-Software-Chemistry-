import unittest
from zcm.measurement_engines import *
class MeasurementTests(unittest.TestCase):
    def test_stats(self): self.assertEqual(measurement_summary([1,2,3])["sample_sd"],1)
    def test_ohm(self): self.assertEqual(ohms_law(6,3)["current_a"],2)
    def test_optics(self): self.assertAlmostEqual(absorbance(.1),1)
    def test_enzyme(self): self.assertEqual(enzyme_rate(2,10,2),5)
    def test_invalid(self):
        with self.assertRaises(ValueError): absorbance(0)
