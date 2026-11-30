import unittest
from zcm.lab_reference import molarity,decay,dna_properties,photon_energy
class ReferenceTests(unittest.TestCase):
    def test_molarity(self): self.assertAlmostEqual(molarity(0.5,0.25),2)
    def test_decay(self): self.assertAlmostEqual(decay(100,20,10),25)
    def test_dna(self): self.assertEqual(dna_properties("AGTC")["reverse_complement"],"GACT")
    def test_photon(self): self.assertAlmostEqual(photon_energy(500e-9)/1e-19,3.972891714297857,places=6)
    def test_invalid(self):
        with self.assertRaises(ValueError): molarity(1,0)
if __name__=="__main__": unittest.main()
