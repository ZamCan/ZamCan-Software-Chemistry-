"""Offline multiphysics surrogate with strict domain and reference checks."""
import json,math
from pathlib import Path
def evaluate(values,model_path=None):
    x=list(values)
    if len(x)!=4 or any(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or not .1<=v<=2 for v in x):
        raise ValueError("Outside validated synthetic input domain")
    a,b,c,d=x
    exact=[a/(a+b),math.exp(-a*b),c/(c+d),1+a*b*.01]
    model=json.loads(Path(model_path or Path(__file__).resolve().parents[1]/"models/zcm_multiphysics_dec02.json").read_text())
    if model["schema"]!=1 or model["activation"]!="relu" or model["domain"]!="synthetic dimensionless reference functions": raise ValueError("Incompatible model")
    for i,(w,bias) in enumerate(zip(model["weights"],model["biases"])):
        x=[sum(v*row[j] for v,row in zip(x,w))+bj for j,bj in enumerate(bias)]
        if i<3: x=[max(0,v) for v in x]
    return {"reference":exact,"prediction":x,"absolute_error":[abs(p-r) for p,r in zip(x,exact)],"evidence":"synthetic surrogate, not experimental evidence"}
