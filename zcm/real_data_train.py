"""Run an authorized, bounded, three-way real-data appearance pilot."""
from __future__ import annotations
import argparse
import base64
import hashlib
import json
from pathlib import Path

from zcm.real_data_preflight import preflight, MAX_BYTES, group_key
from scm.perception_recognition import train_appearance_model, recognize_image

MAX_PILOT_RECORDS = 128
MAX_TOTAL_BYTES = 24_000_000


def run_pilot(root, records, *, max_distance=.12, min_margin=.04, before_test=None):
    if not isinstance(records, list) or not 1 <= len(records) <= MAX_PILOT_RECORDS:
        raise ValueError("Select a fixed pilot of no more than 128 records before evaluation")
    intake = preflight(root, records)
    root = Path(root).resolve(strict=True)
    partitions = {key: [] for key in ("train", "validation", "test")}
    test_groups = []
    size = 0
    for row in records:
        path = (root / row["path"]).resolve(strict=True)
        if not path.is_relative_to(root):
            raise ValueError("Image escaped data root")
        with path.open("rb") as f:
            raw = f.read(MAX_BYTES+1)
        size += len(raw)
        if size > MAX_TOTAL_BYTES or len(raw) > MAX_BYTES or hashlib.sha256(raw).hexdigest() != row["sha256"]:
            raise ValueError("Pilot byte budget exceeded or input changed after preflight")
        if row["split"] == "test":
            test_groups.append((group_key(row["device_id"], "device_id"),
                                group_key(row["specimen_id"], "specimen_id")))
        partitions[row["split"]].append({
            "label": row["label"], "specimen_id": group_key(row["specimen_id"], "specimen_id"),
            "rights_reference": row["rights_reference"], "data_kind": "real",
            "image_base64": base64.b64encode(raw).decode("ascii"),
        })
    # Test bytes are never passed to the trainer. No test feedback/tuning.
    trained = train_appearance_model(partitions["train"], partitions["validation"],
                                     max_distance=max_distance, min_margin=min_margin)
    validation = trained["evaluation"]
    if not validation["all_validation_checks_passed"]:
        return {"status": "validation_failed", "intake": intake, "validation": validation,
                "test": None, "model": None}
    counts = {label: {"total": 0, "correct": 0, "wrong": 0, "abstained": 0, "false_positive": 0}
              for label in intake["labels"]}
    unknown = {"total": 0, "accepted": 0, "abstained": 0}
    devices, specimens = {}, {}
    if before_test is not None:
        before_test()
    for row, (device, specimen) in zip(partitions["test"], test_groups, strict=True):
        expected = None if row["label"] is None else row["label"].strip().casefold()
        observed = recognize_image(row["image_base64"], trained["model"])["candidate"]
        tally = devices.setdefault(device, {"known": 0, "correct": 0, "wrong": 0,
                                           "abstained_known": 0, "unknown": 0, "accepted_unknown": 0})
        if expected is None:
            tally["unknown"] += 1
            tally["accepted_unknown"] += int(observed is not None)
        else:
            tally["known"] += 1
            outcome = "correct" if observed == expected else "abstained_known" if observed is None else "wrong"
            tally[outcome] += 1
        specimens[specimen] = specimens.get(specimen, True) and observed == expected
        if expected is None:
            unknown["total"] += 1
            unknown["accepted" if observed is not None else "abstained"] += 1
            if observed is not None:
                counts[observed]["false_positive"] += 1
        else:
            tally = counts[expected]
            tally["total"] += 1
            tally["correct" if observed == expected else "abstained" if observed is None else "wrong"] += 1
            if observed is not None and observed != expected:
                counts[observed]["false_positive"] += 1
    for tally in counts.values():
        tally["recall"] = tally["correct"]/tally["total"]
        positives = tally["correct"] + tally["false_positive"]
        tally["precision"] = tally["correct"]/positives if positives else None
    passed = all(c["correct"] == c["total"] for c in counts.values()) and unknown["accepted"] == 0
    return {"status": "experimental_pilot_candidate" if passed else "independent_test_failed",
            "intake": intake, "validation": validation,
            "test": {"known_by_class": counts, "unknown": unknown,
                     "by_device": {f"device_{i}": devices[k] for i, k in enumerate(sorted(devices), 1)},
                     "specimens": {"total": len(specimens), "all_captures_correct": sum(specimens.values())}},
            "model": trained["model"] if passed else None,
            "limitation": "Declared data and rights still require review. Small holdout and perfect pilot scores do not establish real-world accuracy, calibration, safety or production suitability."}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("root")
    p.add_argument("manifest")
    p.add_argument("--confirm-authorized-data", action="store_true", required=True)
    p.add_argument("--max-distance",type=float,default=.12)
    p.add_argument("--min-margin",type=float,default=.04)
    args=p.parse_args(argv)
    try:
        with Path(args.manifest).open("rb") as f:
            raw=f.read(8_000_001)
        if len(raw)>8_000_000: raise ValueError("Manifest too large")
        result=run_pilot(args.root,json.loads(raw),max_distance=args.max_distance,min_margin=args.min_margin)
        print(json.dumps(result,allow_nan=False))
        return 0 if result["status"]=="experimental_pilot_candidate" else 1
    except (ValueError, TypeError, OSError, ImportError, KeyError) as exc:
        print(json.dumps({"status":"rejected","reason":str(exc)}))
        return 2

if __name__=="__main__":
    raise SystemExit(main())
