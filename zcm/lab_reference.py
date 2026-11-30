"""Deterministic scientific reference operations, independent of neural models."""
import math

def positive(*values):
    if not all(math.isfinite(x) and x>0 for x in values):
        raise ValueError("Positive finite quantities required")

def molarity(moles, litres):
    positive(litres)
    if not math.isfinite(moles) or moles<0: raise ValueError("Invalid amount")
    return moles/litres

def decay(initial, elapsed, half_life):
    positive(half_life)
    if not all(math.isfinite(x) and x>=0 for x in (initial,elapsed)): raise ValueError("Invalid decay inputs")
    return initial*2**(-elapsed/half_life)

def dna_properties(sequence):
    s=sequence.upper()
    if not s or any(c not in "ACGT" for c in s): raise ValueError("Unambiguous DNA required")
    return {"length":len(s),"gc_fraction":(s.count("G")+s.count("C"))/len(s),"reverse_complement":s.translate(str.maketrans("ACGT","TGCA"))[::-1],"coding_strand_rna":s.replace("T","U")}

def photon_energy(wavelength_m):
    positive(wavelength_m)
    return 6.62607015e-34*299792458/wavelength_m
