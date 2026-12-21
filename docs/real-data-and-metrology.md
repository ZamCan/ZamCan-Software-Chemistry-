# Real-data and physical validation pilot

No physical capture dataset, rights release or calibrated physical instrument
was supplied in this engineering stage. Do not relabel generated fixtures as
real data or treat this intake check as independent scientific validation.

## Data intake
Install the perception extra. Keep actual capture files and rights records out
of public repositories. Obtain permission from device/lab owners and individuals,
exclude faces and personal information, and use non-sensitive apparatus or
specimens whose identity can be independently established. Never infer a salt's
identity, composition or biological species from appearance alone.

Make a JSON array of records: each contains `path` (relative to local data root),
`sha256` (lowercase digest of bytes), `label` (known appearance class, or null for
unknown), `specimen_id` (physical object group), `session_id` (acquisition event
group), `device_id` (pseudonymous identifier), `rights_reference` (private
authorization identifier), `ground_truth_reference` (private independent
annotation/test record identifier), `data_kind` ("real"), and `split` ("train",
"validation", "test"). No personal identifiers in the manifest. Split by specimens
and capture session before preprocessing; require a fresh device in test. Freeze
test before model tuning. Inspect similar images manually for near duplicates.

    python -m zcm.real_data_preflight ./private-data ./manifest.json --confirm-authorized-data

The validator checks bytes, image safety limits, exact decoded duplicates, grouped
splits, all known classes in each split, unknown validation/test and a held-out
device. Its minimum group count is a pilot floor, not an adequate statistical sample.
The Stage 3 prototype trainer accepts at most 128 images; use a separately frozen
pilot subset of train and validation, adjusted for the trainer's byte budget,
then evaluate the locked model on the untouched test only. No test feedback
may be used for choosing thresholds. Report per-class precision/recall,
coverage, unknown false acceptance, abstention, device/lighting/subgroup breakdown,
sample counts and uncertainty intervals. Do not promote automatically.

## Physical measurement
A trained adult operator should safely measure ordinary geometric targets with
an independent calibrated reference (ruler/caliper or frequency reference).
At minimum run three distinct reference values, three accepted repeats each,
vary angular/lighting conditions and record all attempts, including failures.
Choose error, repeatability and rejection limits BEFORE measurement, specific
to device/operation and application. Keep calibration certificates or reference
uncertainty externally.

Supply a JSON object containing `protocol`: device_id, operation (length,
diameter or frequency), unit (mm or Hz), max_abs_error, max_repeatability_sd,
max_rejection_fraction; and `rows`: trial_id, reference_id, reference,
reference_uncertainty, observed (null for rejected attempt).
Units must be consistent. Reference uncertainty is the supplied uncertainty
quantity in the same physical unit, not inferred by ZCM. Compare observed
absolute error plus supplied reference uncertainty to tolerance.
 
    python -m zcm.calibration_acceptance ./trials.json

This summarizes bias, worst guarded error, repeatability and rejection rate.
A pass is only for the declared pilot protocol; do not use as ISO/IEC 17025
certification, device calibration certificate or examination approval.

## Executable training and held-out evaluation

For a preselected bounded pilot (at most 128 total records, 24 MB raw
image bytes), the local training wrapper reruns intake and validates file
digests before fitting, then fits only the training partition, applies the
declared thresholds to validation, and evaluates the locked model against
the untouched test partition:

    python -m zcm.real_data_train ./private-data ./manifest.json --confirm-authorized-data

It reports known per-class precision, recall, errors and abstentions and
unknown acceptance counts; model output is suppressed when validation or
independent testing fails. Thresholds must be set before test exposure.
Passing is an experimental candidate, not a production decision.
