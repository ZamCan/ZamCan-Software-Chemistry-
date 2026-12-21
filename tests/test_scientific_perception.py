import base64
import io
import math
import importlib.util
import unittest

from scm.perception import (
    PlanarScale, length_2d, circle_2d, rectangle_2d, distance_3d,
    ideal_geometry, image_colour, image_outline, acoustic, motion_track,
    object_hypothesis, sensor_summary, perceive, capabilities,
)


def encode_image(draw):
    from PIL import Image, ImageDraw
    im=Image.new("RGB",(120,120),"white")
    draw(ImageDraw.Draw(im))
    buf=io.BytesIO(); im.save(buf,format="PNG")
    return base64.b64encode(buf.getvalue()).decode()


HAS_NUMPY=importlib.util.find_spec("numpy") is not None
HAS_IMAGE=HAS_NUMPY and importlib.util.find_spec("PIL") is not None


class PerceptionTests(unittest.TestCase):
    def setUp(self):
        self.scale=PlanarScale(10,100,.05,.5,True,"reference ruler")
        self.intrinsics=dict(fx=100,fy=100,cx=50,cy=50)

    def test_unscaled(self):
        self.assertEqual(length_2d([0,0],[3,4])["unit"],"px")

    def test_scaled(self):
        r=length_2d([0,0],[60,80],self.scale)
        self.assertAlmostEqual(r["value"],10)
        self.assertAlmostEqual(r["partial_standard_uncertainty"],math.hypot(.1,.05,.05))

    def test_scale_guard(self):
        for args in [(10,100,.1,.5,False,"x"),(10,0,.1,.5,True,"x"),(10,100,-.1,.5,True,"x"),(10,100,.1,.5,True,"")]:
            with self.assertRaises(ValueError): PlanarScale(*args)

    def test_invalid_values(self):
        for v in (float("nan"),float("inf"),True,"3"):
            with self.assertRaises(ValueError): length_2d([0,0],[v,0])

    @unittest.skipUnless(HAS_NUMPY,"optional NumPy not installed")
    def test_circle(self):
        points=[[30+20*math.cos(i*math.tau/36),30+20*math.sin(i*math.tau/36)] for i in range(36)]
        result=circle_2d(points,self.scale)
        self.assertAlmostEqual(result["diameter"]["value"],4)
        self.assertEqual(circle_2d(points[:8])["status"],"rejected")

    def test_rectangle(self):
        r=rectangle_2d([[0,0],[100,0],[100,50],[0,50]],self.scale)
        self.assertAlmostEqual(r["width"]["value"],10)
        self.assertAlmostEqual(r["projected_area"]["value"],50)
        self.assertEqual(rectangle_2d([[0,0],[100,50],[100,0],[0,50]])["status"],"rejected")

    def test_depth(self):
        r=distance_3d([50,50],1000,[60,50],1000,self.intrinsics,
                      registration_verified=True,calibration_id="synthetic fixture")
        self.assertAlmostEqual(r["value"],100)
        self.assertIsNone(r["uncertainty"])
        with self.assertRaises(ValueError):
            distance_3d([0,0],1,[1,1],1,self.intrinsics,registration_verified=False,calibration_id="x")

    def test_geometry(self):
        self.assertAlmostEqual(ideal_geometry("sphere",{"diameter":2})["volume_mm3"],4/3*math.pi)
        self.assertAlmostEqual(ideal_geometry("cylinder",{"diameter":2,"height":3})["volume_mm3"],3*math.pi)
        self.assertEqual(ideal_geometry("cuboid",{"width":2,"height":3,"depth":4})["volume_mm3"],24)
        with self.assertRaises(ValueError): ideal_geometry("cuboid",{"width":2,"height":3})

    @unittest.skipUnless(HAS_IMAGE,"optional image dependencies not installed")
    def test_colour(self):
        img=encode_image(lambda draw:draw.rectangle((10,10,100,100),fill=(0,0,255)))
        r=image_colour(img,[20,20,90,90])
        self.assertEqual(r["appearance"],"blue")
        self.assertEqual(r["status"],"uncalibrated_colour_observation")
        with self.assertRaises(ValueError): image_colour(img,[0,0,121,120])
        with self.assertRaises(ValueError): image_colour("!",[0,0,1,1])

    @unittest.skipUnless(HAS_IMAGE,"optional image dependencies not installed")
    def test_circle_image(self):
        img=encode_image(lambda draw:draw.ellipse((20,20,100,100),fill="black"))
        r=image_outline(img,background_rgb=[255,255,255],scale=self.scale)
        self.assertEqual(r["geometry"]["shape"],"circle_image_outline")
        self.assertAlmostEqual(r["geometry"]["diameter"]["value"],8,delta=.2)

    @unittest.skipUnless(HAS_IMAGE,"optional image dependencies not installed")
    def test_rectangle_image(self):
        img=encode_image(lambda draw:draw.rectangle((20,30,100,90),fill="black"))
        r=image_outline(img,background_rgb=[255,255,255])
        self.assertEqual(r["geometry"]["shape"],"rectangle_image_outline")
        self.assertAlmostEqual(r["geometry"]["width"]["value"],80)

    @unittest.skipUnless(HAS_IMAGE,"optional image dependencies not installed")
    def test_reject_clipped_or_disconnected(self):
        for d in (lambda draw:draw.rectangle((0,0,45,45),fill="black"),
                  lambda draw:(draw.rectangle((10,10,30,30),fill="black"),draw.rectangle((80,80,100,100),fill="black"))):
            self.assertEqual(image_outline(encode_image(d),background_rgb=[255,255,255])["status"],"rejected")

    @unittest.skipUnless(HAS_NUMPY,"optional NumPy not installed")
    def test_acoustic(self):
        rate=8000
        samples=[.5*math.sin(math.tau*440*i/rate) for i in range(rate)]
        r=acoustic(samples,rate)
        self.assertEqual(r["dominant_frequency_hz"],440)
        self.assertEqual(r["resolution_hz"],1)
        self.assertFalse(r["clipping"])
        self.assertEqual(acoustic([0]*256,8000)["status"],"no_signal")

    def test_motion(self):
        rows=[{"t_seconds":0,"pixel":[0,0]},{"t_seconds":2,"pixel":[60,80]}]
        self.assertAlmostEqual(motion_track(rows,scale=self.scale)["intervals"][0]["speed"],5)
        with self.assertRaises(ValueError): motion_track([rows[0],rows[0]])

    def test_sensors(self):
        self.assertEqual(sensor_summary([1,2,3],unit="m/s²")["sample_sd"],1)
        self.assertFalse(capabilities()["capture"]["camera"])

    def test_semantics_and_mode(self):
        r=object_hypothesis("burette",["graduations"])
        self.assertEqual(r["status"],"unverified_hypothesis")
        self.assertIn("stopcock",r["knowledge"]["features"][1])
        self.assertIsNone(object_hypothesis("unknown powder",[])["knowledge"])
        self.assertEqual(perceive("image_colour",{},mode="exam_practice")["status"],"restricted")
        self.assertEqual(perceive("object_hypothesis",{},mode="learning")["status"],"restricted")
        with self.assertRaises(ValueError): perceive("length_2d",{},mode="invalid")

    def test_dispatch(self):
        from dataclasses import asdict
        r=perceive("length_2d",dict(a=[0,0],b=[100,0],scale=asdict(self.scale)),mode="professional")
        self.assertEqual(r["value"],10)


if __name__=="__main__":
    unittest.main()
