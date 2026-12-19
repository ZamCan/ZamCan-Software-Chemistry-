"""Coverage audit over all extended-profile two-row positive reports, independent of sampling."""
import itertools
from collections import Counter
from zcm.lab_sheet import CATALOG
from scm.sheet_model import check_pattern

if __name__ == '__main__':
    totals = Counter()
    for axis in ("cation","anion"):
        stages = [s for s in CATALOG["stages"] if s["axis"]==axis]
        for a,b in itertools.combinations(stages,2):
            for (_,u),(_,v) in itertools.product(a["options"].values(),b["options"].values()):
                if u and v:
                    target = "conflict" if set(u).isdisjoint(v) else "consistent"
                    score = check_pattern([u,v])
                    totals[target] += 1
                    totals[target+"_errors"] += int((score >= .5) != (target=="conflict"))
    print(dict(totals))
