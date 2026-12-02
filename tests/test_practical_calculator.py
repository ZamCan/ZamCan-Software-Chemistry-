import unittest
from zcm.practical_calculator import titration,pendulum
class PracticalTests(unittest.TestCase):
 def test_titre(self):
    r=titration([(0,24.5),(1,25.5),(0,27)],[0,1],.1,.1,25,1,1)
    self.assertAlmostEqual(r["analyte_mol_L"],.098)
 def test_discordance(self):
    with self.assertRaises(ValueError): titration([(0,24),(0,27)],[0,1],.1,.1,25,1,1)
 def test_pendulum(self):
    self.assertAlmostEqual(pendulum(1,20,10)["g_m_s2"],9.8696044)
