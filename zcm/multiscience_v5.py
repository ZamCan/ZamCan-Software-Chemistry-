"""Portable V5 inference, restricted to the synthetic training domain."""
import json, math
from pathlib import Path
def predict(a,b,c,model_path=None):
    x=[a,b,c]
    if not all(math.isfinite(v) and .1<=v<=1 for v in x):
        return {"status":"outside_training_domain","prediction":None}
    p=Path(model_path) if model_path else Path(__file__).resolve().parents[1]/"models/zcm_multiscience_v5.json"
    m=json.loads(p.read_text())
    if m["schema"]!=1 or m["activation"]!="relu" or m["domain"]!="synthetic normalized electrical optics enzyme decay": raise ValueError("Unsupported checkpoint")
    for i,(w,bias) in enumerate(zip(m["weights"],m["biases"])):
        x=[sum(v*w[k][j] for k,v in enumerate(x))+q for j,q in enumerate(bias)]
        if i<len(m["weights"])-1: x=[max(0,v) for v in x]
    return {"status":"synthetic_prediction","prediction":x,"reference":[a/b,-math.log10(c),a*c/(b+c),2**(-a/b)],"test_mae":m["test_mae"]}
