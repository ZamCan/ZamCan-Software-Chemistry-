"""Student-owned observation records. Models can neither add observations nor confirm ions."""
from lcm.sheet_router import suggest
from scm.sheet_model import check_pattern, load_json

CATALOG = load_json("scm", "sheet_catalog.json")
SKIP = {"not_tested":"Not tested", "uncertain":"Uncertain", "other":"Other observation"}


def assess_sheet(observations, *, extended=False, query=None):
    if not isinstance(observations, dict) or type(extended) is not bool:
        raise ValueError("Expected keyed observations and a boolean profile")
    stages = {s["id"]: s for s in CATALOG["stages"] if extended or s["source"] != "INT"}
    if not observations.keys() <= stages.keys():
        raise ValueError("Unsupported experiment")
    rows = []
    for key, stage in stages.items():
        code = observations.get(key, "not_tested")
        if not isinstance(code, str):
            raise ValueError("Expected observation code")
        if code in SKIP:
            label, ions = SKIP[code], []
        elif code in stage["options"]:
            label, ions = stage["options"][code]
            if not extended and ions:
                ions = [ion for ion in ions if ion not in CATALOG["extension"]]
                if not ions:
                    raise ValueError("Observation outside profile")
        else:
            raise ValueError("Unsupported observation")
        rows.append(dict(id=key, experiment=stage["title"], observation=label, code=code,
                         inference=ions, hint=stage["hint"], group=stage["group"],
                         axis=stage["axis"], source=stage["source"]))
    result = {"version": CATALOG["version"], "rows": rows, "status": "unconfirmed",
              "sources": CATALOG["sources"], "extended": extended, "review_required": False,
              "suggestion": suggest(query) if query is not None else None}
    for axis in ("cation", "anion"):
        supported = [r for r in rows if r["axis"] == axis and r["inference"]]
        sets = [set(r["inference"]) for r in supported]
        common = set.intersection(*sets) if sets else set()
        conflict = bool(sets and not common)
        result["review_required"] |= conflict
        result[axis] = {
            "consistent": sorted(common), "conflict": conflict,
            "evidence": {ion:[r["id"] for r in supported if ion in r["inference"]]
                         for ion in sorted(set().union(*sets))},
            "test_families": len({r["group"] for r in supported if not r["hint"]}),
            "model_review_score": check_pattern(sets)
        }
    return result
