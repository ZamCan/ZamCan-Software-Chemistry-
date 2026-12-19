"""Offline inference for numeric advisory models. No pickle or training dependency."""
import json
import math
from functools import lru_cache
from importlib.resources import files


@lru_cache
def load_json(package, name):
    return json.loads(files(package).joinpath(name).read_text(encoding="utf8"))


def predict(model, vector):
    if model["schema"] != 1 or len(vector) != len(model["weights"][0]):
        raise ValueError("Incompatible model")
    for i, (layer, biases) in enumerate(zip(model["weights"], model["biases"], strict=True)):
        vector = [b + math.fsum(x * row[j] for x, row in zip(vector, layer, strict=True))
                  for j, b in enumerate(biases)]
        if i == 0:
            vector = [max(0., v) for v in vector]
    if len(vector) == 1:
        return 1. / (1. + math.exp(-max(-60., min(60., vector[0]))))
    top = max(vector)
    scores = [math.exp(v - top) for v in vector]
    return [v / sum(scores) for v in scores]


def evidence_vector(rows):
    """Permutation invariant ion supports. The independent oracle uses set intersections."""
    counts = {}
    for row in rows:
        for ion in row:
            counts[ion] = counts.get(ion, 0) + 1
    return [len(rows) / 12., len(counts) / 12.] + [
        v / 12. for v in (sorted(counts.values(), reverse=True) + [0] * 6)[:6]
    ]


def check_pattern(rows):
    if len(rows) < 2 or len(rows) > 12:
        return None
    return predict(load_json("scm", "sheet_network.json"), evidence_vector(rows))
