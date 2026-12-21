"""Portable host-to-ZCM JSON boundary for calculator and sensor applications.

This bridge analyzes bytes/observations already acquired by a trusted host.
It does not open a camera, microphone, file or network. The host must enforce
OS permissions, informed consent and its trusted examination mode.
"""
from __future__ import annotations
import argparse
import json
import sys

from scm.perception import perceive

SCHEMA="zcm.observation.v1"
MAX_REQUEST_BYTES=16_000_000
SOURCE_OPERATIONS={
    "camera":{"image_colour","image_outline","length_2d","circle_2d","rectangle_2d",
              "rectified_plane_measurement","motion_track","recognize_image","multiview_measurement"},
    "microphone":{"acoustic"},
    "depth":{"distance_3d","multiview_measurement"},
    "imu":{"sensor_summary"},
    "instrument":{"sensor_summary"},
    "file":{"image_colour","image_outline","acoustic","recognize_image","multiview_measurement"},
    "manual":{"length_2d","circle_2d","rectangle_2d","rectified_plane_measurement",
              "ideal_geometry","distance_3d","motion_track","sensor_summary","object_hypothesis",
              "multiview_measurement"},
}


def _identifier(value,name):
    if not isinstance(value,str) or not value.strip() or len(value)>128:
        raise ValueError(f"Invalid {name}")
    return value


def analyze_observation(request,*,mode):
    """Mode is selected in trusted caller configuration, not request JSON."""
    if mode not in ("learning","professional","exam_practice"):
        raise ValueError("Explicit trusted host mode required")
    if mode=="exam_practice":
        return {"status":"restricted","reason":"Perception disabled in exam practice"}
    if not isinstance(request,dict) or set(request)!={"schema","request_id","operation","payload","observation"}:
        raise ValueError("Invalid observation envelope")
    if request["schema"]!=SCHEMA:
        raise ValueError("Unsupported observation schema")
    request_id=_identifier(request["request_id"],"request ID")
    operation=request["operation"]
    obs=request["observation"]
    if not isinstance(obs,dict) or set(obs)!={"source","device_id","timestamp_ns","user_authorized"}:
        raise ValueError("Require source, device ID, capture timestamp and authorization")
    source=obs["source"]
    if not isinstance(source,str) or source not in SOURCE_OPERATIONS:
        raise ValueError("Unsupported observation source")
    if not isinstance(operation,str) or operation not in SOURCE_OPERATIONS[source]:
        raise ValueError("Operation not appropriate to observation source")
    device_id=_identifier(obs["device_id"],"observation device ID")
    stamp=obs["timestamp_ns"]
    if type(stamp) is not int or not 0<=stamp<2**63:
        raise ValueError("Timestamp must be nonnegative int64 nanoseconds")
    if obs["user_authorized"] is not True:
        raise PermissionError("Host must confirm that user authorized analysis")
    if not isinstance(request["payload"],dict):
        raise ValueError("Payload must be an object")
    result=perceive(operation,request["payload"],mode=mode)
    return {"schema":SCHEMA,"request_id":request_id,
            "observation":{"source":source,"device_id":device_id,"timestamp_ns":stamp,
                           "provenance":"host_declared_not_independently_verified"},
            "result":result}


def main(argv=None):
    p=argparse.ArgumentParser(description="Analyze a single bounded local ZCM JSON observation")
    p.add_argument("--mode",required=True,choices=["learning","professional","exam_practice"])
    args=p.parse_args(argv)
    try:
        raw=sys.stdin.buffer.read(MAX_REQUEST_BYTES+1)
        if len(raw)>MAX_REQUEST_BYTES:
            raise ValueError("Request byte budget exceeded")
        req=json.loads(raw)
        print(json.dumps(analyze_observation(req,mode=args.mode),allow_nan=False))
    except (ValueError,TypeError,KeyError,PermissionError,OverflowError) as exc:
        print(json.dumps({"status":"invalid_input","reason":str(exc)}))
        return 2
    return 0


if __name__=="__main__":
    raise SystemExit(main())
