"""Deterministic laboratory recording; no inference of missing measurements."""
import math
def titration(trials, selected, tolerance, titrant_molarity, analyte_ml, analyte_coefficient, titrant_coefficient):
    def number(x):
        if isinstance(x,bool) or not isinstance(x,(int,float)) or not math.isfinite(x): raise ValueError("Finite numeric measurement required")
        return x
    titres=[]
    for initial,final in trials:
        initial,final=number(initial),number(final)
        if initial<0 or final<=initial: raise ValueError("Invalid burette readings")
        titres.append(final-initial)
    if len(selected)<2 or len(set(selected))!=len(selected) or any(type(i)!=int or not 0<=i<len(titres) for i in selected): raise ValueError("Select distinct valid trials")
    t=[titres[i] for i in selected]
    if number(tolerance)<0 or max(t)-min(t)>tolerance+1e-12: raise ValueError("Selected titres not concordant")
    if any(number(x)<=0 for x in (titrant_molarity,analyte_ml,analyte_coefficient,titrant_coefficient)): raise ValueError("Positive quantities required")
    mean=math.fsum(t)/len(t)
    return {"titres_ml":titres,"selected":list(selected),"mean_ml":mean,"analyte_mol_L":titrant_molarity*mean/analyte_ml*analyte_coefficient/titrant_coefficient,"evidence":"calculation from user measurements"}
def pendulum(length_m, elapsed_s, oscillations):
    if type(oscillations)!=int or oscillations<=0 or any(isinstance(x,bool) or not math.isfinite(x) or x<=0 for x in (length_m,elapsed_s)): raise ValueError("Invalid measurements")
    period=elapsed_s/oscillations
    return {"period_s":period,"period_squared_s2":period**2,"g_m_s2":4*math.pi**2*length_m/period**2,"assumption":"small-angle ideal pendulum"}
