"""Local JSON training interface; never downloads or records training images."""
from __future__ import annotations
import argparse
import json
import sys

from scm.perception_recognition import train_appearance_model

MAX_TRAIN_BYTES=34_000_000


def main(argv=None):
    parser=argparse.ArgumentParser(description="Train experimental local appearance prototypes from authorized labeled images")
    parser.add_argument("--confirm-authorized-data",action="store_true",required=True,
                        help="Confirm rights and consent for every supplied image")
    parser.parse_args(argv)
    try:
        raw=sys.stdin.buffer.read(MAX_TRAIN_BYTES+1)
        if len(raw)>MAX_TRAIN_BYTES:
            raise ValueError("Training request byte budget exceeded")
        payload=json.loads(raw)
        if not isinstance(payload,dict) or not {"training","validation"}<=set(payload) or set(payload)-{"training","validation","max_distance","min_margin"}:
            raise ValueError("Expected training and validation image records with optional thresholds")
        out=train_appearance_model(**payload)
        print(json.dumps(out,allow_nan=False))
    except (ValueError,TypeError,KeyError,OverflowError) as exc:
        print(json.dumps({"status":"invalid_input","reason":str(exc)}))
        return 2
    return 0


if __name__=="__main__":
    raise SystemExit(main())
