import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
from zcm import pilot_collection as pc
from zcm import calibration_session as cs
try:
    import numpy
    from PIL import Image
except ImportError:
    Image=None


@unittest.skipIf(Image is None,"Optional perception dependencies")
class CollectionTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base=Path(self.temp.name)
        self.root=self.base/"private"
        self.assertEqual(pc.init(self.root,["red","blue"],["dev"],["heldout"])["minimum_records"],16)
    def record(self,n,label,split,**overrides):
        rgb={"red":(240,n,10),"blue":(10,n,240),None:(n,240,n)}[label]
        source=self.base/f"source{n}.png"
        # All images in this test are clearly synthetic fixtures. No real-data
        # claim is made; the explicit operator flag tests the intake interface.
        Image.new("RGB",(32,32),rgb).save(source)
        params=dict(label=label,split=split,specimen_id=f"specimen{n}",session_id=f"session{n}",
                    device_id="heldout" if split=="test" else "dev",rights_reference="fixture",
                    ground_truth_reference="fixture",authorized=True)
        params.update(overrides)
        return pc.add(self.root,source,**params)
    def populate(self):
        n=0
        for split,labels in (("train",["red","red","blue","blue"]),("validation",["red","red","blue","blue",None,None]),("test",["red","red","blue","blue",None,None])):
            for label in labels:
                self.record(n,label,split)
                n+=1
        return n

    def test_frozen_training_and_tamper(self):
        n = self.populate()
        self.assertEqual(pc.freeze(self.root)["status"],"pilot_frozen")
        self.assertEqual(pc.train(self.root,authorized=True)["status"],"experimental_pilot_candidate")
        with self.assertRaisesRegex(ValueError,"frozen"):
            self.record(n,"red","train")
        plan=pc.read_json(self.root/"plan.json")
        plan["max_distance"]=.2
        pc.atomic_json(self.root/"plan.json",plan)
        with self.assertRaisesRegex(ValueError,"mismatch"):
            pc.train(self.root,authorized=True)
    def test_final_evaluation_is_replayed_and_integrity_checked(self):
        self.populate()
        pc.freeze(self.root)
        report = pc.train(self.root, authorized=True)
        self.assertEqual(report["evaluation_source"], "first_evaluation")
        with patch.object(pc, "run_pilot", side_effect=AssertionError("retested")):
            replay = pc.train(self.root, authorized=True)
        self.assertEqual(replay["evaluation_source"], "saved_report")
        self.assertEqual(replay["test"], report["test"])
        with self.assertRaises(PermissionError):
            pc.train(self.root, authorized=False)
        path = self.root / "evaluation.json"
        receipt = pc.read_json(path)
        receipt["report"]["test"]["unknown"]["accepted"] = 100
        pc.atomic_json(path, receipt)
        with self.assertRaisesRegex(ValueError, "report changed"):
            pc.train(self.root, authorized=True)

    def test_interruption_during_test_cannot_silently_reopen_holdout(self):
        self.populate()
        pc.freeze(self.root)
        with patch("zcm.real_data_train.recognize_image", side_effect=RuntimeError("interrupted")):
            with self.assertRaisesRegex(RuntimeError, "interrupted"):
                pc.train(self.root, authorized=True)
        with self.assertRaisesRegex(ValueError, "Interrupted final evaluation"):
            pc.train(self.root, authorized=True)

    def test_plan_verified_before_freezing(self):
        self.populate()
        path = self.root / "index.json"
        index = pc.read_json(path)
        index["records"][-1]["manifest"]["device_id"] = "unplanned"
        pc.atomic_json(path, index)
        with self.assertRaisesRegex(ValueError, "not assigned"):
            pc.freeze(self.root)
        self.assertFalse((self.root / "frozen.json").exists())

    def test_device_and_specimen_aliases(self):
        with self.assertRaisesRegex(ValueError, "distinct"):
            pc.init(self.base / "alias", ["red","blue"], ["camera"], ["ＣＡＭＥＲＡ"])
        self.record(0, "red", "train")
        with self.assertRaisesRegex(ValueError, "another split"):
            self.record(1, "red", "validation", specimen_id="SPECIMEN0")

    def test_authorization_and_group_isolation(self):
        with self.assertRaises(PermissionError):
            self.record(0,"red","train",authorized=False)
        self.record(0,"red","train")
        with self.assertRaisesRegex(ValueError,"another split"):
            self.record(1,"red","validation",specimen_id="specimen0")
        with self.assertRaisesRegex(ValueError,"not assigned"):
            self.record(1,"red","test",device_id="dev")
        with self.assertRaisesRegex(ValueError,"Duplicate"):
            self.record(0,"red","train",specimen_id="other")
        with self.assertRaises(ValueError):
            pc.freeze(self.root)
    def test_metadata_removed_and_resize(self):
        source=self.base/"photo.jpg"
        image=Image.new("RGB",(2000,1000),(10,20,30))
        exif=image.getexif()
        exif[305]="fixture metadata"
        image.save(source,exif=exif)
        result=pc.add(self.root,source,label="blue",split="train",specimen_id="a",session_id="b",device_id="dev",rights_reference="fixture",ground_truth_reference="fixture",authorized=True)
        with Image.open(self.root/result["manifest_path"]) as output:
            self.assertEqual(output.size,(1280,640))
            self.assertEqual(len(output.getexif()),0)


class CalibrationSessionTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)/"calibration"
        self.protocol={"device_id":"fixture","operation":"diameter","unit":"mm","max_abs_error":.5,"max_repeatability_sd":.2,"max_rejection_fraction":.2}
        cs.init(self.root,self.protocol)
    def row(self,n,ref,observed,**overrides):
        params=dict(trial_id=str(n),reference_id=str(ref),reference=ref,
                    reference_uncertainty=.05,observed=observed,condition="synthetic test",
                    rejection_reason=None if observed is not None else "fixture rejection",confirm_measured=True)
        params.update(overrides)
        return cs.add(self.root,**params)
    def test_trial_and_finalized_session(self):
        for n,ref in enumerate([10]*3+[20]*3+[30]*3):
            self.row(n,ref,ref+.1)
        self.row(9,10,None)
        result=cs.finalize(self.root)
        self.assertEqual(result["status"],"passes_declared_protocol")
        self.assertEqual(result["rejected"],1)
        with self.assertRaisesRegex(ValueError,"finalized"):
            self.row(10,10,10)
    def test_reject_invalid_duplicate_changed_protocol(self):
        with self.assertRaises(PermissionError):
            self.row(0,10,10,confirm_measured=False)
        self.row(0,10,10)
        with self.assertRaisesRegex(ValueError,"Duplicate"):
            self.row(0,10,10)
        with self.assertRaisesRegex(ValueError,"reused"):
            self.row(1,20,20,reference_id="10")
        with self.assertRaises(ValueError):
            cs.finalize(self.root)
        self.protocol["max_abs_error"]=.9
        pc.atomic_json(self.root/"protocol.json",self.protocol)
        with self.assertRaisesRegex(ValueError,"changed"):
            self.row(1,10,10)


if __name__=="__main__":
    unittest.main()
