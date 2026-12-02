import unittest
from zcm.runtime import Runtime
class RuntimeTests(unittest.TestCase):
 def test_compute(self):
    r=Runtime(":memory:")
    try:
        self.assertAlmostEqual(r.compute("molarity",{"moles":{"value":10,"unit":"mmol"},"litres":{"value":100,"unit":"mL"}},True)["result"],.1)
        self.assertEqual(r.recall("unknown")["facts"],[])
    finally: r.close()
