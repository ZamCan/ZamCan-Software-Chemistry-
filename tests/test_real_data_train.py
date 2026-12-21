import hashlib
from pathlib import Path
import tempfile
import unittest
from zcm.real_data_train import run_pilot
try:
    import numpy
    from PIL import Image
except ImportError:
    Image = None

@unittest.skipIf(Image is None,"Optional perception dependencies")
class PilotTrainingTests(unittest.TestCase):
    def make_fixture(self,root,wrong_test=False):
        rows=[]
        for split, labels in (("train",["a","a","b","b"]),("validation",["a","a","b","b",None,None]),("test",["a","a","b","b",None,None])):
            for label in labels:
                n=len(rows)
                rgb={"a":(240,n,10),"b":(10,n,240),None:(n,240,n)}[label]
                if wrong_test and split=="test" and label=="a": rgb=(10,n,240)
                p=root/f"{n}.png"
                Image.new("RGB",(32,32),rgb).save(p)
                rows.append(dict(path=p.name,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),label=label,specimen_id=f"specimen{n}",session_id=f"session{n}",device_id="unseen_fixture" if split=="test" else "fixture",rights_reference="synthetic_fixture",ground_truth_reference="synthetic_fixture",data_kind="real",split=split))
        return rows
    def test_separate_test_and_model_gate(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            result=run_pilot(root,self.make_fixture(root))
            self.assertEqual(result["status"],"experimental_pilot_candidate")
            self.assertIsNotNone(result["model"])
            self.assertEqual(result["test"]["specimens"], {"total": 6, "all_captures_correct": 6})
            self.assertEqual(result["test"]["by_device"]["device_1"]["correct"], 4)
            result=run_pilot(root,self.make_fixture(root,wrong_test=True))
            self.assertEqual(result["status"],"independent_test_failed")
            self.assertIsNone(result["model"])
            self.assertEqual(result["test"]["known_by_class"]["a"]["wrong"],2)
            self.assertEqual(result["test"]["specimens"]["all_captures_correct"], 4)

    def test_bad_validation_never_opens_test(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            rows = self.make_fixture(root)
            rows[4]["label"], rows[6]["label"] = rows[6]["label"], rows[4]["label"]
            result = run_pilot(root, rows, before_test=lambda: self.fail("opened test"))
            self.assertEqual(result["status"], "validation_failed")
            self.assertIsNone(result["test"])

    def test_multiple_devices_and_repeated_views(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            rows = self.make_fixture(root)
            p = root / "repeat.png"
            Image.new("RGB", (32, 32), (240, 22, 10)).save(p)
            rows.append(dict(rows[10], path=p.name, sha256=hashlib.sha256(p.read_bytes()).hexdigest(),
                             device_id="second", session_id="repeat"))
            result = run_pilot(root, rows)["test"]
            self.assertEqual(result["specimens"]["total"], 6)
            self.assertEqual(result["known_by_class"]["a"]["total"], 3)
            self.assertEqual(sorted(x["known"] for x in result["by_device"].values()), [1, 4])

if __name__=="__main__":unittest.main()
