"""Original observation templates; no inference, calculation or answer generator."""
from __future__ import annotations

# References are public document identifiers, not copied textbook content.
SOURCES = {
    "necta-csee-2022": "https://www.necta.go.tz/publications/Approved%20Exam%20Formats/CSEE_FORMATS_2022.pdf",
    "tie-chem-2023": "https://www.tie.go.tz/uploads/documents/sw-1727192894-CHEMISTRY%20O%27LEVEL%20EDUCATION%20FINAL.pdf",
    "tie-phys-2023": "https://www.tie.go.tz/uploads/documents/sw-1727257838-PHYSICS%20FOR%20ORDINARY%20SECONDARY%20EDUCATION%20FINAL.pdf",
    "tie-bio-2023": "https://www.tie.go.tz/uploads/documents/sw-1727192422-BIOLOGY%20SYLLABUS%20ORDINARY%20SECONDARY%20FINAL%20.pdf",
}
# key, subject, display name, observation columns, source IDs, scope
_TEMPLATES = (
    ("salt", "chemistry", "Qualitative analysis", ("sample", "test_or_reagent", "observed_change", "student_inference"), ("tie-chem-2023", "necta-csee-2022"), "direct_topic"),
    ("titre", "chemistry", "Volumetric analysis", ("trial", "initial_ml", "final_ml", "endpoint_observation", "rough_or_repeat"), ("tie-chem-2023", "necta-csee-2022"), "direct_topic"),
    ("reaction", "chemistry", "Reaction rate and energetics", ("trial", "conditions", "elapsed_s", "temperature_C", "observation"), ("necta-csee-2022",), "direct_topic"),
    ("electrolysis", "chemistry", "Electrolysis", ("electrolyte", "electrode", "current_A", "elapsed_s", "observation"), ("tie-chem-2023",), "direct_topic"),
    ("pendulum", "physics", "Pendulum", ("trial", "length_m", "oscillation_count", "elapsed_s", "observation"), ("necta-csee-2022",), "mechanics_extension"),
    ("moment", "physics", "Equilibrium and moments", ("trial", "force_N", "lever_arm_m", "direction", "observation"), ("tie-phys-2023", "necta-csee-2022"), "direct_topic"),
    ("rotation", "physics", "Circular motion and rotation", ("trial", "radius_m", "revolutions", "elapsed_s", "observation"), ("necta-csee-2022",), "mechanics_extension"),
    ("optics", "physics", "Light and optics", ("trial", "object_distance_cm", "image_distance_cm", "angle_deg", "observation"), ("tie-phys-2023", "necta-csee-2022"), "direct_topic"),
    ("electricity", "physics", "Electricity", ("trial", "voltage_V", "current_A", "observation"), ("tie-phys-2023", "necta-csee-2022"), "direct_topic"),
    ("heat", "physics", "Heat", ("trial", "elapsed_s", "temperature_C", "observation"), ("necta-csee-2022",), "direct_topic"),
    ("waves", "physics", "Waves", ("trial", "wavelength_m", "frequency_Hz", "observation"), ("necta-csee-2022",), "direct_topic"),
    ("food", "biology", "Food-nutrient investigation", ("sample", "test_or_reagent", "starting_appearance", "final_appearance", "student_inference"), ("tie-bio-2023", "necta-csee-2022"), "direct_topic"),
    ("specimen", "biology", "Specimen observation", ("specimen", "visible_feature", "measurement_and_unit", "student_inference"), ("necta-csee-2022",), "biology_extension"),
    ("plant_transport", "biology", "Transport in plants", ("sample", "conditions", "elapsed_s", "observation"), ("tie-bio-2023", "necta-csee-2022"), "direct_topic"),
    ("respiration", "biology", "Respiration", ("sample", "conditions", "elapsed_s", "observation"), ("tie-bio-2023", "necta-csee-2022"), "direct_topic"),
)
CATALOG = {k: (subject, title, columns, refs, scope) for k, subject, title, columns, refs, scope in _TEMPLATES}


def catalog():
    return [{"id": k, "subject": subject, "title": title, "columns": list(cols),
             "source_ids": list(refs), "mapping_scope": scope}
            for k, (subject, title, cols, refs, scope) in CATALOG.items()]


def record_practical(template_id, rows, *, mode):
    """Echo solely student-entered fields. No derived answers even in professional mode."""
    if mode not in ("learning", "exam_practice", "professional"):
        raise ValueError("Trusted host mode required")
    if template_id not in CATALOG or not isinstance(rows, list) or len(rows)>200:
        raise ValueError("Invalid template or row limit")
    _, title, cols, refs, scope = CATALOG[template_id]
    out = []
    for row in rows:
        if not isinstance(row, dict) or set(row)-set(cols):
            raise ValueError("Unrecognized observation field")
        if any(not isinstance(v, str) or len(v)>512 for v in row.values()):
            raise ValueError("Observation values must be bounded literal text")
        out.append({k: row.get(k, "") for k in cols})
    return {"template": template_id, "title": title, "columns": list(cols), "rows": out,
            "source_ids": list(refs), "mapping_scope": scope,
            "status": "student_record_only",
            "exam_authorization": "not_established"}
