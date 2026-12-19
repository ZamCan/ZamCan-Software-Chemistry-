"""Short English entries suggest a sheet section. Selection remains manual."""
import re
from scm.sheet_model import load_json, predict


def words(text):
    return set(re.findall("[a-z]+", text.lower()))


def suggest(text):
    if not isinstance(text, str) or not 0 < len(text.strip()) <= 200:
        return None
    model = load_json("lcm", "sheet_network.json")
    tokens = words(text)
    known = tokens.intersection(model["vocabulary"])
    if not known or tokens.intersection(model["reject"]):
        return None
    # Reject cross-section signals even if the largest softmax value is high.
    if len({model["anchors"][w] for w in known if w in model["anchors"]}) != 1:
        return None
    scores = predict(model, [int(w in known) for w in model["vocabulary"]])
    if max(scores) < model["threshold"]:
        return None
    return {"section": model["classes"][scores.index(max(scores))],
            "score": max(scores), "execute": False}
