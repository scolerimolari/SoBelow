#!/usr/bin/env python3
"""DT-GIZA-28: verify selected original temple drawings and archive previews."""
from datetime import datetime, timezone
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
archive_path = DATA / "arce-sphinx-archive-audit.json"
if not archive_path.is_file():
    raise SystemExit("ARCE archive audit missing; recovery must run first.")
archive = json.loads(archive_path.read_text(encoding="utf-8"))
assets = {x.get("filename"): x for x in archive.get("downloaded_assets", [])}
targets = [
    {"id": "d-st-001", "temple": "Sphinx Temple", "role": "field drawing of temple masonry exposure", "filename": "d-st-001-preview.jpg", "kind": "preview"},
    {"id": "d-st-006", "temple": "Sphinx Temple", "role": "north colonnade masonry exposure", "filename": "d-st-006-preview.jpg", "kind": "preview"},
    {"id": "d-st-010", "temple": "Sphinx Temple", "role": "north colonnade masonry exposure", "filename": "d-st-010-preview.jpg", "kind": "preview"},
    {"id": "d-st-014", "temple": "Sphinx Temple", "role": "north colonnade masonry plan/exposure drawing", "filename": "d-st-014.tif", "kind": "original"},
    {"id": "d-st-014-preview", "temple": "Sphinx Temple", "role": "mobile preview of d-st-014", "filename": "d-st-014-preview.jpg", "kind": "preview"},
    {"id": "d-kvt-006", "temple": "Khafre Valley Temple", "role": "temple plan showing stone boundaries and labelled level values", "filename": "d-kvt-006.tif", "kind": "original"},
    {"id": "d-kvt-006-preview", "temple": "Khafre Valley Temple", "role": "mobile preview of d-kvt-006", "filename": "d-kvt-006-preview.jpg", "kind": "preview"},
    {"id": "d-kvt-007", "temple": "Khafre Valley Temple", "role": "temple plan with numbered masonry units", "filename": "d-kvt-007.tif", "kind": "original"},
    {"id": "d-kvt-007-preview", "temple": "Khafre Valley Temple", "role": "mobile preview of d-kvt-007", "filename": "d-kvt-007-preview.jpg", "kind": "preview"}
]
issues = []
warnings = []
records = []
for target in targets:
    asset = assets.get(target["filename"])
    if not asset or asset.get("status") != "downloaded":
        (issues if target["kind"] == "original" else warnings).append(target["id"] + ": selected archive asset not downloaded.")
    elif target["kind"] == "original" and asset.get("checksum_verified") is not True:
        issues.append(target["id"] + ": original TIFF checksum not verified against archive manifest.")
    records.append({
        **target,
        "status": asset.get("status") if asset else "missing",
        "bytes": asset.get("bytes") if asset else None,
        "sha256": asset.get("sha256") if asset else None,
        "md5": asset.get("md5") if asset else None,
        "checksum_verified": asset.get("checksum_verified") if asset else False,
        "site_path": asset.get("site_path") if asset else None,
        "source_url": asset.get("source_url") if asset else None,
        "metadata_size_matches_actual": asset.get("metadata_size_matches_actual") if asset else None
    })
report = {
    "dataset_id": "SOBELOW-DT-GIZA-28-TEMPLE-DRAWING-RECOVERY",
    "version": "1.0.0",
    "generated_utc": datetime.now(timezone.utc).isoformat(),
    "status": "originals-verified-previews-incomplete" if not issues and warnings else ("selected-temple-drawings-verified" if not issues else "review-required"),
    "selected_asset_count": len(records),
    "original_tiff_count": sum(1 for x in records if x["kind"] == "original" and x["checksum_verified"] is True),
    "browser_preview_count": sum(1 for x in records if x["kind"] == "preview" and x["status"] == "downloaded"),
    "records": records,
    "interpretation_limits": [
        "The selected drawings are a targeted sample, not the complete temple archive.",
        "The Sphinx Temple field sheets document local exposures and masonry observations; they are not, by themselves, the complete 1:100 master plan.",
        "The Khafre Valley Temple plans are useful for comparing masonry layout and numbered units, but block-to-geology provenance must not be inferred from the drawing alone.",
        "No drawing has been georeferenced or used to transform the local ARCE grid."
    ],
    "issues": issues,
    "warnings": warnings
}
(DATA / "sphinx-temple-drawing-recovery-audit.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print("DT-GIZA-28 temple drawing recovery: " + report["status"] + "; " + str(report["original_tiff_count"]) + " checksum-verified originals; " + str(report["browser_preview_count"]) + " previews.")
if issues:
    raise SystemExit(1)
