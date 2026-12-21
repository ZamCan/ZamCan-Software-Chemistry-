# Stage 5 — first physical scientific pilot

No physical-device observations have yet been supplied. All automated tests
in this branch use synthetic fixtures, not real experimental evidence.

## Source-rights review, 2026-12-21

* [CALD, Chemistry Laboratory Apparatus Dataset](https://doi.org/10.5281/zenodo.7919476):
  promising labeled apparatus data (21 classes); the accessible record did
  not resolve the precise license or independently identifiable specimen,
  capture-session and device metadata. HOLD for rights and provenance review.
* [Original LabPics publication](https://doi.org/10.5281/zenodo.4736111):
  author description restricts the shared collection to academic use and
  directs other use inquiries to individual image sources. A redistribution
  listing with a CC0 label is not sufficient to override those instructions.
  HOLD for documented image-specific permissions and provenance.

Neither is downloaded or trained here. No assumptions about commercial use,
specimen groups or acquisition devices have been made. Prefer self-captured,
owner-authorized photographs of harmless apparatus for the initial validation.
Public datasets may later support exploratory research, subject to actual
rights and provenance checks; they cannot substitute for a device-separated
independent test.

## Train a real, bounded appearance pilot

Install the optional perception dependencies into your Python environment:

    python -m pip install -e '.[perception]'

For the first pilot choose two classes of visually distinguishable,
nonhazardous apparatus (e.g., empty beakers and conical flasks). Use at least
two different physical examples of each class in each of the three splits;
the same item must never appear in multiple splits. Assign different
acquisition sessions to splits. Test with a device not used in development.
Add two separate unknown physical objects to validation and two to test.
The absolute minimum is 16 records (12 separate known objects and 4 unknown
objects), not 16 angles of the same item. This is an engineering feasibility
floor, not adequate statistical validation. Use diverse lighting, backgrounds,
viewpoints and permitted empty equipment; avoid capturing people or identifying
information, and maintain privately retained rights and label verification.

Create a new private collection, using pseudonymous actual device IDs:

    python -m zcm.pilot_collection init ./pilot-private --label beaker --label conical-flask --development-device dev-camera --test-device test-camera

Choose the labels, devices and fixed thresholds before looking at test results.
Use this command for each approved original phone image, replacing all identifiers
and split assignments with the genuine recorded values:

    python -m zcm.pilot_collection add ./pilot-private ./photo.jpg --label beaker --split train --specimen-id specimen-A --session-id capture-A --device-id dev-camera --rights-reference rights-A --ground-truth-reference lab-label-A --confirm-authorized-real-capture

Use --unknown in place of --label for unknown objects. The add command
creates a metadata-free, orientation-corrected RGB PNG derivative with a
longest edge of 1,280 pixels. It retains hashes of original and derivative,
not the original's contents or name; keep original and rights records
privately. No network access or uploads.

Only once all records and splits are ready:

    python -m zcm.pilot_collection freeze ./pilot-private
    python -m zcm.pilot_collection train ./pilot-private --confirm-authorized-real-capture

The tool enforces data budgets, duplicate checks, split isolation and an
immutable-by-normal-CLI frozen manifest. Hashes detect accidental local
changes, not independent attestation; a user with write access could modify
all files. Never tune thresholds on held-out results. If the pilot fails,
record the failure and arrange a new genuinely independent holdout. A passing
pilot yields an experimental candidate only, never a production certification.

## Collect actual calibration trials

The independent reference must have a real documented uncertainty. Choose
application-specific tolerances before measuring. Write a protocol JSON with
these keys, filling all values based on the actual instrument and requirement:

    {"device_id":"ACTUAL_DEVICE_ID","operation":"diameter","unit":"mm","max_abs_error":null,"max_repeatability_sd":null,"max_rejection_fraction":null}

Null placeholders intentionally fail validation until replaced with
justified numerical limits. Supported operations: length/diameter (mm) and
frequency (Hz).

    python -m zcm.calibration_session init ./calibration-private ./actual-protocol.json

Use at least three distinct target levels and at least three accepted
repetitions each. Record failed attempts too; no cherry-picking. Each trial
uses the actual trial ID, reference ID, reference value, reference uncertainty,
capture condition and observed value measured by the device. If the device
refuses measurement, use --reject with --rejection-reason instead of
--observed. Run `python -m zcm.calibration_session add --help` for the exact
arguments; --confirm-measured is required.

    python -m zcm.calibration_session finalize ./calibration-private

Finalization records the protocol and trial evidence digests, result, bias,
worst guarded error, repeatability and rejection rate. An incomplete session
cannot finalize, and finalized sessions cannot accept new trials via the
tool. Results are only against the declared pilot protocol; no full
uncertainty budget or traceable calibration certificate is generated.

## Protect the final evaluation

Use separate phones for development and final testing. Every final test phone
must be absent from training and validation. The manifest reader compares
device, specimen and session identifiers after Unicode NFKC normalisation,
case folding and whitespace folding. Keep the exact planned device spelling
when adding captures. Assign one stable ID per actual item and record the
mapping privately. The software cannot verify that two different IDs really
represent different objects or phones.

The collection command checks the assigned devices again at freeze and
before evaluation. After successful validation, it writes a private
`evaluation.json` before making the first test prediction. A completed
evaluation saves the outcome, including failed tests. Calling train again
verifies the files and returns the saved report with
`evaluation_source=saved_report`. An interrupted final evaluation leaves a
started receipt. Retire that holdout and start a new independent experiment.
A failed validation never starts the test. The lower-level manifest runner
has no collection receipt. Use the collection command for recorded trials.

Read the per-device results alongside image counts and the count of distinct
specimens with every view correct. An unknown specimen counts as correct only
when all its views are rejected. Device numbers follow sorted normalised
identifiers. No individual device ID appears in this test breakdown. Keep
the entire collection, including evaluation reports, private. Local receipts
detect accidental reuse within one collection. They cannot prevent deliberate
replacement, deletion or reuse of the same data in a separate collection.
