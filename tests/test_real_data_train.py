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
            result=run_pilot(root,self.make_fixture(root,wrong_test=True))
            self.assertEqual(result["status"],"independent_test_failed")
            self.assertIsNone(result["model"])
            self.assertEqual(result["test"]["known_by_class"]["a"]["wrong"],2)

if __name__=="__main__":unittest.main()
