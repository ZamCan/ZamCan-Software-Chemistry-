"""Conservative safety triage for reported observations; not a certified detector."""
from dataclasses import dataclass
@dataclass(frozen=True)
class HazardSignal:
    kind: str
    source: str
    confidence: float
    def __post_init__(self):
        if not self.source.strip() or not 0<=self.confidence<=1:
            raise ValueError("Invalid signal")
RULES={
 "exposed_live_conductor":("electrical","Avoid contact; isolate area and seek qualified electrical assistance."),
 "smoke":("fire","Move to safety and contact emergency services if fire is suspected."),
 "fire":("fire","Evacuate and contact emergency services."),
 "chemical_spill":("chemical","Avoid contact; isolate area and consult the applicable safety data sheet and trained personnel."),
 "suspicious_object":("security","Do not touch or investigate; move away and notify appropriate authorities."),
 "gas_alarm":("exposure","Leave the affected area and follow emergency procedures."),
 "biological_exposure":("biological","Avoid further exposure and follow institutional biosafety procedures.")
}
def assess(signals):
    alerts=[]
    for s in signals:
        if s.kind in RULES:
            domain,action=RULES[s.kind]
            alerts.append({"domain":domain,"reported_signal":s.kind,"source":s.source,"reported_confidence":s.confidence,"action":action,"status":"potential_hazard"})
    return {"alerts":alerts,"status":"potential_hazard" if alerts else "undetermined","safe_confirmed":False,"limitations":["Reported observations are not independently verified","Absence of alerts does not establish safety","Chemical names and ordinary circuits alone do not establish explosive hazards"],"policy":{"allowed":"education, prevention, emergency response, safety data interpretation","excluded":"weapon construction, optimization, concealment or hazardous operational guidance"}}
