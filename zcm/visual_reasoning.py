"""Evidence-aware visual observation reasoning; not a trained image classifier."""
from dataclasses import dataclass
@dataclass(frozen=True)
class Observation:
    feature: str
    source: str
    confidence: float
    def __post_init__(self):
        if not self.feature.strip() or not self.source.strip() or not 0<=self.confidence<=1:
            raise ValueError("Invalid observation")
def reason(observations):
    items=list(observations)
    features={o.feature for o in items if o.confidence>=0.8}
    hypotheses=[]
    if "cloudiness" in features or "solid_in_liquid" in features:
        hypotheses.append({"hypothesis":"Suspended solid or precipitate may be present","alternatives":["Contamination","Emulsion","Pre-existing particles"],"required_evidence":["Reagent identity","Blank control","Independent confirmation"]})
    if "colour_change" in features:
        hypotheses.append({"hypothesis":"Optical properties changed","alternatives":["Dilution","Lighting change","Chemical transformation"],"required_evidence":["Controlled illumination","Initial and final conditions"]})
    return {"observations":[vars(o) for o in items],"hypotheses":hypotheses,"status":"unverified","chemical_identity":None,"limitations":["Image appearance alone cannot establish chemical identity","Confidence is supplied by the observer, not calibrated model probability"]}
