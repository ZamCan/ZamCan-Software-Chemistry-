"""Scientific measurement and sensory reasoning primitives."""
import math
def finite(*xs):
    if not all(math.isfinite(x) for x in xs): raise ValueError("Finite inputs required")
def measurement_summary(values):
    import statistics
    xs=list(values)
    if len(xs)<2: raise ValueError("At least two measurements required")
    finite(*xs)
    return {"mean":statistics.mean(xs),"sample_sd":statistics.stdev(xs),"standard_error":statistics.stdev(xs)/math.sqrt(len(xs)),"count":len(xs),"limitations":"Repeatability only; systematic uncertainty excluded"}
def ohms_law(voltage,resistance):
    finite(voltage,resistance)
    if resistance<=0: raise ValueError("Positive resistance required")
    return {"current_a":voltage/resistance,"power_w":voltage**2/resistance,"assumption":"Ideal resistive circuit; not a safety certification"}
def absorbance(transmittance):
    finite(transmittance)
    if not 0<transmittance<=1: raise ValueError("Transmittance fraction must be in (0,1]")
    return -math.log10(transmittance)
def enzyme_rate(substrate, vmax, km):
    finite(substrate,vmax,km)
    if substrate<0 or vmax<0 or km<=0: raise ValueError("Invalid kinetic parameters")
    return vmax*substrate/(km+substrate)
