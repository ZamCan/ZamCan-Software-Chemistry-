"""Selectable qualitative observations; illustrative, non-exhaustive reference rules."""
RULES={"appearance":{"blue":{"Cu2+","Co2+"},"green":{"Fe2+","Ni2+","Cu2+"}},"flame":{"blue_green":{"Cu2+"},"yellow":{"Na+"},"lilac":{"K+"},"brick_red":{"Ca2+"}}}
def assess(observations):
    recorded=[]; matches={}
    for stage,value in observations.items():
        if stage not in RULES: raise ValueError("Unsupported observation stage")
        if value in ("uncertain","not_tested","other"):
            recorded.append({"stage":stage,"observation":value});continue
        if value not in RULES[stage]: raise ValueError("Unsupported observation")
        recorded.append({"stage":stage,"observation":value})
        for ion in RULES[stage][value]: matches.setdefault(ion,[]).append(stage)
    return {"observations":recorded,"candidates":[{"ion":ion,"support":stages} for ion,stages in sorted(matches.items(),key=lambda x:(-len(x[1]),x[0]))],"status":"unconfirmed","limitations":["Illustrative non-exhaustive rules","No anion or salt identity established","Independent confirmation required"]}
