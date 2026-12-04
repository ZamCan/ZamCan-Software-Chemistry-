# 2026-12-04 benchmark review

Source: Deepnote project cb0dc38d-0144-493f-8713-28d715ada702, lcm_retrained_dec02_metrics.json and zcm_science_batch1/benchmark_metrics.json and coverage_ledger.json, inspected 2026-12-04.

LCM: 351 training rows, 135 grouped test rows, grouped accuracy 1.0, independent synthetic challenge accuracy 0.85185185, macro F1 0.83648019. Ambiguous F1 0.6; unsupported F1 0.5. Synthetic template leakage precludes real-world claims. Keep classifier advisory and deterministic guard authoritative.

SCM ESOL: 1128 records; 1009 train, 119 test; ridge MAE 0.86984738 and RF MAE 0.65609005 log10 mol/L. RF R2 0.78877623. Reported test_scaffolds=269 equals total unique scaffolds and exceeds test rows; audit split manifest before claiming scaffold disjointness. Dataset-specific license unresolved; do not redistribute raw CSV. No external assay validation or calibrated intervals.

Next: verify scaffold membership and disjointness, evaluate ambiguity and unsupported intents on new independent examples, test explicit unit rejection and lab capacity/small-angle guards. No new training or execution tests are claimed by this review.
