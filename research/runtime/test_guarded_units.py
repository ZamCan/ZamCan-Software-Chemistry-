import unittest
from guarded_units import delivery, period
class Tests(unittest.TestCase):
    def test_mixed_volume(self): self.assertAlmostEqual(delivery((1200,'uL'),(.0248,'L'),(50,'mL'))['value'],23.6)
    def test_capacity(self):
        with self.assertRaises(ValueError): delivery((0,'mL'),(.051,'L'),(50,'mL'))
    def test_ambiguous(self):
        for unit in ('', 'ml', 'm', None):
            with self.assertRaises(ValueError): delivery((0,unit),(1,'mL'),(50,'mL'))
    def test_mixed_length(self): self.assertAlmostEqual(period((100,'cm'),(981,'cm/s^2'),(5,'deg'))['value'],2.00606668)
    def test_amplitude(self):
        with self.assertRaises(ValueError): period((1,'m'),(9.81,'m/s^2'),(11,'deg'))
    def test_boolean(self):
        with self.assertRaises(ValueError): delivery((True,'mL'),(2,'mL'),(50,'mL'))
    def test_prediction_label(self): self.assertIn('not observation',period((1,'m'),(9.81,'m/s^2'),(5,'deg'))['kind'])
if __name__=='__main__': unittest.main()
