"""Perspective-corrected planar measurements using a known physical target.

The mapping is a local projective model, not an independently verified
instrument calibration. The caller must establish a common plane and
undistortion; a held-out check point is never used to fit the mapping.
"""
from __future__ import annotations

import math
from .perception import _numpy, _point, _points, number, circle_2d, rectangle_2d


def _cross(a, b, c):
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])


def _inside(p, quad):
    crosses=[_cross(quad[i],quad[(i+1)%4],p) for i in range(4)]
    return min(crosses)>=-1e-8 or max(crosses)<=1e-8


def _normalization(points, np):
    p=np.asarray(points,dtype=float)
    center=p.mean(axis=0)
    rms=float(np.sqrt(np.mean(np.sum((p-center)**2,axis=1))))
    if not math.isfinite(rms) or rms<=1e-12:
        raise ValueError("Degenerate calibration coordinates")
    s=math.sqrt(2)/rms
    T=np.array([[s,0,-s*center[0]],[0,s,-s*center[1]],[0,0,1.]])
    return (p-center)*s,T


def _homography(src,dst):
    np=_numpy()
    a,ta=_normalization(src,np); b,tb=_normalization(dst,np)
    rows=[]
    for (x,y),(u,v) in zip(a,b):
        rows.extend([[-x,-y,-1,0,0,0,u*x,u*y,u],
                     [0,0,0,-x,-y,-1,v*x,v*y,v]])
    try:
        _,s,vh=np.linalg.svd(np.asarray(rows),full_matrices=True)
        # 8 equations for the 8 independent homography parameters.
        if s[-1]<=s[0]*1e-8:
            raise ValueError("Ill-conditioned reference quadrilateral")
        H=np.linalg.solve(tb,vh[-1].reshape(3,3)@ta)
    except np.linalg.LinAlgError as exc:
        raise ValueError("Reference homography could not be solved") from exc
    H/=np.linalg.norm(H)
    if not np.isfinite(H).all():
        raise ValueError("Invalid projective mapping")
    return H


def _project(H,point):
    p=H@[*point,1.]
    if abs(float(p[2]))<1e-12:
        raise ValueError("Point is at projective infinity")
    result=[float(p[0]/p[2]),float(p[1]/p[2])]
    if not all(math.isfinite(x) for x in result):
        raise ValueError("Nonfinite transformed point")
    return result


def rectified_plane_measurement(
    reference_corners_px, reference_size_mm, check_pixel, check_mm,
    points_px, geometry, *, geometry_verified, reference_id,
    max_check_error_mm=1.0,
):
    """Measure length, circle or rectangle within a coplanar reference target.

    Four ordered pixel corners map to (0,0),(w,0),(w,h),(0,h) mm.
    check_pixel/check_mm is an independently measured interior correspondence.
    No extrapolation outside the reference rectangle. Uncertainty is unknown.
    """
    if geometry_verified is not True:
        raise ValueError("Verify camera undistortion and a common physical plane")
    if not isinstance(reference_id,str) or not reference_id.strip() or len(reference_id)>128:
        raise ValueError("Reference identity required")
    quad=_points(reference_corners_px,minimum=4)
    if len(quad)!=4 or any(abs(v)>1e7 for p in quad for v in p):
        raise ValueError("Four bounded ordered reference corners required")
    crosses=[_cross(quad[i],quad[(i+1)%4],quad[(i+2)%4]) for i in range(4)]
    if not (min(crosses)>4 or max(crosses)<-4):
        raise ValueError("Reference must be a sufficiently large convex quadrilateral")
    w,h=(number(v,"reference dimension",positive=True) for v in _point(reference_size_mm))
    limit=number(max_check_error_mm,"check error limit",positive=True)
    if max(w,h)>1e6 or limit>min(w,h)/10:
        raise ValueError("Reference size or check tolerance outside supported bounds")
    cp,cm=_point(check_pixel),_point(check_mm)
    if not _inside(cp,quad) or not (0<cm[0]<w and 0<cm[1]<h):
        raise ValueError("Independent check must be inside the reference")
    if min(math.dist(cp,p) for p in quad)<=1:
        raise ValueError("Independent check must not be a fitted reference corner")
    points=_points(points_px)
    if any(not _inside(p,quad) for p in points):
        raise ValueError("Measurement outside reference; extrapolation is unsupported")
    H=_homography(quad,[(0,0),(w,0),(w,h),(0,h)])
    check_error=math.dist(_project(H,cp),cm)
    if check_error>limit:
        return {"status":"rejected","reason":"Independent reference check failed",
                "check_error_mm":check_error,"check_limit_mm":limit}
    metric=[_project(H,p) for p in points]
    result={"status":"rectified_plane_estimate","reference_id":reference_id,
            "check_error_mm":check_error,"check_limit_mm":limit,
            "uncertainty":None,
            "limitation":"Held-out check residual is not measurement uncertainty. Assumes undistorted coplanar coordinates, correct reference dimensions and no extrapolation."}
    if geometry=="length":
        if len(metric)!=2 or math.dist(*metric)<=0:
            raise ValueError("Two distinct measurement points required")
        result.update(geometry="length",length_mm=math.dist(*metric))
    elif geometry=="circle":
        fit=circle_2d(metric)
        if fit.get("status")=="rejected":
            return {"status":"rejected","reason":fit["reason"],"check_error_mm":check_error}
        result.update(geometry="circle",diameter_mm=fit["diameter"]["value"],
                      center_mm=fit["center_px"],radial_rms_mm=fit["radial_rms_px"])
    elif geometry=="rectangle":
        fit=rectangle_2d(metric)
        if fit.get("status")=="rejected":
            return {"status":"rejected","reason":fit["reason"],"check_error_mm":check_error}
        result.update(geometry=fit["shape"].replace("_image_outline","").replace("_outline",""),
                      width_mm=fit["width"]["value"],height_mm=fit["height"]["value"],
                      area_mm2=fit["projected_area"]["value"])
    else:
        raise ValueError("Geometry must be length, circle, or rectangle")
    return result
