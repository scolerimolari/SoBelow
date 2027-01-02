#!/usr/bin/env python3
"""Static integrity checks for the SoBelow GitHub Pages research app."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile
import sys

ROOT = Path(__file__).resolve().parents[1]
FILES = sorted(ROOT.glob("*.html"))
CATALOG = ROOT / "data" / "giza-data-catalog.json"
REQUIRED_IDS = {
    "explore.html": ["surveyAtlas", "coupledLab", "spatialIntelligence", "dtSpatialAudit", "stage4Mechanisms", "dt4FeasibilityBench", "dataAcquisition", "sphinxControlRegister"],
    "drumm-giza.html": ["nodeInspector", "stormSimulator", "materialFlow", "modelBoundary"],
}
SCRIPT_RE = re.compile(r"<script\b([^>]*)>([\s\S]*?)</script\s*>", re.I)
ID_RE = re.compile(r"""(?<![-\w:])\bid\s*=\s*["']([^"']+)["']""", re.I)
HREF_RE = re.compile(r"""\bhref\s*=\s*["']#([^"']+)["']""", re.I)
LINK_RE = re.compile(r"""\bhref\s*=\s*["']([^"']+)["']""", re.I)

errors = []
for path in FILES:
    if not path.is_file():
        errors.append(f"Missing required page: {path.name}")
        continue
    source = path.read_text(encoding="utf-8")
    markup = SCRIPT_RE.sub("", source)
    ids = ID_RE.findall(markup)
    duplicates = sorted(key for key, count in Counter(ids).items() if count > 1)
    if duplicates:
        errors.append(f"{path.name}: duplicate HTML ids: {', '.join(duplicates)}")

    missing = sorted(set(HREF_RE.findall(markup)) - set(ids))
    required = sorted(set(REQUIRED_IDS.get(path.name, [])) - set(ids))
    if required:
        errors.append(f"{path.name}: required application sections missing: {', '.join(required)}")

    if path.name == "index.html":
        for token in ('id="landscape"', 'id="evidence"', 'id="mechanisms"', 'id="processes"', 'id="engineering"', 'id="challenge"', 'id="toolCatalog"', 'id="toolSearch"'):
            if token not in source:
                errors.append(f"index.html: unified research hub missing {token}")
        for target in ("./explore.html", "./drumm-complex-flow.html", "./drumm-complex-simulator.html", "./drumm-mass-energy.html", "./drumm-archaeological-tests.html"):
            if target not in source:
                errors.append(f"index.html: unified navigation target missing {target}")

    if path.name == "explore.html":
        # predictionBench is deliberately created at runtime; verify its creator in JS rather than static markup.
        if not re.search(r"bench\.id\s*=\s*['\"]predictionBench['\"]", source):
            errors.append("explore.html: dynamic prediction bench creation is missing")
        main_start = source.find("<main")
        main_end = source.find("</main>", main_start)
        for section_id in ("surveyAtlas", "spatialIntelligence", "stage4Mechanisms", "dataAcquisition", "sphinxControlRegister"):
            position = source.find(f'id="{section_id}"')
            if main_start < 0 or main_end < 0 or not (main_start < position < main_end):
                errors.append(f"explore.html: {section_id} must be inside the scrollable main workspace")
        stage4 = re.search(r"""<section[^>]+id=["']stage4Mechanisms["'][^>]*>\s*<div[^>]*class=["'][^"']*eyebrow""", source, re.I)
        if not stage4:
            errors.append("explore.html: Stage 4 heading is not discoverable by the mobile section navigator")
        if source.find('sobelow-black-gold-blue-theme') > source.find('</head>'):
            errors.append("explore.html: shared theme styles must remain in the document head")
        if 'id="dt4-feasibility-bench-engine"' not in source or 'data-dt4-bench="electrical"' not in source:
            errors.append("explore.html: Stage 4 site-grounded calculation bench is missing")
        if "dataAcquisition:'Data acquisition'" not in source:
            errors.append("explore.html: Stage 5 is missing from the mobile section navigator")
        if "link.rel='noopener noreferrer'" not in source:
            errors.append("explore.html: Stage 5 source links must set noopener noreferrer")
        for token in ('id="sobelow-sphinx-control-loader"', 'id="scWaterChart"', 'id="scArchiveGisStatus"', 'id="scArchiveGisDownload"', 'HISTORIC LINK · PARAMETERS NOT RECOVERED', 'SOURCE RECOVERED · NOT MAPPED'):
            if token not in source:
                errors.append(f"explore.html: Sphinx spatial control viewer missing expected element/text: {token}")
        for token in ('data-dt4="electrical"', 'data-dt4="hydraulic"', 'data-dt4="chemical"', 'data-dt4="materials"'):
            if token not in source:
                errors.append(f"explore.html: Stage 4 mechanism control missing: {token}")

    if re.search(r"""<a\b(?=[^>]*target=["']_blank["'])(?![^>]*rel=["'][^"']*noopener)[^>]*>""", source, re.I):
        errors.append(f"{path.name}: target=_blank link without rel=noopener")

    for link in LINK_RE.findall(markup):
        if link.startswith(("#", "https://", "http://", "mailto:", "tel:", "data:")):
            continue
        relative = link.split("#", 1)[0].split("?", 1)[0]
        if not relative:
            continue
        target = (path.parent / relative).resolve()
        if not target.exists():
            errors.append(f"{path.name}: local link target does not exist: {link}")

    if missing:
        errors.append(f"{path.name}: fragment links without matching ids: {', '.join(missing)}")

    scripts = [body for attrs, body in SCRIPT_RE.findall(source)
               if body.strip() and not re.search(r"\bsrc\s*=", attrs, re.I)]
    for number, body in enumerate(scripts, 1):
        with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8") as temp:
            temp.write(body)
            temp.flush()
            result = subprocess.run(
                ["node", "--check", temp.name],
                capture_output=True, text=True
            )
        if result.returncode:
            detail = (result.stderr or result.stdout).strip()
            errors.append(f"{path.name}: inline script {number} failed Node syntax check:\n{detail}")

    print(f"Checked {path.name}: {len(ids)} ids, {len(scripts)} inline scripts")


if not CATALOG.is_file():
    errors.append("Missing Giza data catalogue: data/giza-data-catalog.json")
else:
    try:
        catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
        records = catalog.get("records", [])
        if catalog.get("canonical_analysis_crs") != "EPSG:32636":
            errors.append("Giza catalogue: canonical analysis CRS must remain EPSG:32636")
        if catalog.get("display_crs") != "EPSG:4326":
            errors.append("Giza catalogue: display CRS must remain EPSG:4326")
        if not records:
            errors.append("Giza catalogue: no source records found")
        seen = set()
        allowed = {"partially-in-app", "request-or-locate-data", "download-route-identified",
                   "archive-identified-not-ingested", "archive-files-identified-not-ingested",
                   "archive-inventory-recovered-selected-assets-ingested",
                   "profile-original-drawing-recovered-values-not-transcribed", "report-only", "digitised-reference-only", "reference-only",
                   "primary-control-source-confirmed-download-not-ingested",
                   "public-download-index-verified-data-not-ingested"}
        required_fields = {"id", "title", "theme", "kind", "source", "url", "year",
                           "spatial_reference", "availability", "status", "in_app",
                           "limitations", "next_step"}
        for record in records:
            missing_fields = required_fields - set(record)
            if missing_fields:
                errors.append(f"Giza catalogue: {record.get('id', 'unknown')} missing {', '.join(sorted(missing_fields))}")
                continue
            if record["id"] in seen:
                errors.append(f"Giza catalogue: duplicate record id {record['id']}")
            seen.add(record["id"])
            if record["status"] not in allowed:
                errors.append(f"Giza catalogue: invalid status for {record['id']}")
            if not record["url"].startswith("https://"):
                errors.append(f"Giza catalogue: source URL must use HTTPS for {record['id']}")
            if record["in_app"] and record["status"] not in {"partially-in-app", "digitised-reference-only"}:
                errors.append(f"Giza catalogue: in-app flag/status conflict for {record['id']}")
        if len(records) != 12:
            errors.append(f"Giza catalogue: expected 12 source records, found {len(records)}")
        sphinx = next((r for r in records if r.get("id") == "DT-DATA-004"), None)
        if not sphinx or len(sphinx.get("archive_parts", [])) != 7:
            errors.append("ARCE archive: expected seven linked Zenodo deposits")
        elif len({p.get("part") for p in sphinx["archive_parts"]}) != 7:
            errors.append("ARCE archive: duplicate or missing deposit part numbers")
        else:
            summary = sphinx.get("archive_audit_summary", {})
            manifests = summary.get("file_manifests_downloaded")
            crosswalks = summary.get("crosswalk_manifests_parsed")
            listed = summary.get("crosswalk_file_entries")
            if summary.get("deposits_total") != 7:
                errors.append("ARCE archive: audit must account for all seven deposits")
            if not isinstance(manifests, int) or not 0 <= manifests <= 7:
                errors.append("ARCE archive: invalid recovered manifest count")
            if not isinstance(crosswalks, int) or not isinstance(manifests, int) or not 0 <= crosswalks <= manifests:
                errors.append("ARCE archive: crosswalk count cannot exceed successfully retrieved manifests")
            if not isinstance(listed, int) or listed < 0:
                errors.append("ARCE archive: invalid listed-file count")
            ingested = summary.get("source_files_ingested")
            downloaded = summary.get("source_binary_files_downloaded")
            if not isinstance(ingested, int) or not isinstance(downloaded, int) or ingested != downloaded or ingested < 0:
                errors.append("ARCE archive: original source download and ingestion counts must be consistent")
            if not (ROOT / "data" / "arce-sphinx-archive-audit.json").is_file():
                errors.append("ARCE archive: generated manifest/crosswalk audit output is missing")
            for part in sphinx["archive_parts"]:
                if not part.get("doi", "").startswith("10.5281/zenodo.") or not part.get("audit_status") or not part.get("evidence_url", "").startswith("https://"):
                    errors.append(f"ARCE archive: incomplete deposit audit metadata for part {part.get('part')}")
        profile_data_path = ROOT / "data" / "arce-sphinx-water-table-profile.json"
        profile_asset_path = ROOT / "data" / "arce-sphinx-recovered" / "d-gen-040.tif"
        audit_path = ROOT / "data" / "arce-sphinx-archive-audit.json"
        if not profile_data_path.is_file():
            errors.append("ARCE archive: transcribed water-table profile dataset is missing")
        else:
            try:
                profile_data = json.loads(profile_data_path.read_text(encoding="utf-8"))
                readings = [m for m in profile_data.get("measurements", []) if m.get("water_level_local_m") is not None]
                if len(readings) != 4:
                    errors.append(f"ARCE archive: expected four transcribed water-level readings, found {len(readings)}")
                offset = profile_data.get("coordinate_reference", {}).get("conversion_offset_m")
                if offset != 9.331:
                    errors.append("ARCE archive: water-table profile must preserve the documented +9.331 m datum conversion")
                for reading in readings:
                    expected = round(reading["water_level_local_m"] + offset, 2)
                    if abs(reading.get("water_level_approx_masl", 0) - expected) > 0.01:
                        errors.append(f"ARCE archive: invalid approximate sea-level conversion for {reading.get('point_id')}")
            except Exception as exc:
                errors.append(f"ARCE archive: water-table profile dataset is invalid: {exc}")
        if not profile_asset_path.is_file():
            errors.append("ARCE archive: original d-gen-040 TIFF is missing from the build")
        elif profile_data_path.is_file():
            try:
                expected_md5 = json.loads(profile_data_path.read_text(encoding="utf-8"))["source"]["original_asset_md5"]
                actual_md5 = hashlib.md5(profile_asset_path.read_bytes()).hexdigest()
                if actual_md5 != expected_md5:
                    errors.append("ARCE archive: d-gen-040 original TIFF checksum does not match the transcribed source record")
            except Exception as exc:
                errors.append(f"ARCE archive: unable to verify d-gen-040 checksum: {exc}")
        if audit_path.is_file():
            try:
                audit_data = json.loads(audit_path.read_text(encoding="utf-8"))
                if not audit_data.get("water_table_profile", {}).get("raw_point_values_extracted"):
                    errors.append("ARCE archive: audit does not mark the four water-table readings as transcribed")
                if audit_data.get("summary", {}).get("water_table_readings_transcribed") != 4:
                    errors.append("ARCE archive: audit water-table reading count is incorrect")
                if audit_data.get("summary", {}).get("profile_asset_checksum_verified") is not True:
                    errors.append("ARCE archive: audit does not confirm the original profile checksum")
                gis = audit_data.get("open_context_gis", {})
                if gis.get("status") == "retrieved":
                    gis_path = ROOT / "data" / "arce-sphinx-gis-records.geojson"
                    if not gis_path.is_file():
                        errors.append("ARCE archive GIS: audit reports GeoJSON retrieval but output file is missing")
                    else:
                        geo = json.loads(gis_path.read_text(encoding="utf-8"))
                        if len(geo.get("features", [])) != gis.get("feature_count"):
                            errors.append("ARCE archive GIS: feature count does not match retrieved GeoJSON")

            except Exception as exc:
                errors.append(f"ARCE archive: generated audit JSON is invalid: {exc}")
        for source_id in ("DT-DATA-010", "DT-DATA-011", "DT-DATA-012"):
            if source_id not in seen:
                errors.append(f"Giza catalogue: missing independent source record {source_id}")
        print(f"Checked Giza catalogue: {len(records)} source records")
    except (json.JSONDecodeError, OSError, AttributeError) as exc:
        errors.append(f"Giza catalogue: cannot parse source register: {exc}")

# Cross-check survey geometry, QA report, source crosswalk and Phase 4 constraints.
try:
    geometry = json.loads((ROOT / 'data' / 'giza-combined-survey-geometry.json').read_text(encoding='utf-8'))
    audit = json.loads((ROOT / 'data' / 'giza-spatial-quality-audit.json').read_text(encoding='utf-8'))
    findings = json.loads((ROOT / 'data' / 'giza-geophysics-findings-2019.json').read_text(encoding='utf-8'))
    features = geometry.get('features', [])
    if len(features) != 55:
        errors.append(f'Survey geometry: expected 55 profiles, found {len(features)}')
    counts = {m: sum(1 for f in features if f.get('properties', {}).get('method') == m) for m in ('ERI', 'SSR', 'GPR')}
    if counts != {'ERI': 10, 'SSR': 26, 'GPR': 19}:
        errors.append(f'Survey geometry: unexpected method counts {counts}')
    ids = {f.get('properties', {}).get('id') for f in features}
    if len(ids) != len(features):
        errors.append('Survey geometry: duplicate profile IDs')
    for feature in features:
        p = feature.get('properties', {})
        required = {'endpoint_chord_m', 'geometry_qa_status', 'geometry_usable_for_proximity'}
        if not required.issubset(p):
            errors.append(f"Survey geometry: {p.get('id')} missing QA properties")
            continue
        chord = ((p['end_easting_m'] - p['start_easting_m']) ** 2 + (p['end_northing_m'] - p['start_northing_m']) ** 2) ** 0.5
        impossible = chord > float(p['reported_length_m']) + 2
        malformed = 'malformed' in str(p.get('quality_note', '')).lower()
        if bool(p['geometry_usable_for_proximity']) != (not impossible and not malformed):
            errors.append(f"Survey geometry: {p.get('id')} QA flag disagrees with endpoint/length check")
    held = sum(1 for f in features if not f['properties']['geometry_usable_for_proximity'])
    if held != audit.get('summary', {}).get('held_out_count'):
        errors.append('Survey QA report: held-out count does not match geometry features')
    for finding in findings.get('findings', []):
        for profile_id in finding.get('survey_geometry_ids', []):
            if profile_id not in ids:
                errors.append(f'Findings crosswalk: unknown survey profile {profile_id}')
    constraints = json.loads((ROOT / 'data' / 'giza-site-constraints.json').read_text(encoding='utf-8'))
    if not constraints.get('resistivity_ohm_m', {}).get('aquifer'):
        errors.append('Site constraints: aquifer resistivity baseline missing')
    if len(constraints.get('historical_geophysics', [])) < 2:
        errors.append('Site constraints: 1977–78 SRI historical evidence missing')
    print(f'Checked survey geometry: {len(features)} profiles; {len(features)-held} provisional, {held} held out')
except (json.JSONDecodeError, OSError, KeyError, TypeError, ValueError) as exc:
    errors.append(f'Scientific data integrity check failed: {exc}')
# ARCE Sphinx local-grid control register: fail closed until verified controls exist.
try:
    control_path = ROOT / "data" / "arce-sphinx-spatial-control.json"
    control = json.loads(control_path.read_text(encoding="utf-8"))
    horizontal = control["horizontal_reference"]
    vertical = control["vertical_reference"]
    points = control["control_point_register"]["records"]
    if horizontal.get("origin_grid_coordinate") != {"easting": 500, "northing": 3000, "label": "E500/N3000"}:
        errors.append("ARCE spatial control: published E500/N3000 origin reference changed or missing")
    if horizontal.get("transformation_status") != "blocked-parameters-and-checkpoints-not-recovered":
        errors.append("ARCE spatial control: transformation must remain blocked until historical parameters and independent checkpoints are recovered")
    correspondence = horizontal.get("historical_correspondence", {})
    if correspondence.get("status") != "documented-in-published-1992-account" or "2.3 million faces" not in correspondence.get("reported_work", ""):
        errors.append("ARCE spatial control: published 1991 Sphinx/GPMP grid correspondence must be recorded")
    if not horizontal.get("origin_source_variation", {}).get("arce_retrospective"):
        errors.append("ARCE spatial control: differing 3.5 m / 3.64 m origin descriptions must remain explicit")
    archive_gis = control.get("archive_geospatial_data", {})
    if archive_gis.get("status") != "published-georeferencing-work-documented-not-yet-ingested":
        errors.append("ARCE spatial control: published archive GIS route and its not-yet-ingested status must be recorded")
    if "89 contexts" not in archive_gis.get("archive_gis_work", ""):
        errors.append("ARCE spatial control: 2018 GIS archive work summary is missing")
    if archive_gis.get("geojson_status") != "not-yet-retrieved-or-validated-in-SoBelow":
        errors.append("ARCE spatial control: Open Context GeoJSON must not be presented as ingested before validation")
    if points:
        errors.append("ARCE spatial control: do not claim verified shared controls until each is independently sourced and reviewed")
    if horizontal.get("transformation_parameters") is not None:
        errors.append("ARCE spatial control: transformation parameters must remain null until control review")
    if horizontal.get("rms_residual_m") is not None or horizontal.get("positional_uncertainty_m") is not None:
        errors.append("ARCE spatial control: residual/uncertainty values must not be invented")
    if vertical.get("conversion_offset_m") != 9.331 or vertical.get("conversion_status") != "published-approximate-tie":
        errors.append("ARCE spatial control: published +9.331 m approximate vertical tie must be preserved")
    geology = control["geological_map"]
    if geology.get("drawing_id") != "d-gen-047" or geology.get("ingested") is not False:
        errors.append("ARCE spatial control: d-gen-047 must remain identified but not ingested until the original is present")
    if geology.get("asset_site_path") != "./data/arce-sphinx-recovered/d-gen-047.tif":
        errors.append("ARCE spatial control: recovered d-gen-047 asset path is missing or changed")
    if not (ROOT / "data" / "arce-sphinx-recovered" / "d-gen-047.tif").is_file():
        errors.append("ARCE spatial control: build did not recover the original d-gen-047 geological drawing")
    recovery_script = (ROOT / "scripts" / "recover_arce_archive.py").read_text(encoding="utf-8")
    if '"101-drawing-d-gen-047": "original"' not in recovery_script:
        errors.append("ARCE spatial control: archive recovery must request the original d-gen-047 drawing")
    if "response=geo-record&rows=1000" not in recovery_script or "request_json(gis_url, OC_UA)" not in recovery_script:
        errors.append("ARCE spatial control: Open Context GeoJSON recovery request is missing or not using the approved API user agent")
    if control["historical_water_table_profile"].get("interpolation_allowed") is not False:
        errors.append("ARCE spatial control: historical water profile must not be interpolated")
    profile = json.loads((ROOT / "data" / "arce-sphinx-water-table-profile.json").read_text(encoding="utf-8"))
    measurements = profile.get("measurements", [])
    plotted = control["historical_water_table_profile"].get("plottable_chainage_points", [])
    observed = [m["point_id"] for m in measurements if m.get("water_level_approx_masl") is not None and m.get("chainage_from_profile_start_m") is not None]
    if set(plotted) != set(observed):
        errors.append("ARCE spatial control: plotted water-level points must exactly match source-labelled points with known chainage")
    unlocated = [m["point_id"] for m in measurements if m.get("water_level_approx_masl") is not None and m.get("chainage_from_profile_start_m") is None]
    if set(control["historical_water_table_profile"].get("water_level_observations_without_known_chainage", [])) != set(unlocated):
        errors.append("ARCE spatial control: unlocated water observations must remain explicitly unplotted")
    print(f"Checked ARCE Sphinx spatial control: {len(points)} verified shared points; horizontal transform blocked; {len(plotted)} plotted chainage observations")
except (json.JSONDecodeError, OSError, KeyError, TypeError) as exc:
    errors.append(f"ARCE Sphinx spatial control validation failed: {exc}")

try:
    registration = json.loads((ROOT / "data" / "arce-sphinx-registration-audit.json").read_text(encoding="utf-8"))
    if registration.get("transformation_performed") is not False:
        errors.append("ARCE registration audit: readiness audit must not perform a coordinate transform")
    if registration.get("status") == "ready-for-independent-fit":
        if registration.get("fit_controls", 0) < 3 or registration.get("independent_checkpoints", 0) < 1:
            errors.append("ARCE registration audit: ready status requires three fit controls and one independent checkpoint")
    if registration.get("status") == "blocked-no-defensible-transform" and not registration.get("blockers"):
        errors.append("ARCE registration audit: blocked status must explain its blockers")
    print(f"Checked DT-GIZA-21 registration gate: {registration.get('valid_shared_controls', 0)} controls, {registration.get('independent_checkpoints', 0)} checkpoints, {registration.get('status')}")
except (json.JSONDecodeError, OSError, TypeError) as exc:
    errors.append(f"ARCE registration audit missing or invalid: {exc}")

try:
    hydro = json.loads((ROOT / "data" / "arce-sphinx-hydro-audit.json").read_text(encoding="utf-8"))
    if hydro.get("interpolation_performed") is not False or hydro.get("georeferencing_performed") is not False:
        errors.append("DT-GIZA-22 hydro audit: interpolation and georeferencing must remain off")
    if hydro.get("status") != "checks-passed-with-source-limitations":
        errors.append("DT-GIZA-22 hydro audit: source checks require review")
    if hydro.get("water_level_observations") != 4 or hydro.get("source_locations") != 6:
        errors.append("DT-GIZA-22 hydro audit: expected four water observations across six source locations")
    if not hydro.get("interpretation") or not hydro.get("release_policy"):
        errors.append("DT-GIZA-22 hydro audit: interpretation limits and release policy are required")
    print(f"Checked DT-GIZA-22 hydro evidence: {hydro.get('water_level_observations', 0)} water observations; no interpolation or georeferencing")
except (json.JSONDecodeError, OSError, TypeError) as exc:
    errors.append(f"DT-GIZA-22 hydro audit missing or invalid: {exc}")

try:
    geology = json.loads((ROOT / "data" / "arce-sphinx-geology-audit.json").read_text(encoding="utf-8"))
    original = geology.get("original_asset") or {}
    preview = geology.get("preview_asset") or {}
    dimensions = geology.get("tiff_metadata") or {}
    if geology.get("status") != "source-and-preview-verified":
        errors.append("DT-GIZA-23 geological map: original source and browser preview must pass recovery checks")
    if original.get("checksum_verified") is not True:
        errors.append("DT-GIZA-23 geological map: original TIFF checksum must match the archive manifest")
    if preview.get("status") not in {"downloaded", "generated-from-verified-original"}:
        errors.append("DT-GIZA-23 geological map: browser preview is missing or lacks verified source provenance")
    if preview.get("status") == "generated-from-verified-original" and preview.get("source_filename") != "d-gen-047.tif":
        errors.append("DT-GIZA-23 geological map: generated preview is not linked to the verified original TIFF")
    if not dimensions.get("width_px") or not dimensions.get("height_px"):
        errors.append("DT-GIZA-23 geological map: TIFF dimensions could not be verified")
    if geology.get("georeferencing_performed") is not False or geology.get("digitisation_performed") is not False:
        errors.append("DT-GIZA-23 geological map: do not georeference or digitise before independent map control")
    if geology.get("map_crs") != "unknown" or geology.get("map_scale") != "not yet verified from original drawing":
        errors.append("DT-GIZA-23 geological map: unknown CRS and unverified scale must remain explicit")
    labels = {x.get("label") for x in geology.get("visually_identified_legend", [])}
    if labels != {"Member I", "Member II", "Member III", "Sand", "Construction"}:
        errors.append("DT-GIZA-23 geological map: source legend transcription is incomplete")
    if (geology.get("scale_bar") or {}).get("labelled_range_m") != [0, 50]:
        errors.append("DT-GIZA-23 geological map: 0–50 m scale bar transcription is missing")
    if (geology.get("orientation_marker") or {}).get("cardinal_direction_verified") is not False:
        errors.append("DT-GIZA-23 geological map: orientation marker must not be assigned a cardinal direction without confirmation")
    print(f"Checked DT-GIZA-23 geological source: {dimensions.get('width_px')} × {dimensions.get('height_px')} px; registration remains unassigned")
except (json.JSONDecodeError, OSError, TypeError) as exc:
    errors.append(f"DT-GIZA-23 geological map audit missing or invalid: {exc}")


try:
    relationships = json.loads((ROOT / "data" / "sphinx-geological-relationships.json").read_text(encoding="utf-8"))
    audit = json.loads((ROOT / "data" / "sphinx-geological-relationships-audit.json").read_text(encoding="utf-8"))
    if audit.get("status") != "relationship-register-validated":
        errors.append("DT-GIZA-24 relationship register audit did not pass")
    if relationships.get("status") != "non-spatial-evidence-register":
        errors.append("DT-GIZA-24 must remain a non-spatial evidence register")
    if len(relationships.get("relationship_tests", [])) < 6:
        errors.append("DT-GIZA-24 requires at least six falsifiable relationship tests")
    gates = relationships.get("release_gates", {})
    if any(gates.get(k) is not False for k in ("georeferencing_performed", "digitisation_performed", "coordinate_overlay_performed", "individual_block_provenance_claimed", "artificial_subsurface_structure_claimed")):
        errors.append("DT-GIZA-24 spatial and provenance release gates must remain closed")
    print(f"Checked DT-GIZA-24 relationship model: {audit.get('geological_categories', 0)} categories, {audit.get('testable_relationships', 0)} tests; no spatial overlay")
except (json.JSONDecodeError, OSError, TypeError) as exc:
    errors.append(f"DT-GIZA-24 relationship model missing or invalid: {exc}")



try:
    temple_drawings = json.loads((ROOT / "data" / "sphinx-temple-drawing-recovery-audit.json").read_text(encoding="utf-8"))
    if temple_drawings.get("status") != "selected-temple-drawings-verified":
        errors.append("DT-GIZA-28 temple drawing recovery audit did not pass")
    if temple_drawings.get("original_tiff_count") != 3 or temple_drawings.get("browser_preview_count") != 6:
        errors.append("DT-GIZA-28 requires three checksum-verified original temple drawings and three browser previews")
    records = {x.get("id"): x for x in temple_drawings.get("records", [])}
    for drawing_id in ("d-st-014", "d-kvt-006", "d-kvt-007"):
        if records.get(drawing_id, {}).get("checksum_verified") is not True:
            errors.append(f"DT-GIZA-28 {drawing_id}: original TIFF checksum is not verified")
    for drawing_id in ("d-st-001", "d-st-006", "d-st-010"):
        if records.get(drawing_id, {}).get("status") != "downloaded":
            errors.append(f"DT-GIZA-28 {drawing_id}: browser preview is missing")
    print(f"Checked DT-GIZA-28 temple drawings: {temple_drawings.get('original_tiff_count', 0)} verified originals, {temple_drawings.get('browser_preview_count', 0)} previews")
except (json.JSONDecodeError, OSError, TypeError) as exc:
    errors.append(f"DT-GIZA-28 temple drawing recovery audit missing or invalid: {exc}")


try:
    acquisition = json.loads((ROOT / "data" / "sphinx-primary-source-acquisition-audit.json").read_text(encoding="utf-8"))
    if acquisition.get("status") != "metadata-screened-primary-report-not-recovered":
        errors.append("DT-GIZA-27 primary-source audit status is invalid")
    target = acquisition.get("target", {})
    if target.get("title") != "An Attempt to Trace Core Blocks of the Sphinx Temple at Giza Based on Sedimentary and Architectural Stratification":
        errors.append("DT-GIZA-27 Aigner 1980 report target title is missing")
    if target.get("binary_report_recovered") is not False or target.get("numbered_block_schedule_recovered") is not False:
        errors.append("DT-GIZA-27 must not claim the original report or block schedule recovered without verified files")
    if acquisition.get("screening", {}).get("matches_are_leads_not_verified_report_copies") is not True:
        errors.append("DT-GIZA-27 archive metadata matches must remain unverified leads")
except (json.JSONDecodeError, OSError, TypeError) as exc:
    errors.append(f"DT-GIZA-27 primary-source acquisition audit missing or invalid: {exc}")


try:
    core = json.loads((ROOT / "data" / "sphinx-core-block-provenance.json").read_text(encoding="utf-8"))
    core_audit = json.loads((ROOT / "data" / "sphinx-core-block-provenance-audit.json").read_text(encoding="utf-8"))
    if core_audit.get("status") != "core-block-evidence-register-validated":
        errors.append("DT-GIZA-25 core-block provenance audit did not pass")
    if {x.get("type") for x in core.get("types", [])} != set("ABCDEFG"):
        errors.append("DT-GIZA-25 must contain all seven published block types")
    if core.get("archive", {}).get("reported_block_count") != 173:
        errors.append("DT-GIZA-25 reported block count must be 173")
    count_scope = core.get("archive", {}).get("count_scope", {})
    if "Sphinx Temple" not in count_scope.get("applies_to", "") or "combined count" not in count_scope.get("does_not_mean", ""):
        errors.append("DT-GIZA-26: 173-block count must be scoped to the Sphinx Temple study only")
    if "does not provide a total" not in count_scope.get("later_mapping", "").lower():
        errors.append("DT-GIZA-26: later two-temple remapping must not be assigned an invented total")
    numbering = core.get("archive", {}).get("bed_numbering_warning", {})
    if numbering.get("status") != "two-numbering-systems-must-not-be-mixed":
        errors.append("DT-GIZA-26: Aigner/Gauri bed numbering distinction missing")
    if core.get("archive", {}).get("primary_report_status") != "cited-as-report-on-file-at-AERA; not recovered in this project":
        errors.append("DT-GIZA-26: Aigner 1980 report recovery status must remain explicit")
    if core.get("archive", {}).get("block_level_original_dataset_recovered") is not False:
        errors.append("DT-GIZA-25 must not claim recovery of the original block-level dataset")
    guards = core.get("guardrails", {})
    if any(guards.get(k) is not False for k in ("original_173_block_log_claimed_present", "unique_quarry_provenance_claimed", "all_blocks_assumed_local", "construction_sequence_proven", "map_georeferencing_performed")):
        errors.append("DT-GIZA-25 provenance and spatial guardrails must remain closed")
    print(f"Checked DT-GIZA-25: {core_audit.get('reported_blocks', 0)} reported blocks, {core_audit.get('block_types', 0)} types; original logs not recovered")
except (json.JSONDecodeError, OSError, TypeError) as exc:
    errors.append(f"DT-GIZA-25 core-block evidence missing or invalid: {exc}")

# DT-GIZA-06: evidence-constrained geology model.
try:
    geology_model = json.loads((ROOT / "data" / "drumm-geology-model.json").read_text(encoding="utf-8"))
    geology_audit = json.loads((ROOT / "data" / "drumm-geology-model-audit.json").read_text(encoding="utf-8"))
    if geology_audit.get("status") != "geology-model-validated":
        errors.append("DT-GIZA-06 geology model audit did not pass")
    if len(geology_model.get("evidence", [])) < 4 or len(geology_model.get("layers", [])) != 3:
        errors.append("DT-GIZA-06 evidence register or conceptual layers incomplete")
    water = geology_model.get("water_profile", {})
    if {x.get("id") for x in water.get("plottable_points", [])} != {"WT-01", "WT-02", "WT-03"}:
        errors.append("DT-GIZA-06 only three chainage-known water observations may be plotted")
    if water.get("unlocated_water_observation", {}).get("id") != "WT-06" or water.get("interpolation_performed") is not False:
        errors.append("DT-GIZA-06 unlocated water observation/interpolation safeguards failed")
    guards = geology_model.get("guardrails", {})
    if any(guards.get(k) is not False for k in ("georeferencing_performed", "continuous_groundwater_surface_created", "unmeasured_layer_thicknesses_invented", "ancient_conductive_route_claimed", "artificial_subsurface_network_claimed", "3d_site_reconstruction_claimed")):
        errors.append("DT-GIZA-06 spatial and interpretation guardrails must remain closed")
    print(f"Checked DT-GIZA-06 geology model: {len(geology_model.get('evidence', []))} evidence records; no interpolation/georeferencing")
except (json.JSONDecodeError, OSError, TypeError) as exc:
    errors.append(f"DT-GIZA-06 geology model missing or invalid: {exc}")

# DT-GIZA-07: lightning nitrogen and mineral chemistry scenario model.
try:
    atmosphere = json.loads((ROOT / "data" / "drumm-atmospheric-model.json").read_text(encoding="utf-8"))
    atmosphere_audit = json.loads((ROOT / "data" / "drumm-atmospheric-model-audit.json").read_text(encoding="utf-8"))
    if atmosphere_audit.get("status") != "atmospheric-model-validated":
        errors.append("DT-GIZA-07 atmospheric model audit did not pass")
    pe = atmosphere.get("published_parameters", {}).get("lightning_nox_production_efficiency_mol_per_flash", {})
    if (pe.get("min"), pe.get("max"), pe.get("central")) != (150, 350, 250):
        errors.append("DT-GIZA-07 published lightning NOx range is missing or altered")
    if len(atmosphere.get("evidence", [])) < 5:
        errors.append("DT-GIZA-07 evidence register is incomplete")
    if len(atmosphere.get("limitations", [])) < 7:
        errors.append("DT-GIZA-07 required limitations are missing")
    if atmosphere.get("scenario_defaults", {}).get("source_footprint_flashes_per_year", {}).get("status", "").find("no Giza local annual flash count") < 0:
        errors.append("DT-GIZA-07 local flash count must remain a scenario input")
    if "not a predicted field yield" not in atmosphere.get("model_equations", {}).get("pyrite_ceiling_note", ""):
        errors.append("DT-GIZA-07 pyrite output must remain a stoichiometric ceiling")
    print(f"Checked DT-GIZA-07 atmospheric model: {len(atmosphere.get('evidence', []))} evidence records; local flash/deposition inputs remain assumptions")
except (json.JSONDecodeError, OSError, TypeError) as exc:
    errors.append(f"DT-GIZA-07 atmospheric model missing or invalid: {exc}")

if errors:
    print("\n".join(errors), file=sys.stderr)
    sys.exit(1)
print("SoBelow static validation passed.")
