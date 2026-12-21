"""Record physical measurement trials against a predeclared local protocol.

All observations, reference values and uncertainties are operator-supplied.
No instrument authority, simulated measurement or certification is inferred.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from zcm.calibration_acceptance import evaluate, positive, UNITS
from zcm.pilot_collection import atomic_json, fingerprint, lock, read_json, token


def init(root, protocol):
    if not isinstance(protocol,dict) or set(protocol)!={"device_id","operation","unit","max_abs_error","max_repeatability_sd","max_rejection_fraction"}:
        raise ValueError("Invalid calibration protocol")
    protocol=dict(protocol)
    protocol["device_id"]=token(protocol["device_id"],"device ID")
    if protocol["operation"] not in UNITS or UNITS[protocol["operation"]]!=protocol["unit"]:
        raise ValueError("Operation and unit do not match")
    for field in ("max_abs_error","max_repeatability_sd","max_rejection_fraction"):
        protocol[field]=positive(protocol[field],field,zero=field=="max_rejection_fraction")
    if protocol["max_rejection_fraction"]>=1:
        raise ValueError("Rejection limit must be below one")
    root=Path(root)
    root.mkdir(mode=0o700,parents=False,exist_ok=False)
    atomic_json(root/"protocol.json",protocol)
    atomic_json(root/"trials.json",{"protocol_sha256":fingerprint(protocol),"trials":[]})
    return {"status":"protocol_initialized","minimum_distinct_levels":3,"minimum_accepted_repeats_each":3,
            "protocol_sha256":fingerprint(protocol)}


def load(root):
    root=Path(root).resolve(strict=True)
    protocol=read_json(root/"protocol.json")
    journal=read_json(root/"trials.json")
    if journal.get("protocol_sha256")!=fingerprint(protocol) or not isinstance(journal.get("trials"),list):
        raise ValueError("Calibration protocol changed; start a new session")
    return root,protocol,journal


def add(root, *, trial_id, reference_id, reference, reference_uncertainty, observed,
        condition, rejection_reason=None, confirm_measured):
    if confirm_measured is not True:
        raise PermissionError("Only actual measured trials can be recorded")
    root,_,_=load(root)
    with lock(root):
        root,protocol,journal=load(root)
        if (root/"finalized.json").exists():
            raise ValueError("Session finalized; start a fresh independent session")
        rows=journal["trials"]
        if len(rows)>=10000:
            raise ValueError("Trial limit reached")
        trial_id=token(trial_id,"trial ID")
        reference_id=token(reference_id,"reference ID")
        condition=token(condition,"capture condition")
        reference=positive(reference,"reference")
        reference_uncertainty=positive(reference_uncertainty,"reference uncertainty")
        if reference_uncertainty>=protocol["max_abs_error"]:
            raise ValueError("Reference uncertainty must be below tolerance")
        if observed is None:
            rejection_reason=token(rejection_reason,"rejection reason")
        else:
            observed=positive(observed,"observed",zero=True)
            if rejection_reason is not None:
                raise ValueError("Accepted observations cannot have rejection reasons")
        for previous in rows:
            if previous["trial_id"]==trial_id:
                raise ValueError("Duplicate trial ID")
            if previous["reference_id"]==reference_id and (previous["reference"]!=reference or previous["reference_uncertainty"]!=reference_uncertainty):
                raise ValueError("Reference ID reused with different value or uncertainty")
        rows.append({"trial_id":trial_id,"reference_id":reference_id,"reference":reference,
                     "reference_uncertainty":reference_uncertainty,"observed":observed,
                     "condition":condition,"rejection_reason":rejection_reason})
        atomic_json(root/"trials.json",journal)
        return {"status":"trial_recorded","trials":len(rows),"rejected":sum(r["observed"] is None for r in rows)}


def finalize(root):
    root,_,_=load(root)
    with lock(root):
        root,protocol,journal=load(root)
        if (root/"finalized.json").exists():
            raise ValueError("Session already finalized")
        rows=[{k:v for k,v in row.items() if k not in {"condition","rejection_reason"}} for row in journal["trials"]]
        result=evaluate(protocol,rows)
        atomic_json(root/"finalized.json",{"protocol_sha256":fingerprint(protocol),
                    "trial_sha256":fingerprint(journal),"report":result})
        return result


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    actions=p.add_subparsers(dest="command",required=True)
    start=actions.add_parser("init")
    start.add_argument("root")
    start.add_argument("protocol",help="JSON containing actual predeclared device and tolerances")
    row=actions.add_parser("add")
    row.add_argument("root")
    for name in ("trial-id","reference-id","condition"):
        row.add_argument("--"+name,required=True)
    for name in ("reference","reference-uncertainty"):
        row.add_argument("--"+name,type=float,required=True)
    obs=row.add_mutually_exclusive_group(required=True)
    obs.add_argument("--observed",type=float)
    obs.add_argument("--reject",action="store_true")
    row.add_argument("--rejection-reason")
    row.add_argument("--confirm-measured",action="store_true",required=True)
    end=actions.add_parser("finalize")
    end.add_argument("root")
    args=p.parse_args(argv)
    try:
        if args.command=="init": result=init(args.root,read_json(args.protocol))
        elif args.command=="add":
            result=add(args.root,trial_id=args.trial_id,reference_id=args.reference_id,
                       reference=args.reference,reference_uncertainty=args.reference_uncertainty,
                       observed=args.observed,condition=args.condition,rejection_reason=args.rejection_reason,
                       confirm_measured=args.confirm_measured)
        else: result=finalize(args.root)
        print(json.dumps(result,allow_nan=False))
        return 1 if result["status"]=="fails_declared_protocol" else 0
    except (OSError,ValueError,TypeError,KeyError,OverflowError) as e:
        print(json.dumps({"status":"rejected","reason":str(e)}))
        return 2


if __name__=="__main__":
    raise SystemExit(main())
