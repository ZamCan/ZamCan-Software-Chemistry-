"""Fail-closed scientific intent dispatch. Classifier output is advisory."""
def authorize(intent, parameters, confirmed=False):
    schemas={"temperature_to_kelvin":{"temperature","kind"},"molarity":{"moles","litres"},"first_order_decay":{"initial","half_life","time"},"photon_energy":{"wavelength_m"},"dna_sequence":{"sequence"}}
    if intent not in schemas:
        return {"status":"unsupported_or_review_required","execute":False}
    if not isinstance(parameters,dict) or set(parameters)!=schemas[intent]:
        return {"status":"clarification_required","execute":False,"required":sorted(schemas[intent])}
    if confirmed is not True:
        return {"status":"confirmation_required","execute":False}
    return {"status":"authorized_for_validation","execute":True,"intent":intent,"parameters":dict(parameters)}
