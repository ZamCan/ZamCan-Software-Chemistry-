"""Local, authorized real-photo intake and frozen appearance-model pilot.

This does not certify rights, ground truth or camera provenance; the operator
must supply genuine independent records. Never upload capture files.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import hashlib
import io
import json
import math
import os
from pathlib import Path
import tempfile

from zcm.real_data_preflight import preflight, SPLITS, group_key
from zcm.real_data_train import run_pilot, MAX_PILOT_RECORDS, MAX_TOTAL_BYTES

MAX_SOURCE_BYTES = 40_000_000
MAX_SOURCE_PIXELS = 32_000_000
MAX_EDGE = 1280


def encode(value):
    return json.dumps(value, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False).encode("utf-8")


def fingerprint(value):
    return hashlib.sha256(encode(value)).hexdigest()


def read_json(path):
    with Path(path).open("rb") as f:
        raw = f.read(8_000_001)
    if len(raw) > 8_000_000:
        raise ValueError("JSON exceeds pilot budget")
    return json.loads(raw)


def atomic_json(path, value):
    path = Path(path)
    fd, tmp = tempfile.mkstemp(prefix=".zcm-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(encode(value))
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


@contextmanager
def lock(root):
    path = root / ".collection.lock"
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(fd)
    try:
        yield
    finally:
        path.unlink()


def token(value, name):
    if not isinstance(value,str) or not value.strip() or len(value)>128 or any(ord(c)<32 for c in value):
        raise ValueError(f"Invalid {name}")
    return value.strip()


def _device_groups(dev, holdout):
    groups = [{group_key(x, "device_id") for x in bucket} for bucket in (dev, holdout)]
    if (not all(groups) or groups[0] & groups[1] or
            len(groups[0]) != len(dev) or len(groups[1]) != len(holdout)):
        raise ValueError("Require distinct development and test devices")
    return groups


def _check_plan(plan, manifest):
    dev, test = _device_groups(plan["development_devices"], plan["test_devices"])
    labels = set()
    for row in manifest:
        allowed = test if row["split"] == "test" else dev
        if group_key(row["device_id"], "device_id") not in allowed:
            raise ValueError("Device not assigned to this split in collection plan")
        if row["label"] is not None:
            labels.add(row["label"])
    if sorted(labels) != plan["labels"]:
        raise ValueError("Dataset does not cover every planned class")


def init(root, labels, development_devices, test_devices, *, max_distance=.12, min_margin=.04):
    root = Path(root)
    known = sorted({token(x,"label").casefold() for x in labels})
    dev = sorted({token(x,"development device") for x in development_devices})
    holdout = sorted({token(x,"test device") for x in test_devices})
    _device_groups(dev, holdout)
    if not 2 <= len(known) <= 16:
        raise ValueError("Require 2–16 labels, distinct development and test devices")
    if not all(type(v) in (int,float) and math.isfinite(v) and 0.001<=v<=1 for v in (max_distance,min_margin)):
        raise ValueError("Pilot thresholds must be within [0.001, 1]")
    plan = {"schema":"zcm.collection.v1","labels":known,"development_devices":dev,
            "test_devices":holdout,"max_distance":max_distance,"min_margin":min_margin}
    root.mkdir(mode=0o700,parents=False,exist_ok=False)
    (root/"images").mkdir(mode=0o700)
    atomic_json(root/"plan.json",plan)
    atomic_json(root/"index.json",{"plan_sha256":fingerprint(plan),"records":[]})
    return {"status":"collection_initialized","minimum_records":6*len(known)+4,
            "minimum_only":True,"known_labels":known,"root":str(root)}


def load(root):
    root = Path(root).resolve(strict=True)
    plan=read_json(root/"plan.json")
    index=read_json(root/"index.json")
    if plan.get("schema")!="zcm.collection.v1" or index.get("plan_sha256")!=fingerprint(plan) or not isinstance(index.get("records"),list):
        raise ValueError("Collection plan/index mismatch")
    return root,plan,index


def add(root, source, *, label, split, specimen_id, session_id, device_id,
        rights_reference, ground_truth_reference, authorized):
    if authorized is not True:
        raise PermissionError("Explicit confirmation of genuine authorized capture is required")
    root,plan,_=load(root)
    with lock(root):
        root,plan,index=load(root)
        if (root/"frozen.json").exists():
            raise ValueError("Collection frozen; start a new experiment rather than modifying holdout")
        records=index["records"]
        if len(records)>=MAX_PILOT_RECORDS:
            raise ValueError("Pilot record limit reached")
        if split not in SPLITS:
            raise ValueError("Unknown split")
        label=None if label is None else token(label,"label").casefold()
        if (label is None and split=="train") or (label is not None and label not in plan["labels"]):
            raise ValueError("Unknown targets must be held out; known label must be in plan")
        specimen_id=token(specimen_id,"specimen ID")
        session_id=token(session_id,"session ID")
        device_id=token(device_id,"device ID")
        rights_reference=token(rights_reference,"rights reference")
        ground_truth_reference=token(ground_truth_reference,"ground-truth reference")
        allowed=plan["test_devices"] if split=="test" else plan["development_devices"]
        if device_id not in allowed:
            raise ValueError("Device not assigned to this split")
        group = group_key(specimen_id, "specimen_id")
        session = group_key(session_id, "session_id")
        for entry in records:
            row=entry["manifest"]
            same_specimen = group_key(row["specimen_id"], "specimen_id") == group
            same_session = group_key(row["session_id"], "session_id") == session
            if (same_specimen or same_session) and row["split"]!=split:
                raise ValueError("Specimen/session belongs to another split")
            if same_specimen and row["label"]!=label:
                raise ValueError("Specimen label conflict")
        # Preserve digest of original, but only write a sanitized training derivative.
        from PIL import Image, ImageOps
        with Path(source).open("rb") as f:
            original=f.read(MAX_SOURCE_BYTES+1)
        if not original or len(original)>MAX_SOURCE_BYTES:
            raise ValueError("Empty or oversized original")
        original_digest=hashlib.sha256(original).hexdigest()
        if any(e["original_sha256"]==original_digest for e in records):
            raise ValueError("Duplicate original")
        with Image.open(io.BytesIO(original)) as raw:
            if raw.format not in {"PNG","JPEG"} or getattr(raw,"n_frames",1)!=1 or raw.width*raw.height>MAX_SOURCE_PIXELS:
                raise ValueError("Expected bounded single-frame PNG/JPEG")
            normalized=ImageOps.exif_transpose(raw).convert("RGB")
            normalized.thumbnail((MAX_EDGE,MAX_EDGE), Image.Resampling.LANCZOS)
            # Create a metadata-free pixel image, including no EXIF/GPS.
            clean=Image.new("RGB",normalized.size)
            clean.paste(normalized)
            buf=io.BytesIO()
            clean.save(buf,format="PNG")
        output=buf.getvalue()
        digest=hashlib.sha256(output).hexdigest()
        if any(e["manifest"]["sha256"]==digest for e in records):
            raise ValueError("Duplicate normalized appearance")
        if sum(e["size_bytes"] for e in records)+len(output)>MAX_TOTAL_BYTES:
            raise ValueError("Pilot byte budget exceeded")
        relative=f"images/{digest}.png"
        target=root/relative
        row={"path":relative,"sha256":digest,"label":label,"specimen_id":specimen_id,
             "session_id":session_id,"device_id":device_id,"rights_reference":rights_reference,
             "ground_truth_reference":ground_truth_reference,"data_kind":"real","split":split}
        with target.open("xb") as f:
            f.write(output)
        try:
            records.append({"manifest":row,"original_sha256":original_digest,"size_bytes":len(output),
                            "transform":"EXIF-oriented, RGB, longest edge <=1280, EXIF removed, PNG"})
            atomic_json(root/"index.json",index)
        except BaseException:
            target.unlink(missing_ok=True)
            raise
        return {"status":"image_recorded","count":len(records),"split":split,"manifest_path":relative}


def freeze(root):
    root,_,_=load(root)
    with lock(root):
        root,plan,index=load(root)
        if (root/"frozen.json").exists():
            raise ValueError("Collection already frozen")
        manifest=[e["manifest"] for e in index["records"]]
        report=preflight(root,manifest)
        _check_plan(plan, manifest)
        # This detects accidental local changes; it is not an independently secured timestamp.
        atomic_json(root/"manifest.json",manifest)
        atomic_json(root/"frozen.json",{"plan_sha256":fingerprint(plan),
                    "manifest_sha256":fingerprint(manifest),"index_sha256":fingerprint(index)})
        return {"status":"pilot_frozen","intake":report,"manifest_sha256":fingerprint(manifest)}


def train(root, *, authorized):
    if authorized is not True:
        raise PermissionError("Explicit data authorization required")
    root,plan,index=load(root)
    with lock(root):
        root,plan,index=load(root)
        manifest=read_json(root/"manifest.json")
        expected={"plan_sha256":fingerprint(plan),"manifest_sha256":fingerprint(manifest),"index_sha256":fingerprint(index)}
        if read_json(root/"frozen.json")!=expected:
            raise ValueError("Frozen experiment metadata changed")
        if manifest != [entry["manifest"] for entry in index["records"]]:
            raise ValueError("Manifest and collection index disagree")
        _check_plan(plan, manifest)
        receipt = root / "evaluation.json"
        if receipt.exists():
            prior = read_json(receipt)
            if prior.get("experiment") != expected:
                raise ValueError("Evaluation receipt belongs to another experiment")
            if prior.get("state") != "completed":
                raise ValueError("Interrupted final evaluation. Retire this holdout before a new evaluation.")
            report = prior["report"]
            if prior.get("report_sha256") != fingerprint(report):
                raise ValueError("Evaluation report changed")
            # Verify current files before replaying a saved report.
            preflight(root, manifest)
            return {**report, "evaluation_source": "saved_report"}

        def begin_evaluation():
            # Reserve this holdout only after fitting and validation have succeeded.
            atomic_json(receipt, {"state": "started", "experiment": expected})

        report = run_pilot(root, manifest, max_distance=plan["max_distance"],
                           min_margin=plan["min_margin"], before_test=begin_evaluation)
        if report["test"] is not None:
            atomic_json(receipt, {"state": "completed", "experiment": expected,
                                 "report_sha256": fingerprint(report), "report": report})
            return {**report, "evaluation_source": "first_evaluation"}
        return report


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    actions=p.add_subparsers(dest="command",required=True)
    start=actions.add_parser("init")
    start.add_argument("root")
    start.add_argument("--label",action="append",required=True)
    start.add_argument("--development-device",action="append",required=True)
    start.add_argument("--test-device",action="append",required=True)
    start.add_argument("--max-distance",type=float,default=.12)
    start.add_argument("--min-margin",type=float,default=.04)
    record=actions.add_parser("add")
    record.add_argument("root")
    record.add_argument("source")
    lab=record.add_mutually_exclusive_group(required=True)
    lab.add_argument("--label")
    lab.add_argument("--unknown",action="store_true")
    record.add_argument("--split",required=True,choices=SPLITS)
    for field in ("specimen-id","session-id","device-id","rights-reference","ground-truth-reference"):
        record.add_argument("--"+field,required=True)
    record.add_argument("--confirm-authorized-real-capture",action="store_true",required=True)
    for name in ("freeze","train"):
        sub=actions.add_parser(name)
        sub.add_argument("root")
        if name=="train":
            sub.add_argument("--confirm-authorized-real-capture",action="store_true",required=True)
    args=p.parse_args(argv)
    try:
        if args.command=="init":
            result=init(args.root,args.label,args.development_device,args.test_device,
                        max_distance=args.max_distance,min_margin=args.min_margin)
        elif args.command=="add":
            result=add(args.root,args.source,label=args.label,split=args.split,
                       specimen_id=args.specimen_id,session_id=args.session_id,device_id=args.device_id,
                       rights_reference=args.rights_reference,ground_truth_reference=args.ground_truth_reference,
                       authorized=args.confirm_authorized_real_capture)
        elif args.command=="freeze":
            result=freeze(args.root)
        else:
            result=train(args.root,authorized=args.confirm_authorized_real_capture)
        print(json.dumps(result,allow_nan=False))
        return 1 if result["status"] in {"validation_failed","independent_test_failed"} else 0
    except (OSError,ValueError,TypeError,KeyError,ImportError,OverflowError) as e:
        print(json.dumps({"status":"rejected","reason":str(e)}))
        return 2


if __name__=="__main__":
    raise SystemExit(main())
