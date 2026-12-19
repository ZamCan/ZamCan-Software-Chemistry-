"""Rebuild the two small observation assistants from the repository root."""
import json
import platform
import random
from collections import Counter
from pathlib import Path
import numpy as np
import sklearn
from sklearn.neural_network import MLPClassifier
from sklearn.model_selection import train_test_split

from lcm.sheet_router import words, suggest
from scm.sheet_model import evidence_vector, predict, load_json

ROOT = Path(__file__).resolve().parents[1]
SEED = 191226
report = {"seed": SEED, "python": platform.python_version(), "numpy": np.__version__,
          "sklearn": sklearn.__version__}


def train(package, x, y, width, extra):
    f = MLPClassifier(hidden_layer_sizes=(width,), random_state=SEED, solver="lbfgs",
                      alpha=.01, max_iter=1500, tol=1.e-7)
    f.fit(x, y)
    model = {**extra, "schema":1, "classes":f.classes_.tolist(),
             "weights":[w.round(7).tolist() for w in f.coefs_],
             "biases":[b.round(7).tolist() for b in f.intercepts_]}
    (ROOT / package / "sheet_network.json").write_text(json.dumps(model, separators=(',',':'))+'\n')
    load_json.cache_clear()
    return model


def language():
    corpus = json.loads((ROOT / "training/sheet_phrases.json").read_text())
    base, hold = [{s:k for k,v in corpus.items() for s in v[i].split("|")} for i in (0,1)]
    assert not base.keys() & hold.keys()
    vocab = sorted({word for s in base for word in words(s)})
    # Only high-specificity vocabulary can authorize a suggestion.
    generic = set("white green red blue golden deep brown clear record test result excess observation "
                  "colour sample solution initial solid precipitate sodium mean of in the check ion "
                  "aqueous volume reading identify readings experiment practical test".split())
    anchors = {}
    for w in vocab:
        targets = {k for s,k in base.items() if w in words(s)}
        if len(targets)==1 and w not in generic:
            anchors[w] = targets.pop()
    phrases = dict(base)
    for word, label in anchors.items():
        phrases[word] = label
    encode = lambda s: tuple(int(w in words(s)) for w in vocab)
    # Hold out whole feature groups, even when two phrases have different spelling.
    data = {encode(s):y for s,y in phrases.items()}
    test_vectors = {encode(s) for s in hold}
    training = {k:v for k,v in data.items() if k not in test_vectors}
    model=train("lcm", list(training), list(training.values()), 18,
                {"vocabulary":vocab, "anchors":anchors, "threshold":.64,
                 "reject":"or versus not unsure uncertain possibly maybe confused either".split()})
    ood = ["blue", "no result", "guess this salt", "sodium", "not a flame",
           "white precipitate", "flame or titre", "ammonia naoh", "pendulum burette",
           "25 ml", "initial", "maybe water", "load a file", "unidentified", "unknown powder or gas"]
    correct = accepted = 0
    errors = []
    for s,y in hold.items():
        p = suggest(s)
        accepted += bool(p)
        correct += bool(p and p["section"]==y)
        if not p or p["section"]!=y:
            errors.append([s,y,p])
        expected = predict(model, encode(s))
        if p:
            assert abs(max(expected)-p["score"]) < 1e-7
    report["lcm"] = dict(train_unique_vectors=len(training), hold_phrases=len(hold),
                         hold_vectors=len(test_vectors), accepted=accepted, correct=correct,
                         errors=errors, baseline_correct=max(Counter(hold.values()).values()),
                         hand_challenges=len(ood), unsafe_suggestions=[s for s in ood if suggest(s)])


def chemistry():
    rng = random.Random(SEED)
    stages = load_json("scm", "sheet_catalog.json")["stages"]
    patterns = {}
    frequencies = Counter()
    for axis in ("cation", "anion"):
        groups = [[set(v) for _,v in s["options"].values() if v] for s in stages if s["axis"]==axis]
        for _ in range(24000):
            n = rng.randint(2, min(12,len(groups)))
            rows = [rng.choice(g) for g in rng.sample(groups,n)]
            label = int(not set.intersection(*rows))
            vec = tuple(evidence_vector(rows))
            assert patterns.setdefault(vec,label) == label
            frequencies[vec] += 1
    x = list(patterns)
    a,b=train_test_split(x, test_size=.25, random_state=SEED, stratify=list(patterns.values()))
    assert set(a).isdisjoint(b)
    # Balance training classes using only the training partition.
    by_class = [[v for v in a if patterns[v]==c] for c in (0,1)]
    train_x = [v for group in by_class for v in rng.choices(group,k=len(a)*2)]
    model = train("scm",train_x,[patterns[v] for v in train_x],12,{"task":"review","max_rows":12})
    matrix = [[0,0],[0,0]]
    for vec in b:
        matrix[patterns[vec]][int(predict(model,vec)>=.5)]+=1
    report["scm"] = dict(generated_records=sum(frequencies.values()), train_patterns=len(a),
                         hold_patterns=len(b), hold_agreements=matrix[0][0]+matrix[1][1],
                         majority_baseline=max(sum(row) for row in matrix), matrix=matrix,
                         hold_records=sum(frequencies[v] for v in b),
                         hold_record_errors=sum(frequencies[v] for v in b
                                                if int(predict(model,v)>=.5)!=patterns[v]))


if __name__ == "__main__":
    language()
    chemistry()
    output=json.dumps(report,indent=2)
    (ROOT/"training/sheet_report.json").write_text(output+'\n')
    print(output)
