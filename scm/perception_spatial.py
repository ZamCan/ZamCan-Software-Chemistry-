"""Calibrated multiview geometry from explicit matched image observations.

World coordinates and camera translations are in mm. Camera rotations map
world coordinates into camera coordinates. Correspondences are supplied by
the caller; there is no automatic feature matching or pose estimation.
"""
from __future__ import annotations

import math
from .perception import _numpy, _point, number

MAX_VIEWS=8
MAX_TRACKS=256


def _camera(view, np):
    fields={"view_id","intrinsics","rotation_world_to_camera","translation_mm","pixels"}
    if not isinstance(view,dict) or set(view)!=fields:
        raise ValueError("Each view requires an ID, intrinsics, rotation, translation and pixels")
    name=view["view_id"]
    if not isinstance(name,str) or not name.strip() or len(name)>128:
        raise ValueError("Nonempty view identity required")
    k=view["intrinsics"]
    if not isinstance(k,dict) or set(k)!={"fx","fy","cx","cy"}:
        raise ValueError("Intrinsics require fx, fy, cx and cy")
    fx,fy=(number(k[v],v,positive=True) for v in ("fx","fy"))
    cx,cy=(number(k[v],v) for v in ("cx","cy"))
    if (min(fx,fy)<1 or max(fx,fy,abs(cx),abs(cy))>1e7):
        raise ValueError("Intrinsics outside supported numeric range")
    raw_r=view["rotation_world_to_camera"]
    if not isinstance(raw_r,(tuple,list)) or len(raw_r)!=3:
        raise ValueError("Rotation must be a 3x3 matrix")
    R=np.array([_point(row,3) for row in raw_r])
    if not np.allclose(R.T@R,np.eye(3),rtol=0,atol=1e-5) or abs(np.linalg.det(R)-1)>1e-5:
        raise ValueError("Rotation must be a proper orthonormal rotation")
    t=np.asarray(_point(view["translation_mm"],3))
    center=-R.T@t
    if np.max(np.abs(center))>1e7:
        raise ValueError("Camera center outside numeric range")
    points=view["pixels"]
    if not isinstance(points,(tuple,list)) or not 1<=len(points)<=MAX_TRACKS:
        raise ValueError("Each view must contain 1 to 256 matched points")
    pixels=[_point(p) for p in points]
    if any(abs(v)>1e7 for p in pixels for v in p):
        raise ValueError("Pixel coordinates outside numeric range")
    return name,(fx,fy,cx,cy),R,t,center,pixels


def _triangulate(cameras,index,np,min_parallax,max_error):
    rays=[]
    for _,(fx,fy,cx,cy),R,_,C,pixels in cameras:
        x,y=pixels[index]
        d=R.T@np.array([(x-cx)/fx,(y-cy)/fy,1.])
        d=d/np.linalg.norm(d)
        rays.append((C,d))
    angles=[math.degrees(math.acos(float(np.clip(abs(a@b),0,1))))
            for i,(_,a) in enumerate(rays) for _,b in rays[i+1:]]
    max_angle=max(angles)
    if max_angle<min_parallax:
        return {"status":"rejected","reason":"Insufficient triangulation parallax",
                "parallax_deg":max_angle}
    A=np.zeros((3,3)); b=np.zeros(3)
    for C,d in rays:
        orth=np.eye(3)-np.outer(d,d)
        A+=orth; b+=orth@C
    cond=float(np.linalg.cond(A))
    if not math.isfinite(cond) or cond>1e8:
        return {"status":"rejected","reason":"Ill-conditioned ray intersection"}
    try:
        X=np.linalg.solve(A,b)
    except np.linalg.LinAlgError:
        return {"status":"rejected","reason":"Ray intersection could not be solved"}
    if not np.isfinite(X).all() or np.max(np.abs(X))>1e8:
        return {"status":"rejected","reason":"Reconstructed point out of range"}
    errors=[]
    for name,(fx,fy,cx,cy),R,t,_,pixels in cameras:
        p=R@X+t
        if p[2]<=1e-8:
            return {"status":"rejected","reason":"Point lies behind at least one camera"}
        projected=(fx*p[0]/p[2]+cx,fy*p[1]/p[2]+cy)
        errors.append(float(math.dist(projected,pixels[index])))
    worst=max(errors)
    if worst>max_error:
        return {"status":"rejected","reason":"Reprojection error exceeds limit",
                "max_reprojection_error_px":worst,"parallax_deg":max_angle}
    return {"status":"triangulated_estimate","point_world_mm":X.tolist(),
            "max_reprojection_error_px":worst,
            "rms_reprojection_error_px":math.sqrt(sum(e*e for e in errors)/len(errors)),
            "parallax_deg":max_angle,"uncertainty":None}


def multiview_measurement(views,geometry,*,calibration_id,geometry_verified,min_parallax_deg=1.,max_reprojection_error_px=2.):
    """Triangulate corresponding points; reject unreliable or unscaled poses.

    All pixels must be undistorted and time-aligned for a static scene. Poses
    must be metrically scaled, independently calibrated in the same frame.
    A bounding box describes sampled points only, not hidden object geometry.
    """
    if geometry_verified is not True:
        raise ValueError("Verify undistortion, metric camera poses, correspondences and static scene")
    if not isinstance(calibration_id,str) or not calibration_id.strip() or len(calibration_id)>128:
        raise ValueError("Calibration identity required")
    if geometry not in ("points","length","sample_bounds"):
        raise ValueError("Geometry must be points, length or sample_bounds")
    min_angle=number(min_parallax_deg,"minimum parallax",positive=True)
    max_error=number(max_reprojection_error_px,"reprojection limit",positive=True)
    if not 1<=min_angle<=45 or not .01<=max_error<=10:
        raise ValueError("Parallax and reprojection thresholds outside supported range")
    if not isinstance(views,(list,tuple)) or not 2<=len(views)<=MAX_VIEWS:
        raise ValueError("Two to eight calibrated views required")
    np=_numpy()
    cameras=[_camera(v,np) for v in views]
    if len({c[0] for c in cameras})!=len(cameras):
        raise ValueError("View IDs must be unique")
    count=len(cameras[0][-1])
    if any(len(c[-1])!=count for c in cameras):
        raise ValueError("Views must contain equally ordered matched points")
    if geometry=="length" and count!=2:
        raise ValueError("Length needs exactly two matched points")
    if geometry=="sample_bounds" and count<3:
        raise ValueError("Sample bounds need at least three matched points")
    if max(math.dist(a[4],b[4]) for i,a in enumerate(cameras) for b in cameras[i+1:])<=1e-6:
        return {"status":"rejected","reason":"No metric camera baseline"}
    results=[_triangulate(cameras,i,np,min_angle,max_error) for i in range(count)]
    out={"status":"multiview_estimate","geometry":geometry,"calibration_id":calibration_id,
         "points":results,"uncertainty":None,
         "limitation":"Supplied metric poses and matched observations only. Reprojection residual is not measurement uncertainty or proof of complete object shape."}
    if any(r["status"]!="triangulated_estimate" for r in results):
        out["status"]="rejected";out["reason"]="At least one matched point failed; no aggregate measurement issued"
        return out
    xyz=np.array([r["point_world_mm"] for r in results])
    if geometry=="length":
        length=math.dist(*xyz)
        if length<=1e-8:
            return {**out,"status":"rejected","reason":"Indistinguishable endpoints"}
        out["length_mm"]=length
    elif geometry=="sample_bounds":
        out["sample_bounds_mm"]={"min":xyz.min(axis=0).tolist(),"max":xyz.max(axis=0).tolist(),
                                 "extent":np.ptp(xyz,axis=0).tolist()}
    return out
