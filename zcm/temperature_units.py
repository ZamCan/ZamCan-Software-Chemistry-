"""Explicit absolute versus interval temperature conversion.
Reference: NIST SP 330 (2019), https://www.nist.gov/pml/special-publication-330
"""
import math
def kelvin(value, unit, kind):
    if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value):
        raise ValueError("Finite numeric temperature required")
    if kind not in ("absolute","interval"):
        raise ValueError("Clarify absolute temperature or interval")
    if unit not in ("K","degC","°C"):
        raise ValueError("Explicit supported unit required")
    result=value+273.15 if kind=="absolute" and unit!="K" else value
    if not math.isfinite(result) or (kind=="absolute" and result<0):
        raise ValueError("Invalid thermodynamic temperature")
    return result
