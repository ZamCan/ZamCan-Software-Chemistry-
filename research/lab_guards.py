"""Standalone reference guards; calculated values are not observations."""
import math

def burette_delivery(initial_ml, final_ml, capacity_ml):
    if not all(math.isfinite(x) for x in (initial_ml, final_ml, capacity_ml)):
        raise ValueError('finite readings required')
    if not 0 <= initial_ml <= final_ml <= capacity_ml or capacity_ml <= 0:
        raise ValueError('readings must be ordered within positive capacity; no refill assumed')
    return final_ml - initial_ml

def pendulum_period(length_m, gravity_m_s2, amplitude_deg):
    if not all(math.isfinite(x) for x in (length_m, gravity_m_s2, amplitude_deg)):
        raise ValueError('finite inputs required')
    if length_m <= 0 or gravity_m_s2 <= 0 or not 0 <= amplitude_deg <= 10:
        raise ValueError('positive length/gravity and amplitude 0–10 degrees required')
    return 2 * math.pi * math.sqrt(length_m / gravity_m_s2)

if __name__ == '__main__':
    import unittest
    class Guards(unittest.TestCase):
        def test_delivery(self): self.assertAlmostEqual(burette_delivery(1.2, 24.8, 50),23.6)
        def test_capacity(self):
            for args in [(0,51,50),(20,10,50),(-1,10,50),(0,0,0),(0,float('nan'),50)]:
                with self.assertRaises(ValueError): burette_delivery(*args)
        def test_period(self): self.assertAlmostEqual(pendulum_period(1,9.81,5),2.00606668)
        def test_assumptions(self):
            for args in [(1,9.81,11),(0,9.81,5),(1,0,5),(1,9.81,-1),(float('inf'),9.81,5)]:
                with self.assertRaises(ValueError): pendulum_period(*args)
    unittest.main()
