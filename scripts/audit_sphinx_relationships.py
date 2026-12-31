#!/usr/bin/env python3
"""DT-GIZA-24: validate the non-spatial geological relationship register."""
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
path = ROOT / "data" / "sphinx-geological-relationships.json"
data = json.loads(path.read_text(encoding="utf-8"))
issues = []
if data.get("status") != "non-spatial-evidence-register":
    issues.append("Relationship model must remain explicitly non-spatial.")
if len(data.get("geological_units", [])) != 5:
    issues.append("Expected five source-map legend categories.")
if {x.get("label") for x in data.get("geological_units", [])} != {"Member I", "Member II", "Member III", "Sand", "Construction"}:
    issues.append("Legend categories do not match the source-map transcription.")
if len(data.get("relationship_tests", [])) < 6:
    issues.append("Expected six testable geological relationship questions.")
for item in data.get("relationship_tests", []):
    for key in ("question", "current_evidence", "status", "next_test", "what_would_support", "what_would_weaken"):
        if not item.get(key):
            issues.append(f"{item.get('id', 'unknown')}: missing {key}.")
gates = data.get("release_gates", {})
for key in ("georeferencing_performed", "digitisation_performed", "coordinate_overlay_performed", "individual_block_provenance_claimed", "artificial_subsurface_structure_claimed"):
    if gates.get(key) is not False:
        issues.append(f"Unsafe release gate: {key} must remain false.")
if data.get("source_map", {}).get("crs") != "unknown":
    issues.append("Unknown source-map CRS must remain explicit.")
if data.get("source_map", {}).get("registration_status") != "not-registered-to-modern-survey":
    issues.append("Source map must remain unregistered.")
if issues:
    print("\n".join(issues))
    raise SystemExit(1)
report = {
    "dataset_id": "SOBELOW-DT-GIZA-24-RELATIONSHIP-AUDIT",
    "version": "1.0.0",
    "status": "relationship-register-validated",
    "geological_categories": len(data["geological_units"]),
    "mapped_features": len(data["mapped_features"]),
    "testable_relationships": len(data["relationship_tests"]),
    "spatial_registration_performed": False,
    "individual_block_provenance_claimed": False,
    "issues": []
}
(ROOT / "data" / "sphinx-geological-relationships-audit.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
print("DT-GIZA-24 relationship register validated: 6+ tests; no spatial claims released.")
