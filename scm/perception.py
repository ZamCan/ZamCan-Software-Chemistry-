"""Offline scientific perception: explicit observations, geometry and DSP.

No chemical identity, physical scale, calibration traceability or instrument
accuracy is inferred from appearance. All image coordinates are (x, y).
"""
from __future__ import annotations

import base64
import binascii
import colorsys
from dataclasses import dataclass
from io import BytesIO
import math
import json
from numbers import Real
from typing import Any

MAX_POINTS = 8192
MAX_IMAGE_PIXELS = 2_000_000
MAX_AUDIO_SAMPLES = 262144


def number(value: Any, name: str, *, positive: bool = False) -> float:
    if isinstance(value, bool) or not isinstance(value, Real):
        raise ValueError(f"{name} must be a real number")
    result = float(value)
    if not math.isfinite(result) or (positive and result <= 0):
        raise ValueError(f"{name} must be finite" + (" and positive" if positive else ""))
    return result


def _point(p, n=2):
    if not isinstance(p, (tuple, list)) or len(p) != n:
        raise ValueError(f"Expected {n}-coordinate point")
    return tuple(number(v, "coordinate") for v in p)


def _points(points, *, minimum=2):
    if not isinstance(points, (tuple, list)) or not minimum <= len(points) <= MAX_POINTS:
        raise ValueError(f"Require {minimum} to {MAX_POINTS} points")
    return [_point(p) for p in points]


def _numpy():
    try:
        import numpy as np
    except ImportError as exc:
        raise ValueError("Install the optional perception extra (NumPy)") from exc
    return np


@dataclass(frozen=True)
class PlanarScale:
    """Known length in the same plane as object; no perspective correction.

    standard_uncertainty_mm and reference_pixel_uncertainty are user-supplied
    standard uncertainties, not claims of calibrated instrument accuracy.
    """
    reference_mm: float
    reference_pixels: float
    standard_uncertainty_mm: float
    reference_pixel_uncertainty: float
    geometry_verified: bool
    reference_id: str

    def __post_init__(self):
        for field in ("reference_mm", "reference_pixels"):
            number(getattr(self, field), field, positive=True)
        for field in ("standard_uncertainty_mm", "reference_pixel_uncertainty"):
            if number(getattr(self, field), field) < 0:
                raise ValueError("Uncertainty cannot be negative")
        if self.geometry_verified is not True:
            raise ValueError("Scale needs a verified coplanar, fronto-parallel or rectified image")
        if not isinstance(self.reference_id, str) or not self.reference_id.strip():
            raise ValueError("Reference identity required")

    @property
    def factor(self):
        return self.reference_mm / self.reference_pixels

    def length(self, pixels, pixel_uncertainty):
        pixels = number(pixels, "pixel length", positive=True)
        pixel_uncertainty = number(pixel_uncertainty, "pixel uncertainty", positive=True)
        mm = pixels * self.factor
        u = math.hypot(
            self.factor * pixel_uncertainty,
            pixels * self.standard_uncertainty_mm / self.reference_pixels,
            mm * self.reference_pixel_uncertainty / self.reference_pixels,
        )
        return {"value": mm, "unit": "mm", "status": "scale_estimate",
                "partial_standard_uncertainty": u, "reference_id": self.reference_id,
                "limitation": "Independent input components only; excludes unmodelled lens, pose and segmentation bias."}


def length_2d(a, b, scale: PlanarScale | None = None, pixel_uncertainty=1.0):
    pixels = math.dist(_point(a), _point(b))
    if not pixels > 0:
        raise ValueError("Distinct points required")
    if scale is None:
        return {"value": pixels, "unit": "px", "status": "image_only",
                "limitation": "Absolute length cannot be recovered from unscaled pixels."}
    return scale.length(pixels, pixel_uncertainty)


def circle_2d(points, scale: PlanarScale | None = None, pixel_uncertainty=1.0):
    """Fit an image-plane circle; reject partial arcs and noncircular outlines."""
    np = _numpy()
    p = np.asarray(_points(points, minimum=8))
    origin = p.mean(axis=0)
    q = p - origin
    normalization = float(np.max(np.linalg.norm(q, axis=1)))
    if not normalization > 0:
        raise ValueError("Degenerate contour")
    q = q / normalization
    a = np.column_stack((2*q, np.ones(len(q))))
    solution, _, rank, _ = np.linalg.lstsq(a, (q*q).sum(axis=1), rcond=None)
    if rank != 3:
        raise ValueError("Degenerate circle")
    center = solution[:2]
    radii = np.linalg.norm(q - center, axis=1) * normalization
    r = float(radii.mean())
    if not r > 0:
        raise ValueError("Degenerate circle")
    residual = float(np.sqrt(np.mean((radii-r)**2)))
    angular = np.sort(np.arctan2(q[:,1]-center[1], q[:,0]-center[0]))
    max_gap = float(np.max(np.diff(np.r_[angular, angular[0]+2*np.pi])))
    if residual / r > .05 or max_gap > math.pi/2:
        return {"status": "rejected", "reason": "Contour is not a sufficiently complete circular image outline.",
                "relative_radial_rms": residual/r, "max_gap_rad": max_gap}
    diameter = 2*r
    dims = (scale.length(diameter, math.hypot(pixel_uncertainty, 2*residual))
            if scale is not None else {"value": diameter, "unit": "px", "status": "image_only"})
    return {"shape": "circle_image_outline", "diameter": dims,
            "center_px": (center*normalization+origin).tolist(),
            "radial_rms_px": residual, "max_gap_rad": max_gap,
            "limitation": "Circular projection does not establish the object's 3D shape or material."}


def rectangle_2d(corners, scale: PlanarScale | None = None, pixel_uncertainty=1.0):
    p = _points(corners, minimum=4)
    if len(p) != 4:
        raise ValueError("Four ordered perimeter corners required")
    edges = [(p[(i+1)%4][0]-p[i][0], p[(i+1)%4][1]-p[i][1]) for i in range(4)]
    lengths = [math.hypot(*e) for e in edges]
    if min(lengths) <= 0:
        raise ValueError("Distinct corners required")
    cosines = [abs(sum(a*b for a,b in zip(edges[i],edges[(i+1)%4])) /
                   (lengths[i]*lengths[(i+1)%4])) for i in range(4)]
    crosses = [edges[i][0]*edges[(i+1)%4][1]-edges[i][1]*edges[(i+1)%4][0] for i in range(4)]
    opposite = max(abs(lengths[i]-lengths[i+2])/max(lengths[i],lengths[i+2]) for i in (0,1))
    if max(cosines) > .0872 or opposite > .05 or not (min(crosses)>0 or max(crosses)<0):
        return {"status":"rejected", "reason":"Not a rectangular projection; use a rectified image and ordered corners."}
    w,h = (lengths[0]+lengths[2])/2, (lengths[1]+lengths[3])/2
    if scale is not None:
        d1,d2 = [scale.length(x,pixel_uncertainty) for x in (w,h)]
    else:
        d1,d2 = [{"value":x,"unit":"px","status":"image_only"} for x in (w,h)]
    return {"shape":"square_like_outline" if abs(w-h)/max(w,h)<=.05 else "rectangle_image_outline",
            "width":d1,"height":d2,"projected_area":{"value":d1["value"]*d2["value"],
            "unit":d1["unit"]+"^2","status":"model_estimate"},
            "limitation":"Projection only. Area uncertainty not evaluated; no 3D thickness is implied."}


def depth_point(pixel, z_mm, intrinsics):
    """Backproject axial optical depth into camera coordinates, not range."""
    x,y = _point(pixel)
    if not isinstance(intrinsics, dict) or set(intrinsics) != {"fx","fy","cx","cy"}:
        raise ValueError("Intrinsics require fx, fy, cx, cy")
    fx,fy = (number(intrinsics[k],k,positive=True) for k in ("fx","fy"))
    cx,cy = (number(intrinsics[k],k) for k in ("cx","cy"))
    z = number(z_mm,"axial depth mm",positive=True)
    return [(x-cx)*z/fx,(y-cy)*z/fy,z]


def distance_3d(a_pixel, a_depth_mm, b_pixel, b_depth_mm, intrinsics,
                *, registration_verified, calibration_id):
    if registration_verified is not True or not isinstance(calibration_id,str) or not calibration_id.strip():
        raise ValueError("Registered depth, undistorted pixels and calibration identity required")
    a = depth_point(a_pixel,a_depth_mm,intrinsics)
    b = depth_point(b_pixel,b_depth_mm,intrinsics)
    return {"value":math.dist(a,b),"unit":"mm","status":"depth_estimate",
            "calibration_id":calibration_id,"points_camera_mm":[a,b],
            "uncertainty":None,"limitation":"User/device supplied axial depths; uncertainty not evaluated."}


def ideal_geometry(shape, dimensions_mm):
    """Model-based volume; never infer hidden dimensions from a 2D image."""
    required = {"sphere":{"diameter"}, "cylinder":{"diameter","height"},
                "cuboid":{"width","height","depth"}}
    if shape not in required or not isinstance(dimensions_mm,dict) or set(dimensions_mm)!=required[shape]:
        raise ValueError("All required physical dimensions must be provided")
    d = {k:number(v,k,positive=True) for k,v in dimensions_mm.items()}
    if shape=="sphere":
        r=d["diameter"]/2; volume=4/3*math.pi*r**3; area=4*math.pi*r*r
    elif shape=="cylinder":
        r=d["diameter"]/2; h=d["height"]; volume=math.pi*r*r*h; area=2*math.pi*r*(r+h)
    else:
        w,h,z=d["width"],d["height"],d["depth"]; volume=w*h*z; area=2*(w*h+w*z+h*z)
    if not math.isfinite(volume) or not math.isfinite(area):
        raise ValueError("Dimensions exceed numeric range")
    return {"shape":shape,"volume_mm3":volume,"surface_area_mm2":area,
            "status":"ideal_shape_model","uncertainty":None,
            "limitation":"Assumes exact ideal solid and supplied dimensions; not material identification or measured volume."}


def _decode_image(image_base64):
    try:
        from PIL import Image
    except ImportError as exc:
        raise ValueError("Install the optional perception extra (Pillow)") from exc
    if not isinstance(image_base64,str) or len(image_base64)>12_000_000:
        raise ValueError("Base64 image too large")
    try:
        raw=base64.b64decode(image_base64,validate=True)
        with Image.open(BytesIO(raw),formats=["PNG","JPEG"]) as im:
            if im.width*im.height>MAX_IMAGE_PIXELS:
                raise ValueError("Image pixel limit exceeded")
            if im.mode not in ("RGB","L"):
                raise ValueError("Supply an opaque RGB or grayscale image")
            if im.getexif().get(274,1)!=1:
                raise ValueError("Normalize EXIF orientation before analysis")
            return _numpy().asarray(im.convert("RGB"))
    except (binascii.Error,OSError,Image.DecompressionBombError) as exc:
        raise ValueError("Invalid or oversized PNG/JPEG") from exc


def image_colour(image_base64, roi):
    """Median encoded RGB and broad appearance label; not spectroscopy."""
    np=_numpy()
    im=_decode_image(image_base64)
    if not isinstance(roi,(tuple,list)) or len(roi)!=4 or any(type(v) is not int for v in roi):
        raise ValueError("ROI requires integer pixel bounds [left,top,right,bottom]")
    x0,y0,x1,y1=roi
    if not (0<=x0<x1<=im.shape[1] and 0<=y0<y1<=im.shape[0]):
        raise ValueError("ROI outside image")
    region=im[y0:y1,x0:x1].reshape(-1,3)
    rgb=np.median(region,axis=0)
    h,s,v=colorsys.rgb_to_hsv(*(rgb/255))
    hue=h*360
    if v<.12: label="black-like"
    elif s<.15: label="white-like" if v>.85 else "grey-like"
    else:
        label=("red" if hue<15 or hue>=345 else "orange" if hue<45 else "yellow" if hue<70
               else "green" if hue<165 else "cyan" if hue<200 else "blue" if hue<255
               else "violet" if hue<290 else "magenta")
    return {"median_rgb":rgb.tolist(),"rgb_iqr":(np.percentile(region,75,axis=0)-np.percentile(region,25,axis=0)).tolist(),
            "appearance":label,"status":"uncalibrated_colour_observation",
            "limitation":"Image encoding, lighting, white balance and mixed pixels affect colour; not chemical identity."}


def image_outline(image_base64, *, background_rgb, tolerance=40, scale=None):
    """Segment a single high-contrast object against a uniform known background.

    Detect circle-like outlines or an axis-aligned rectangular silhouette.
    Refuse clipped shapes and disconnected/noisy masks. Not semantic detection.
    """
    np=_numpy()
    im=_decode_image(image_base64)
    rgb=_point(background_rgb,3)
    if any(v<0 or v>255 for v in rgb):
        raise ValueError("Background RGB out of range")
    threshold=number(tolerance,"RGB distance tolerance",positive=True)
    if threshold>441.7:
        raise ValueError("RGB distance tolerance too high")
    mask=np.linalg.norm(im.astype(np.int16)-np.asarray(rgb),axis=-1)>threshold
    y,x=np.nonzero(mask)
    if len(x)<32 or mask[0,:].any() or mask[-1,:].any() or mask[:,0].any() or mask[:,-1].any():
        return {"status":"rejected","reason":"No sufficiently large unclipped foreground"}
    # Require one connected component; bounded flood fill over foreground.
    remaining=mask.copy(); stack=[(int(y[0]),int(x[0]))]; remaining[stack[0]]=False; count=0
    while stack:
        row,col=stack.pop(); count+=1
        for rr,cc in ((row-1,col),(row+1,col),(row,col-1),(row,col+1)):
            if remaining[rr,cc]:
                remaining[rr,cc]=False; stack.append((rr,cc))
    if count!=len(x):
        return {"status":"rejected","reason":"Multiple foreground components"}
    edge=mask & ~(np.roll(mask,1,0)&np.roll(mask,-1,0)&np.roll(mask,1,1)&np.roll(mask,-1,1))
    ey,ex=np.nonzero(edge)
    stride=max(1,math.ceil(len(ex)/MAX_POINTS))
    pts=list(map(list,zip(ex[::stride].astype(float).tolist(),ey[::stride].astype(float).tolist())))
    circ=circle_2d(pts,scale) if len(pts)>=8 else {"status":"rejected"}
    if circ.get("status")!="rejected":
        return {"status":"outline_estimate","geometry":circ,"segmentation":"single foreground"}
    xmin,xmax,ymin,ymax=map(int,(min(x),max(x),min(y),max(y)))
    fill=count/((xmax-xmin+1)*(ymax-ymin+1))
    if fill>=.98:
        geo=rectangle_2d([[xmin,ymin],[xmax,ymin],[xmax,ymax],[xmin,ymax]],scale)
        if geo.get("status")!="rejected":
            return {"status":"outline_estimate","geometry":geo,"segmentation":"single foreground"}
    return {"status":"unclassified_outline","bounding_box_px":[xmin,ymin,xmax,ymax],
            "limitation":"No supported geometry fit; use selected points or additional observations."}


def acoustic(samples, sample_rate_hz):
    """Hann-window spectrum of mono samples normalized to [-1, 1]."""
    np=_numpy()
    rate=number(sample_rate_hz,"sample rate",positive=True)
    if not 100<=rate<=384000 or not isinstance(samples,(tuple,list)) or not 256<=len(samples)<=MAX_AUDIO_SAMPLES:
        raise ValueError("Unsupported sample rate or sample count")
    data=np.asarray([number(v,"audio sample") for v in samples])
    if np.max(np.abs(data))>1:
        raise ValueError("Audio samples must be normalized to [-1, 1]")
    clipping=bool(np.any(np.abs(data)>=.999))
    centered=data-data.mean()
    rms=float(np.sqrt(np.mean(centered**2)))
    resolution=rate/len(data)
    if rms<1e-7:
        return {"status":"no_signal","dominant_frequency_hz":None,"resolution_hz":resolution,"clipping":clipping}
    spectrum=np.abs(np.fft.rfft(centered*np.hanning(len(data))))
    spectrum[0]=0
    k=int(spectrum.argmax())
    return {"status":"spectral_estimate","dominant_frequency_hz":k*resolution,
            "resolution_hz":resolution,"rms_normalized":rms,"clipping":clipping,
            "period_seconds":1/(k*resolution) if k else None,
            "limitation":"Largest FFT bin, not necessarily fundamental pitch; sample-clock error and SPL not calibrated."}


def motion_track(samples, *, scale=None):
    """Velocity between observed image points with actual increasing timestamps."""
    if not isinstance(samples,(tuple,list)) or not 2<=len(samples)<=MAX_POINTS:
        raise ValueError("Require at least two timestamped positions")
    rows=[]
    for sample in samples:
        if not isinstance(sample,dict) or set(sample)!={"t_seconds","pixel"}:
            raise ValueError("Each row needs t_seconds and pixel")
        t=number(sample["t_seconds"],"timestamp")
        p=_point(sample["pixel"])
        if rows and t<=rows[-1][0]:
            raise ValueError("Timestamps must strictly increase")
        rows.append((t,p))
    factor=scale.factor if scale else 1.
    unit="mm/s" if scale else "px/s"
    intervals=[]
    for (t0,p0),(t1,p1) in zip(rows,rows[1:]):
        dt=t1-t0
        velocity=[(b-a)*factor/dt for a,b in zip(p0,p1)]
        intervals.append({"time_seconds":(t0+t1)/2,"velocity":velocity,"speed":math.hypot(*velocity)})
    return {"status":"scale_estimate" if scale else "image_only","unit":unit,"intervals":intervals,
            "limitation":"Image-plane motion only; moving camera, depth changes and time uncertainty not corrected."}


def sensor_summary(samples, *, unit):
    """Statistics for already recorded single-channel sensor data."""
    if not isinstance(unit,str) or not unit.strip() or len(unit)>32:
        raise ValueError("Declared measurement unit required")
    if not isinstance(samples,(tuple,list)) or not 2<=len(samples)<=MAX_AUDIO_SAMPLES:
        raise ValueError("Require 2 to 262144 samples")
    import statistics
    values=[number(v,"sensor sample") for v in samples]
    return {"count":len(values),"mean":statistics.mean(values),"sample_sd":statistics.stdev(values),
            "min":min(values),"max":max(values),"unit":unit,"status":"recorded_sensor_summary",
            "limitation":"Unit is supplied by caller; calibration and systematic uncertainty are not independently verified."}


# Curated seed ontology, not a classifier and not exhaustive.
OBJECT_KNOWLEDGE={
    "burette":{"type":"volumetric instrument","features":["graduated tube","flow-control stopcock","delivery tip"],
               "purpose":"Controlled delivery of measured liquid volume","confirm":"Read markings, inspect stopcock and verify calibration."},
    "pipette":{"type":"volumetric instrument","features":["narrow delivery tip","calibration markings"],
               "purpose":"Transfer or dispense a specified volume","confirm":"Verify type and nominal capacity; visual form alone is insufficient."},
    "conical flask":{"type":"laboratory vessel","features":["wide flat base","sloping walls","narrow neck"],
                     "purpose":"Contain and mix samples","confirm":"Check manufacturer marks and material."},
    "pendulum":{"type":"mechanical experiment","features":["support","suspended bob"],
                 "purpose":"Investigate oscillatory motion","confirm":"Observe movement and suspension geometry."},
    "convex lens":{"type":"optical component","features":["curved optical surfaces"],
                   "purpose":"Converge light under appropriate conditions","confirm":"Test optical behaviour; visible shape alone does not establish focal length."},
    "microscope":{"type":"optical instrument","features":["objective","stage","illumination"],
                  "purpose":"Magnify small structures","confirm":"Inspect optics and calibration."},
    "measuring cylinder":{"type":"graduated vessel","features":["graduated walls","stable base"],
                          "purpose":"Estimate liquid volume","confirm":"Verify graduations and meniscus reading."},
    "resistor":{"type":"electrical component","features":["terminals","resistance markings"],
                "purpose":"Provide electrical resistance","confirm":"Read markings and independently measure resistance in a de-energized circuit."},
}


def object_hypothesis(label, observed_features, *, source="human_annotation"):
    if not isinstance(label,str) or not label.strip() or len(label)>128:
        raise ValueError("Label required")
    if source not in ("human_annotation","external_model"):
        raise ValueError("Unsupported source")
    if not isinstance(observed_features,list) or len(observed_features)>32 or any(
        not isinstance(v,str) or not v.strip() or len(v)>256 for v in observed_features
    ):
        raise ValueError("Provide explicit observed feature descriptions")
    knowledge=OBJECT_KNOWLEDGE.get(label.strip().lower())
    return {"status":"unverified_hypothesis","label":label,"source":source,
            "observed_features":observed_features,"knowledge":knowledge,
            "limitation":"Label supplied, not visually identified by this function. Hidden structure, composition and origin are unproven."}


def rectified_plane_measurement(**kwargs):
    from .perception_calibration import rectified_plane_measurement as measure
    return measure(**kwargs)


def multiview_measurement(**kwargs):
    from .perception_spatial import multiview_measurement as measure
    return measure(**kwargs)


def recognize_image(**kwargs):
    from .perception_recognition import recognize_image as recognize
    return recognize(**kwargs)


OPERATIONS={
    "length_2d":length_2d,"circle_2d":circle_2d,"rectangle_2d":rectangle_2d,
    "distance_3d":distance_3d,"ideal_geometry":ideal_geometry,"image_colour":image_colour,
    "image_outline":image_outline,"acoustic":acoustic,"motion_track":motion_track,
    "sensor_summary":sensor_summary,"object_hypothesis":object_hypothesis,
    "rectified_plane_measurement":rectified_plane_measurement,
    "multiview_measurement":multiview_measurement,"recognize_image":recognize_image,
}


def perceive(operation, payload, *, mode):
    """One shared local boundary used by application adapters, CLI and MCP.

    Exam practice is deliberately denied. This caller-selected mode is not an
    exam security boundary: a supervised app must enforce its own locked mode.
    """
    if mode not in ("learning","professional","exam_practice"):
        raise ValueError("Explicit valid operating mode required")
    if mode=="exam_practice":
        return {"status":"restricted","reason":"Sensory computation is disabled in exam practice."}
    if not isinstance(operation,str) or operation not in OPERATIONS or not isinstance(payload,dict):
        raise ValueError("Unsupported perception operation or payload")
    if mode=="learning" and operation in ("object_hypothesis","ideal_geometry","recognize_image"):
        return {"status":"restricted","reason":"Record observations and derive the conclusion yourself."}
    data=dict(payload)
    if "scale" in data and data["scale"] is not None:
        if not isinstance(data["scale"],dict):
            raise ValueError("Scale must be a reference record")
        data["scale"]=PlanarScale(**data["scale"])
    try:
        result=OPERATIONS[operation](**data)
        json.dumps(result,allow_nan=False)
        return result
    except OverflowError as exc:
        raise ValueError("Measurement exceeds numeric range") from exc


def capabilities():
    """Discover tool interfaces without claiming physical device access."""
    import importlib.util
    np=importlib.util.find_spec("numpy") is not None
    pil=importlib.util.find_spec("PIL") is not None
    return {"operations":{k:{"available":np and pil if k.startswith("image_") or k=="recognize_image" else
                np if k in ("circle_2d","acoustic","rectified_plane_measurement","multiview_measurement") else True} for k in OPERATIONS},
            "capture":{"camera":False,"microphone":False,"depth":False,"external_instruments":False},
            "recognition":{"geometry":np and pil,"semantic_object_model":False,"appearance_model_interface":np and pil,"speech_model":False},
            "note":"Capture adapters supply measurements. This module does not access device hardware."}
