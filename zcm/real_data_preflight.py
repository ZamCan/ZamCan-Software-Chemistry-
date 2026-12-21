"""Offline intake gate for owner-authorized real appearance data.

The manifest is a declaration, not proof of identity, rights or calibration.
No download, model fit, network access or raw data export is performed here.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import re
import unicodedata
from pathlib import Path

FIELDS = {"path", "sha256", "label", "specimen_id", "session_id", "device_id",
          "rights_reference", "ground_truth_reference", "data_kind", "split"}
SPLITS = ("train", "validation", "test")
MAX_IMAGES = 5000
MAX_BYTES = 16_000_000


def _text(value, field):
    if not isinstance(value, str) or not value.strip() or len(value) > 256:
        raise ValueError(f"Invalid {field}")
    return value.strip()


def group_key(value, field):
    """Compare aliases consistently without changing the operator's display ID."""
    value = unicodedata.normalize("NFKC", _text(value, field)).casefold()
    if any(unicodedata.category(c).startswith("C") for c in value):
        raise ValueError(f"Invalid {field}")
    key = " ".join(value.split())
    if not key:
        raise ValueError(f"Invalid {field}")
    return key


def preflight(root, records):
    """Validate real, independently grouped, local image records; fail closed."""
    from PIL import Image, ImageOps
    root = Path(root).resolve(strict=True)
    if not root.is_dir() or not isinstance(records, list) or not 1 <= len(records) <= MAX_IMAGES:
        raise ValueError("Expected directory and 1–5000 records")
    files, hashes, pixels, groups, sessions, group_labels = set(), set(), set(), {}, {}, {}
    buckets = {split: {} for split in SPLITS}
    devices = {split: set() for split in SPLITS}
    unknown = {split: set() for split in SPLITS}
    for row in records:
        if not isinstance(row, dict) or set(row) != FIELDS:
            raise ValueError("Manifest row does not match required schema")
        if row["data_kind"] != "real" or row["split"] not in SPLITS:
            raise ValueError("Only declared real data and valid splits accepted")
        split = row["split"]
        label = None if row["label"] is None else _text(row["label"], "label").casefold()
        if label is None and split == "train":
            raise ValueError("Unknown specimens are held out")
        group = group_key(row["specimen_id"], "specimen_id")
        session = group_key(row["session_id"], "session_id")
        device = group_key(row["device_id"], "device_id")
        _text(row["rights_reference"], "rights_reference")
        _text(row["ground_truth_reference"], "ground_truth_reference")
        for value, seen in ((group, groups), (session, sessions)):
            if value in seen and seen[value] != split:
                raise ValueError("Specimen or acquisition-session leakage across splits")
            seen[value] = split
        if group in group_labels and group_labels[group] != label:
            raise ValueError("Conflicting labels for specimen")
        group_labels[group] = label
        relative = Path(_text(row["path"], "path"))
        if relative.is_absolute() or ".." in relative.parts:
            raise ValueError("Image path must be relative and contained")
        path = (root / relative).resolve(strict=True)
        if not path.is_relative_to(root) or not path.is_file() or path in files:
            raise ValueError("Invalid, escaping or duplicate image path")
        files.add(path)
        with path.open("rb") as f:
            raw = f.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES or not raw:
            raise ValueError("Image exceeds byte budget or is empty")
        digest = hashlib.sha256(raw).hexdigest()
        if not isinstance(row["sha256"], str) or not re.fullmatch(r"[a-f0-9]{64}", row["sha256"]) or digest != row["sha256"]:
            raise ValueError("Image digest mismatch")
        if digest in hashes:
            raise ValueError("Duplicate file digest")
        hashes.add(digest)
        import io
        with Image.open(io.BytesIO(raw)) as image:
            if image.format not in {"PNG", "JPEG"} or image.width * image.height > 2_000_000 or getattr(image, "n_frames", 1) != 1:
                raise ValueError("Only bounded single-frame JPEG/PNG images accepted")
            rgb = ImageOps.exif_transpose(image).convert("RGB")
            decoded = hashlib.sha256(str(rgb.size).encode() + rgb.tobytes()).hexdigest()
        if decoded in pixels:
            raise ValueError("Duplicate decoded appearance")
        pixels.add(decoded)
        devices[split].add(device)
        if label is None:
            unknown[split].add(group)
        else:
            buckets[split].setdefault(label, set()).add(group)
    labels = set(buckets["train"])
    if not 2 <= len(labels) <= 16:
        raise ValueError("Pilot requires 2–16 known classes")
    for split in SPLITS:
        if set(buckets[split]) != labels or any(len(g) < 2 for g in buckets[split].values()):
            raise ValueError("Each class requires at least two independent specimens in every split")
        if split != "train" and len(unknown[split]) < 2:
            raise ValueError("Validation and test require two independent unknown specimens each")
    if devices["test"] & (devices["train"] | devices["validation"]):
        raise ValueError("Test records require held-out devices separate from training and validation")
    return {"status": "intake_passed", "images": len(records), "labels": sorted(labels),
            "independent_groups": {s: sum(map(len, buckets[s].values())) + len(unknown[s]) for s in SPLITS},
            "device_counts": {s: len(devices[s]) for s in SPLITS},
            "limitation": "Pilot intake only; rights, ground truth, near-duplicates and device claims require independent review. No model training or certification."}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root")
    parser.add_argument("manifest")
    parser.add_argument("--confirm-authorized-data", action="store_true", required=True)
    args = parser.parse_args(argv)
    try:
        with Path(args.manifest).open("rb") as f:
            raw = f.read(8_000_001)
        if len(raw) > 8_000_000:
            raise ValueError("Manifest exceeds byte budget")
        print(json.dumps(preflight(args.root, json.loads(raw)), allow_nan=False))
    except (OSError, ValueError, TypeError, KeyError, ImportError) as exc:
        print(json.dumps({"status": "rejected", "reason": str(exc)}))
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
