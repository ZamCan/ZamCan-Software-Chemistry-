# ZCM scientific perception — technical foundation

This is a CPU-first, offline subsystem shared by the general ZCM Python SDK and
future calculator adapters. It does not replace a laboratory instrument.

## Environment

Python 3.11+. The base geometry and sensor-summary functions have no additional
dependencies. Install the optional dependencies on supported devices:

    python -m pip install -e '.[perception]'
    python -m pip install -e '.[perception-mcp]'

The second extra includes the perception dependencies and the tested MCP Python
SDK v1 series. Version 2 is deliberately excluded until migrated and retested.
The existing chemistry CLI and SDK remain available.

## Example local API

    from scm.perception import perceive
    result = perceive("length_2d", {
        "a": [0, 0],
        "b": [100, 0],
        "scale": {
            "reference_mm": 10,
            "reference_pixels": 100,
            "standard_uncertainty_mm": 0.05,
            "reference_pixel_uncertainty": 0.5,
            "geometry_verified": True,
            "reference_id": "example-ruler"
        }
    }, mode="professional")

The point distance is 10 mm with a partial combined standard uncertainty of
about 0.122 mm if the default one-pixel measurement uncertainty applies. This
is an illustrative calculation, not real calibration data.

For the existing `zcm` CLI, save a JSON object with the three keys
`operation`, `payload`, and `mode`, then run:

    zcm perception input.json
    zcm perception-capabilities empty.json

(`empty.json` contains `{}`.) The SDK equivalent is
`ZCMClient().perception(operation, payload, mode="professional")`.

## MCP

Run `zcm-perception-mcp` (or `python -m zcm.perception_mcp`) as a local stdio
server. Configure your MCP host to launch the installed Python environment
and call `perception_capabilities` and `scientific_perception`. The latter
accepts the same operation, payload and mode as the SDK. No network transport,
arbitrary file paths, hardware capture, model downloads or remote calls are
exposed. The host must enforce consent and trusted mode selection.
MCP integration does not imply a trained recognition model.

## Operation schemas

All coordinates use x,y pixels and all physical lengths use mm unless the
response explicitly states pixels. JSON objects contain keyword arguments.
`scale` optionally contains the PlanarScale fields demonstrated above.

| Operation | Payload | Output |
|---|---|---|
| length_2d | a, b, optional scale, pixel_uncertainty | pixel distance or scale-derived mm |
| circle_2d | points, optional scale, pixel_uncertainty | fit diameter, center, fit residual, rejection |
| rectangle_2d | corners in perimeter order, optional scale, pixel_uncertainty | width, height, projected area |
| image_colour | image_base64 (opaque PNG/JPEG), roi [left,top,right,bottom] | median RGB, broad appearance, variability |
| image_outline | image_base64, background_rgb, optional tolerance, scale | simple single-object silhouette fit |
| distance_3d | a_pixel, a_depth_mm, b_pixel, b_depth_mm, intrinsics {fx,fy,cx,cy}, registration_verified, calibration_id | camera-space distance |
| ideal_geometry | shape, dimensions_mm | sphere/cylinder/cuboid ideal volume and surface area |
| acoustic | samples (normalized mono), sample_rate_hz | dominant FFT bin, resolution, RMS and clipping |
| motion_track | samples [{t_seconds,pixel}], optional scale | interval velocities and speeds |
| sensor_summary | samples, unit | mean, sample SD, range |
| object_hypothesis | label, observed_features, optional source | small seed apparatus ontology, unverified label and confirmation guidance |

Size bounds are 2,000,000 decoded pixels, 8,192 coordinates and 262,144
scalar samples. A simple image outline assumes a uniform known background.
The input depth must be **axial optical depth**, aligned to undistorted
image coordinates in the same camera frame. Range-to-point is not the
same quantity. Depth and geometric solid outputs lack uncertainty propagation.

## Academic modes

Professional mode provides all supported operations. Learning mode permits
observational measurements but restricts object-label inference and ideal-solid
final answers. Exam practice disables perception operations. This is a caller-
selected application policy, not a secure examination lock or NECTA approval.
An independently authorized supervised calculator app must enforce its own
mode and disable unauthorized features.

## Stage 2: perspective correction and local desktop device adapters

Use the same SDK, CLI or MCP operation interface with operation
`rectified_plane_measurement`. Supply the four ordered pixel corners of a
known rectangular reference (corresponding to (0,0),(w,0),(w,h),(0,h) in mm),
`reference_size_mm` = [w,h], an independent interior `check_pixel` and
`check_mm` correspondence, `points_px`, `geometry` (length, circle, rectangle),
`geometry_verified` = true, `reference_id`, and a positive
`max_check_error_mm`. The homography is fitted only to the four corners.
An inconsistent check, nonconvex/degenerate reference, or extrapolation is
rejected. Check residual is **not** an uncertainty budget. Use undistorted
coordinates and independently establish coplanarity; a planar model cannot
recover height/depth or compensate for an unverified lens.

Desktop adapters are optional: `python -m pip install -e ".[perception-device]"`.
An operating-system camera/microphone and permissions are required; PortAudio
may require system installation. Example commands (local user consent required):

    zcm-device --mode professional --consent camera-colour --roi 10 10 50 50
    zcm-device --mode learning --consent microphone-spectrum --seconds 1 --rate 16000

The device SDK opens a selected local numeric device only, takes one frame or
a bounded sound sample, releases the device, and returns in-memory observations.
The CLI prints derived results, not the camera image or waveform. It does not
record continuously or upload anything. OpenCV and sounddevice are optional
real capture backends, not available in the local engineering environment used
for testing. Adapter lifecycle, data decoding, consent, and failure handling
are exercised through mocked devices and real synthetic PCM WAV bytes. No
physical capture accuracy or latency has been measured. MCP remains analysis-only.
Use the native calculator host to obtain real OS permissions and supply data;
CameraX/ARCore, AVFoundation/ARKit and BLE adapters remain future work.

## Device integration roadmap / evidence status

* Tested in this development run: NumPy, Pillow, and MCP v1 stdio transport;
  synthetic geometry, image, sound, motion and validation fixtures. A full
  project checkout was unavailable, so the existing complete regression suite
  and application integration still require CI.
* Android CameraX / ARCore capture, iOS AVFoundation / ARKit, external
  Bluetooth/USB instruments, native camera calibration UI, native microphone capture, subject
  tracking, lens distortion correction, learned recognition and 3D
  reconstruction are not implemented here. Device adapters can supply image
  bytes, intrinsics, depths, timestamped points and samples to these interfaces.
* No real images of chemical unknowns, biological specimens, physical objects,
  or lab apparatus were used as ground truth. The current object knowledge
  table is eight hand-authored entries, not a recognition or training dataset.
* No exact material, molecular composition, biological identity, internal
  structure, purity, or provenance is inferred from colour or geometry.
* No claim of ISO/IEC 17025, NECTA examination approval, calibration
  traceability, or clinical/industrial qualification.

For physical validation, use independently measured targets at several lengths,
distances, angles and lighting conditions; compare errors with reference
uncertainty; report bias, repeatability, rejection rates and device model.
Validate audio against known source frequencies and sample clocks. Record
failures as well as successes. Do not treat synthetic passing tests as measured
accuracy.

References: NIST uncertainty glossary
(https://pml.nist.gov/cuu/Uncertainty/glossary.html); official MCP Python SDK
(https://py.sdk.modelcontextprotocol.io/). These inform design; they do not
certify the implementation.
