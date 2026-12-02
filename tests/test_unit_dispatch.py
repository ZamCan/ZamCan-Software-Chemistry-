import unittest
from zcm.unit_dispatch import dispatch
class UnitTests(unittest.TestCase):
 def test_molarity(self): self.assertAlmostEqual(dispatch("molarity",{"moles":{"value":10,"unit":"mmol"},"litres":{"value":100,"unit":"mL"}},True)["result"],.1)
 def test_decay(self): self.assertEqual(dispatch("first_order_decay",{"initial":{"value":8,"unit":"1"},"time":{"value":120,"unit":"min"},"half_life":{"value":1,"unit":"h"}},True)["result"],2)
 def test_missing_unit(self): self.assertFalse(dispatch("photon_energy",{"wavelength_m":500},True)["execute"])
 def test_confirmation(self): self.assertFalse(dispatch("dna_sequence",{"sequence":"ACGT"})["execute"])
 def test_wrong_unit(self): self.assertFalse(dispatch("photon_energy",{"wavelength_m":{"value":500,"unit":"kg"}},True)["execute"])
 def test_photon(self): self.assertAlmostEqual(dispatch("photon_energy",{"wavelength_m":{"value":500,"unit":"nm"}},True)["result"]/1e-19,3.972891714,places=7)
