"""Explicit-unit scientific dispatch; no inference of missing units."""
import math
from zcm.temperature_units import kelvin
from zcm.lab_reference import molarity, decay, photon_energy, dna_properties
from zcm.lcm_guard import authorize
UNITS={"moles":{"mol":1,"mmol":.001},"litres":{"L":1,"mL":.001},"wavelength_m":{"m":1,"nm":1e-9,"um":1e-6},"time":{"s":1,"min":60,"h":3600,"d":86400},"half_life":{"s":1,"min":60,"h":3600,"d":86400},"initial":{"1":1}}
def dispatch(intent,parameters,confirmed=False):
    gate=authorize(intent,parameters,confirmed)
    if not gate["execute"]: return gate
    try:
        if intent=="temperature_to_kelvin":
            t=parameters["temperature"]
            result=kelvin(t["value"],t["unit"],parameters["kind"])
            return {"status":"computed","result":result,"unit":"K","kind":parameters["kind"],"evidence":"deterministic calculation, not experimental evidence"}
        p={}
        for k,v in parameters.items():
            if k=="sequence":
                if not isinstance(v,str): raise ValueError("Sequence required")
                p[k]=v
            else:
                n=v["value"]
                if isinstance(n,bool) or not isinstance(n,(int,float)) or not math.isfinite(n): raise ValueError("Finite number required")
                p[k]=n*UNITS[k][v["unit"]]
        if intent=="molarity": result,unit=molarity(p["moles"],p["litres"]),"mol/L"
        elif intent=="first_order_decay": result,unit=decay(p["initial"],p["time"],p["half_life"]),"1"
        elif intent=="photon_energy": result,unit=photon_energy(p["wavelength_m"]),"J"
        else: result,unit=dna_properties(p["sequence"]),None
        if isinstance(result,(int,float)) and not math.isfinite(result): raise ValueError("Nonfinite result")
        return {"status":"computed","result":result,"unit":unit,"evidence":"deterministic calculation, not experimental evidence"}
    except (ValueError,TypeError,KeyError,OverflowError):
        return {"status":"invalid_or_missing_units","execute":False}
