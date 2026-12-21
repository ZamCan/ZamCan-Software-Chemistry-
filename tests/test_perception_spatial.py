import importlib.util
import unittest
from scm.perception import perceive

HAS_NUMPY=importlib.util.find_spec("numpy") is not None
I=[[1,0,0],[0,1,0],[0,0,1]]


@unittest.skipUnless(HAS_NUMPY,"NumPy optional dependency")
class SpatialTests(unittest.TestCase):
    def views(self,points,centers=(0,120,240)):
        return [{"view_id":str(i),"intrinsics":{"fx":800,"fy":800,"cx":320,"cy":240},
                 "rotation_world_to_camera":I,"translation_mm":[-x,0,0],
                 "pixels":[[800*(a-x)/c+320,800*b/c+240] for a,b,c in points]}
                for i,x in enumerate(centers)]

    def run_measure(self,views,geometry="points",**kw):
        return perceive("multiview_measurement",{"views":views,"geometry":geometry,
            "calibration_id":"synthetic metric rig","geometry_verified":True,**kw},mode="professional")

    def test_three_view_known_length(self):
        r=self.run_measure(self.views([(10,20,800),(40,60,800)]),"length")
        self.assertEqual(r["status"],"multiview_estimate")
        self.assertAlmostEqual(r["length_mm"],50,places=7)
        self.assertAlmostEqual(r["points"][0]["point_world_mm"][2],800,places=7)
        self.assertIsNone(r["uncertainty"])

    def test_sample_bounds(self):
        r=self.run_measure(self.views([(0,0,700),(20,40,720),(40,10,710)]),"sample_bounds")
        for got,expected in zip(r["sample_bounds_mm"]["extent"],[40,40,20]):
            self.assertAlmostEqual(got,expected,places=7)

    def test_reject_no_baseline_or_small_parallax(self):
        for centers in ((0,0),(0,.1)):
            r=self.run_measure(self.views([(0,0,800)],centers))
            self.assertEqual(r["status"],"rejected")

    def test_reject_mismatched_correspondence(self):
        views=self.views([(10,20,800),(40,60,800)])
        views[1]["pixels"][1][1]+=100
        r=self.run_measure(views,"length")
        self.assertEqual(r["status"],"rejected")
        self.assertNotIn("length_mm",r)

    def test_reject_behind_camera(self):
        r=self.run_measure(self.views([(0,0,-800)]))
        self.assertEqual(r["status"],"rejected")

    def test_improper_rotation_rejected(self):
        views=self.views([(10,20,800)])
        views[0]["rotation_world_to_camera"]=[[-1,0,0],[0,1,0],[0,0,1]]
        with self.assertRaises(ValueError):
            self.run_measure(views)

    def test_reject_unverified_pose(self):
        with self.assertRaises(ValueError):
            self.run_measure(self.views([(10,20,800)]),geometry_verified=False)

    def test_unequal_point_counts_rejected(self):
        views=self.views([(10,20,800)])
        views[0]["pixels"].append([10,10])
        with self.assertRaises(ValueError): self.run_measure(views)
