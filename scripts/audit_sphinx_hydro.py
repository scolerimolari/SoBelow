#!/usr/bin/env python3
"""Audit the transcribed ARCE Sphinx water-table profile without inventing data."""
from datetime import datetime, timezone
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
source_path = DATA / "arce-sphinx-water-table-profile.json"
source = json.loads(source_path.read_text(encoding="utf-8"))
measurements = source.get("measurements", [])
offset = source.get("coordinate_reference", {}).get("conversion_offset_m")
issues, checks = [], []
if not isinstance(offset, (int, float)) or not math.isfinite(offset):
    issues.append("Published vertical conversion offset is missing or invalid.")
else:
    checks.append("Published +9.331 m approximate vertical offset is present.")

if len(measurements) != 6:
    issues.append(f"Expected six source-labelled profile locations; found {len(measurements)}.")

water_points = []
surface_only = []
for row in measurements:
    pid = row.get("point_id", "unknown")
    surface = row.get("surface_elevation_local_m")
    water = row.get("water_level_local_m")
    chainage = row.get("chainage_from_profile_start_m")
    if surface is not None and (not isinstance(surface, (int, float)) or not math.isfinite(surface)):
        issues.append(f"{pid}: invalid local surface elevation.")
        continue
    if water is not None and (not isinstance(water, (int, float)) or not math.isfinite(water)):
        issues.append(f"{pid}: invalid local water elevation.")
        continue
    if water is not None:
        water_points.append(pid)
        expected_depth = round(surface - water, 2)
        actual_depth = row.get("derived_depth_below_surface_m")
        if actual_depth is None or abs(actual_depth - expected_depth) > 0.011:
            issues.append(f"{pid}: derived depth does not match the source elevations.")
        if offset is not None:
            expected_masl = round(water + offset, 2)
            actual_masl = row.get("water_level_approx_masl")
            if actual_masl is None or abs(actual_masl - expected_masl) > 0.011:
                issues.append(f"{pid}: approximate water elevation does not match the published offset.")
        if chainage is None:
            checks.append(f"{pid}: retained as a valid water observation but excluded from chainage plotting because its position is not labelled.")
    elif surface is not None:
        surface_only.append(pid)
        if row.get("derived_depth_below_surface_m") is not None:
            issues.append(f"{pid}: depth is shown despite no labelled water level.")

known_chainages = [r.get("chainage_from_profile_start_m") for r in measurements
                   if r.get("chainage_from_profile_start_m") is not None]
if known_chainages != sorted(known_chainages):
    issues.append("Known profile chainages are not in ascending order.")
if source.get("coordinate_reference", {}).get("georeferencing_warning") is None:
    issues.append("Missing warning against direct georeferencing.")
if source.get("interpretation_limits") is None:
    issues.append("Interpretation limits are missing.")

comparison = source.get("comparison", {}).get("later_geophysical_interpretation", {})
later_range = comparison.get("general_groundwater_elevation_range_approx_masl")
historical = [r["water_level_approx_masl"] for r in measurements
              if isinstance(r.get("water_level_approx_masl"), (int, float))]
overlap = None
if isinstance(later_range, list) and len(later_range) == 2 and historical:
    overlap = max(min(historical), later_range[0]) <= min(max(historical), later_range[1])

report = {
    "dataset_id": "SOBELOW-DT-GIZA-22-HYDRO-AUDIT",
    "version": "1.0.0",
    "generated_utc": datetime.now(timezone.utc).isoformat(),
    "status": "checks-passed-with-source-limitations" if not issues else "review-required",
    "source_dataset": source.get("id"),
    "source_drawing": source.get("source", {}).get("drawing_id"),
    "measurement_period": source.get("source", {}).get("measurement_period"),
    "source_locations": len(measurements),
    "water_level_observations": len(water_points),
    "water_level_point_ids": water_points,
    "surface_only_point_ids": surface_only,
    "known_chainage_count": len(known_chainages),
    "unlocated_water_observations": [r["point_id"] for r in measurements
                                     if r.get("water_level_local_m") is not None and r.get("chainage_from_profile_start_m") is None],
    "later_geophysical_range_approx_masl": later_range,
    "broad_numeric_range_overlap": overlap,
    "interpolation_performed": False,
    "georeferencing_performed": False,
    "issues": issues,
    "checks": checks,
    "interpretation": "A broad numeric overlap between observations from different dates and methods is a consistency check only. It is not a time series, proof of a stable water table, evidence of an artificial underground network, or evidence of an ancient energy system.",
    "release_policy": "Retain source-labelled points only. Do not interpolate a continuous water surface or place the profile on the modern GIS map without independently verified horizontal control."
}
(DATA / "arce-sphinx-hydro-audit.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print("DT-GIZA-22 hydro audit: " + report["status"] + "; " + str(len(water_points)) + " water observations; " + str(len(issues)) + " issues.")
if issues:
    raise SystemExit(1)
