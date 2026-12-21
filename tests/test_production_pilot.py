import hashlib
import tempfile
import unittest
from pathlib import Path
from scm.practical_recording import catalog, record_practical
from zcm.calibration_acceptance import evaluate
from zcm.real_data_preflight import preflight

try:
    from PIL import Image
except ImportError:
    Image = None

class RecordingTests(unittest.TestCase):
    def test_no_answer(self):
        for mode in ("learning", "professional", "exam_practice"):
            out=record_practical("salt",[{"sample":"A","observed_change":"blue"}],mode=mode)
            self.assertEqual(out["rows"][0]["student_inference"],"")
            self.assertEqual(out["status"],"student_record_only")
    def test_no_injected_fields(self):
        with self.assertRaises(ValueError):
            record_practical("salt",[{"answer":"Cu"}],mode="exam_practice")
    def test_catalog(self):
        self.assertEqual(len(catalog()),15)
        self.assertTrue(all(x["source_ids"] for x in catalog()))

class CalibrationTests(unittest.TestCase):
    def setUp(self):
        self.protocol={"device_id":"test","operation":"diameter","unit":"mm","max_abs_error":.5,"max_repeatability_sd":.2,"max_rejection_fraction":.2}
        self.rows=[{"trial_id":str(i),"reference_id":str(n),"reference":n,"reference_uncertainty":.05,"observed":n+.1} for i,n in enumerate([10]*3+[20]*3+[30]*3)]
    def test_pass_and_fail(self):
        self.assertEqual(evaluate(self.protocol,self.rows)["status"],"passes_declared_protocol")
        self.rows[0]["observed"]=10.48
        self.assertEqual(evaluate(self.protocol,self.rows)["status"],"fails_declared_protocol")
    def test_invalid_and_rejection(self):
        self.rows[0]["observed"]=None
        with self.assertRaises(ValueError): evaluate(self.protocol,self.rows)
    def test_units(self):
        self.protocol["unit"]="cm"
        with self.assertRaises(ValueError): evaluate(self.protocol,self.rows)

@unittest.skipIf(Image is None,"Pillow optional")
class IntakeTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.records=[]
        for split, labels in (("train",["a","a","b","b"]),("validation",["a","a","b","b",None,None]),("test",["a","a","b","b",None,None])):
            for label in labels:
                n=len(self.records)
                p=self.root/f"{n}.png"
                Image.new("RGB",(3,3),(n,40,90)).save(p)
                # Synthetic test fixture deliberately exercises declared-real intake fields.
                self.records.append(dict(path=p.name,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),label=label,specimen_id=f"g{n}",session_id=f"s{n}",device_id="heldout" if split=="test" else "dev",rights_reference="fixture",ground_truth_reference="fixture",data_kind="real",split=split))
    def test_pilot_gate(self):
        self.assertEqual(preflight(self.root,self.records)["images"],16)
    def test_single_frame_jpeg(self):
        p=self.root/"camera.jpg"
        Image.new("RGB",(16,16),(220,30,90)).save(p)
        self.records[0].update(path=p.name,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
        self.assertEqual(preflight(self.root,self.records)["images"],16)
    def test_leakage(self):
        self.records[-1]["session_id"]=self.records[0]["session_id"]
        with self.assertRaisesRegex(ValueError,"leakage"): preflight(self.root,self.records)
    def test_hash(self):
        self.records[0]["sha256"]="a"*64
        with self.assertRaisesRegex(ValueError,"digest"): preflight(self.root,self.records)
    def test_declared_synthetic_rejected(self):
        self.records[0]["data_kind"]="synthetic"
        with self.assertRaisesRegex(ValueError,"real data"): preflight(self.root,self.records)
    def test_held_out_device_required(self):
        for row in self.records: row["device_id"]="dev"
        with self.assertRaisesRegex(ValueError,"held-out"): preflight(self.root,self.records)
    def test_mixed_test_devices_rejected(self):
        for device in ("dev", " DEv ", "Ｄｅｖ"):
            self.records[-1]["device_id"] = device
            with self.subTest(device=device), self.assertRaisesRegex(ValueError, "held-out"):
                preflight(self.root, self.records)

    def test_group_alias_does_not_inflate_sample_size(self):
        self.records[1]["specimen_id"] = "Ｇ0 "
        with self.assertRaisesRegex(ValueError, "independent specimens"):
            preflight(self.root, self.records)

    def test_session_leakage_and_invisible_ids(self):
        self.records[0]["session_id"] = "Q  A"
        self.records[7]["session_id"] = "q a"
        with self.assertRaisesRegex(ValueError, "leakage"):
            preflight(self.root, self.records)
        self.records[7]["session_id"] = "q\u200ba"
        with self.assertRaisesRegex(ValueError, "session_id"):
            preflight(self.root, self.records)

    def test_escape(self):
        self.records[0]["path"]="../secret.png"
        with self.assertRaisesRegex(ValueError,"contained"): preflight(self.root,self.records)

if __name__=="__main__":
    unittest.main()
