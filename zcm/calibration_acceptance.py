"""Evaluate predeclared device-specific tolerances against measured references."""
from __future__ import annotations
import argparse
import json
import math
import statistics

UNITS = {"length": "mm", "diameter": "mm", "frequency": "Hz"}


def positive(value, name, *, zero=False):
    if type(value) not in (float, int) or not math.isfinite(value) or (value < 0 if zero else value <= 0):
        raise ValueError(f"Invalid {name}")
    return float(value)


def evaluate(protocol, rows):
    """Require explicit reference uncertainty, multiple levels and repetitions."""
    if not isinstance(protocol, dict) or set(protocol) != {"device_id", "operation", "unit", "max_abs_error", "max_repeatability_sd", "max_rejection_fraction"}:
        raise ValueError("Invalid protocol")
    if not isinstance(protocol["device_id"], str) or not protocol["device_id"].strip() or protocol["operation"] not in UNITS or protocol["unit"] != UNITS[protocol["operation"]]:
        raise ValueError("Invalid device, operation or unit")
    tolerance = positive(protocol["max_abs_error"], "absolute tolerance")
    sd_limit = positive(protocol["max_repeatability_sd"], "repeatability limit")
    reject_limit = positive(protocol["max_rejection_fraction"], "rejection limit", zero=True)
    if reject_limit >= 1 or not isinstance(rows, list) or not 9 <= len(rows) <= 10000:
        raise ValueError("Invalid rejection limit or number of trials")
    groups, errors, trial_ids, rejected = {}, [], set(), 0
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"trial_id", "reference_id", "reference", "reference_uncertainty", "observed"}:
            raise ValueError("Invalid trial format")
        trial, ref_id = row["trial_id"], row["reference_id"]
        if not isinstance(trial, str) or not trial.strip() or trial in trial_ids or not isinstance(ref_id, str) or not ref_id.strip():
            raise ValueError("Unique trial and reference IDs required")
        trial_ids.add(trial)
        ref = positive(row["reference"], "reference")
        u = positive(row["reference_uncertainty"], "reference uncertainty")
        if u >= tolerance:
            raise ValueError("Reference uncertainty must be below tolerance")
        entry = groups.setdefault(ref, [])
        if row["observed"] is None:
            rejected += 1
            continue
        observed = positive(row["observed"], "observed", zero=True)
        err = observed - ref
        entry.append(err)
        errors.append((err, u))
    if len(groups) < 3 or any(len(group) < 3 for group in groups.values()):
        raise ValueError("Require three distinct reference levels, each with three accepted repeats")
    worst = max(abs(err)+u for err,u in errors)
    repeat = max(statistics.stdev(g) for g in groups.values())
    rejected_fraction = rejected / len(rows)
    return {"status": "passes_declared_protocol" if worst <= tolerance and repeat <= sd_limit and rejected_fraction <= reject_limit else "fails_declared_protocol",
            "device_id": protocol["device_id"], "operation": protocol["operation"], "unit": protocol["unit"],
            "trials": len(rows), "rejected": rejected, "mean_error": statistics.mean(e for e,u in errors),
            "max_abs_error_plus_reference_uncertainty": worst, "worst_repeatability_sd": repeat,
            "rejection_fraction": rejected_fraction,
            "limitation": "Pilot guard-band check only; uncertainty from image geometry, operator and device is not fully propagated. Not a calibration certificate."}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("json_file")
    args=p.parse_args(argv)
    try:
        with open(args.json_file,"rb") as f:
            raw=f.read(4_000_001)
        if len(raw)>4_000_000:
            raise ValueError("Input byte budget exceeded")
        result=evaluate(**json.loads(raw))
        print(json.dumps(result,allow_nan=False))
        return 0 if result["status"]=="passes_declared_protocol" else 1
    except (OSError, ValueError, KeyError, TypeError, OverflowError) as exc:
        print(json.dumps({"status":"invalid_input","reason":str(exc)}))
        return 2


if __name__=="__main__":
    raise SystemExit(main())
