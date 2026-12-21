import importlib.util
import math
import unittest
from scm.perception import perceive

HAS_NUMPY=importlib.util.find_spec("numpy") is not None


@unittest.skipUnless(HAS_NUMPY,"optional NumPy not installed")
class PlaneTests(unittest.TestCase):
    @staticmethod
    def pixel(x,y):
        # A known non-affine projection, independent of fitting algorithm.
        d=1+.001*x+.002*y
        return [(3*x+.2*y+80)/d,(.1*x+2.5*y+60)/d]

    def setUp(self):
        self.payload={
            "reference_corners_px":[self.pixel(x,y) for x,y in [(0,0),(100,0),(100,80),(0,80)]],
            "reference_size_mm":[100,80],"check_pixel":self.pixel(43,27),"check_mm":[43,27],
            "geometry_verified":True,"reference_id":"synthetic planar target",
            "points_px":[self.pixel(20,20),self.pixel(50,60)],
            "geometry":"length","max_check_error_mm":.1,
        }

    def measure(self,**updates):
        return perceive("rectified_plane_measurement",{**self.payload,**updates},mode="professional")

    def test_correct_perspective(self):
        r=self.measure()
        self.assertEqual(r["status"],"rectified_plane_estimate")
        self.assertAlmostEqual(r["length_mm"],50,places=8)
        self.assertLess(r["check_error_mm"],1e-8)
        self.assertIsNone(r["uncertainty"])

    def test_held_out_not_fit(self):
        r=self.measure(check_mm=[45,27])
        self.assertEqual(r["status"],"rejected")
        self.assertAlmostEqual(r["check_error_mm"],2)

    def test_no_extrapolation(self):
        with self.assertRaises(ValueError):
            self.measure(points_px=[self.pixel(-1,10),self.pixel(10,10)])

    def test_rectangle(self):
        r=self.measure(geometry="rectangle",points_px=[self.pixel(x,y) for x,y in [(10,10),(40,10),(40,30),(10,30)]])
        self.assertEqual(r["geometry"],"rectangle")
        self.assertAlmostEqual(r["width_mm"],30)
        self.assertAlmostEqual(r["area_mm2"],600)

    def test_circle(self):
        points=[self.pixel(50+15*math.cos(i*math.tau/36),40+15*math.sin(i*math.tau/36)) for i in range(36)]
        r=self.measure(geometry="circle",points_px=points)
        self.assertAlmostEqual(r["diameter_mm"],30,places=8)

    def test_reject_degenerate_or_unverified(self):
        for updates in ({"geometry_verified":False},
                        {"reference_corners_px":[[0,0],[1,0],[2,0],[3,0]]},
                        {"check_pixel":self.payload["reference_corners_px"][0]},
                        {"reference_size_mm":[0,80]}):
            with self.subTest(updates=updates):
                with self.assertRaises(ValueError): self.measure(**updates)

    def test_exam_restriction(self):
        self.assertEqual(perceive("rectified_plane_measurement",self.payload,mode="exam_practice")["status"],"restricted")
