#!/usr/bin/env python3
"""Audit whether ARCE Sphinx and modern Giza survey grids can be registered safely."""
from datetime import datetime, timezone
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
control = json.loads((DATA / "arce-sphinx-spatial-control.json").read_text(encoding="utf-8"))
survey = json.loads((DATA / "giza-combined-survey-geometry.json").read_text(encoding="utf-8"))
quality = json.loads((DATA / "giza-spatial-quality-audit.json").read_text(encoding="utf-8"))
hr = control.get("horizontal_reference", {})
register = control.get("control_point_register", {})
records = register.get("records", [])
valid, invalid, seen = [], [], set()
for row in records:
    issues = []
    cid = row.get("control_id")
    if not cid or cid in seen:
        issues.append("missing or duplicate control_id")
    seen.add(cid)
    for key in ("arce_easting_m", "arce_northing_m", "modern_easting_m", "modern_northing_m"):
        value = row.get(key)
        if not isinstance(value, (int, float)) or not math.isfinite(value):
            issues.append("invalid " + key)
    if row.get("modern_crs") != "EPSG:32636":
        issues.append("modern_crs must be EPSG:32636")
    if not row.get("source_document") or not row.get("source_page_or_feature_id"):
        issues.append("primary source reference missing")
    if not isinstance(row.get("independent_check"), bool):
        issues.append("independent_check must be boolean")
    (invalid if issues else valid).append({"control_id": cid, "issues": issues} if issues else row)
fit_points = [p for p in valid if not p["independent_check"]]
checkpoints = [p for p in valid if p["independent_check"]]
blockers = []
if hr.get("target_analysis_crs") != "EPSG:32636":
    blockers.append("Target analysis CRS is not EPSG:32636.")
if len(fit_points) < 3:
    blockers.append("At least three valid shared controls are required for a 2D similarity fit.")
if len(checkpoints) < 1:
    blockers.append("At least one separate, withheld independent checkpoint is required.")
if invalid:
    blockers.append(str(len(invalid)) + " control record(s) fail required-field or CRS checks.")
if len(fit_points) >= 3:
    xs = [p["arce_easting_m"] for p in fit_points]
    ys = [p["arce_northing_m"] for p in fit_points]
    if max(xs)-min(xs) < 1 or max(ys)-min(ys) < 1:
        blockers.append("Control points are too tightly clustered or collinear for a defensible fit.")
if not records:
    blockers.append("No independently verified shared control points have been entered.")
summary = quality.get("summary", {})
archive_features = None
archive_path = DATA / "arce-sphinx-gis-records.geojson"
if archive_path.is_file():
    try:
        geo = json.loads(archive_path.read_text(encoding="utf-8"))
        if geo.get("type") == "FeatureCollection" and isinstance(geo.get("features"), list):
            archive_features = len(geo["features"])
    except (json.JSONDecodeError, OSError):
        pass
report = {
    "dataset_id": "SOBELOW-DT-GIZA-21-REGISTRATION-AUDIT",
    "version": "1.0.0",
    "generated_utc": datetime.now(timezone.utc).isoformat(),
    "status": "ready-for-independent-fit" if not blockers else "blocked-no-defensible-transform",
    "transformation_performed": False,
    "source_grid": hr.get("name"),
    "target_crs": hr.get("target_analysis_crs"),
    "historical_correspondence": hr.get("historical_correspondence", {}).get("status"),
    "valid_shared_controls": len(valid),
    "fit_controls": len(fit_points),
    "independent_checkpoints": len(checkpoints),
    "invalid_control_records": invalid,
    "blockers": blockers,
    "survey_geometry": {
        "total_profiles": summary.get("total_profiles", len(survey.get("features", []))),
        "provisional_eligible_profiles": summary.get("provisional_eligible_count"),
        "held_out_profiles": summary.get("held_out_count")
    },
    "archive_geojson_features": archive_features,
    "release_policy": "Do not transform or overlay the ARCE local grid until primary-source shared controls, a documented fit, well-distributed controls and independent checkpoint residuals are available. Historical grid correspondence is not a reproducible numeric transformation."
}
(DATA / "arce-sphinx-registration-audit.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print("ARCE registration audit: " + report["status"] + "; " + str(len(valid)) + " valid shared controls; " + str(len(checkpoints)) + " independent checkpoints.")
