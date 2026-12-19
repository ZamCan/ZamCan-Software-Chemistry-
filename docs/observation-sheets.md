# Observation sheets • December 19, 2026

Use `from zcm.lab_sheet import assess_sheet` or `Runtime.qualitative_sheet`.
The legacy two-row recorder remains available for older callers. Its general colour
associations differ from this bounded CSEE profile.

```python
from zcm.lab_sheet import assess_sheet
r = assess_sheet({"texture":"powder", "appearance":"blue", "flame":"blue_green",
                  "hydroxide":"blue", "ammonia_excess":"deep_blue", "barium":"white"})
assert r["cation"]["consistent"] == ["Cu"] and r["status"] == "unconfirmed"
assert assess_sheet({"hydroxide_excess":"clear"})["cation"]["consistent"] == ["Pb","Zn"]
assert assess_sheet({"appearance":"blue","flame":"yellow"})["review_required"]
```

## Scope and sources

The catalogue is an original selection of observation labels and candidate relationships.
The default profile covers the eight cations and five anions in the
[NECTA CSEE guide, second edition, sections A–D](https://www.necta.go.tz/publications/Approved%20Exam%20Guides/QUALITATIVE_ANALYSIS_FOR_CSEE.pdf).
The optional extended profile adds seven ions from [Cambridge 0620 specimen, pp. 9–10](https://www.cambridgeinternational.org/images/415933-2020-specimen-paper-5.pdf#page=9).
The profiles cover a subset of observations. They have no exam approval. Record existing
classroom observations only. No sampling or laboratory procedures are provided.

Within each ion type, matching rows narrow the list by intersection. Disjoint evidence
preserves all candidates for review. Neutral, negative and missing values remain distinct
and have no exclusion power. Appearance is a weak clue. Reagent and excess observations
share one family. Interferences, concentration, mixtures, hydration and sample history
can change the result. Even agreement does not determine the salt. No model can enter
observations, authorize calculations or certify identity.

## Training and evaluation

On Python 3.12 with the dependencies in training/requirements-sheets.txt, from the repository root run

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m training.train_sheets
python -m training.audit_sheet_pairs
python -m pytest tests/test_lab_sheet.py tests/test_qualitative_evidence.py
```

Both small ReLU networks use seed 191226. Rounded JSON weights support standard-library
inference and offline mobile use. See training/sheet_report.json for exact partitions and failures.

* LCM suggests one of nine navigation destinations from English keywords. The phrases are
  authored examples. An explicit ambiguity guard rejects mixed topics, missing anchors
  and selected uncertain terms. The held-out phrases have distinct binary vectors from training
  but share vocabulary. Of 45 prompts, 42 routed correctly and three abstained. A constant
  class got five right. None of 15 hand-built rejection probes produced a suggestion.
* SCM learned to flag inconsistent categorical support from 48,000 simulated records.
  Features are row and distinct-ion counts and six largest support counts. Labels come from
  the set rule. Splitting by distinct vectors held out 475 patterns, including just six
  consistent patterns. The model agreed on 475. Always flagging conflict would score 469.
  The separate coverage audit of all 859 positive two-row combinations agreed on 177
  compatible and 682 conflicting cases. This audit overlaps training and measures only
  rule reproduction. Model outputs are uncalibrated scores. The deterministic rule is authoritative.

These weights add task-specific capabilities alongside the existing models. They use no student
records or measured specimens. Independent, anonymized teacher-reviewed samples with known
identities and separate schools or batches are needed to assess real-world performance.
