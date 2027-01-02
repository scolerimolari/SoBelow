#!/usr/bin/env python3
"""Verify provenance and basic TIFF structure for ARCE Sphinx drawing d-gen-047."""
from datetime import datetime, timezone
from pathlib import Path
import json
import struct
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RECOVERED = DATA / "arce-sphinx-recovered"
archive = json.loads((DATA / "arce-sphinx-archive-audit.json").read_text(encoding="utf-8"))
assets = archive.get("downloaded_assets", [])
original = next((x for x in assets if x.get("filename") == "d-gen-047.tif"), None)
preview = next((x for x in assets if x.get("filename") == "d-gen-047-preview.jpg"), None)
issues = []
warnings = []
original_path = RECOVERED / "d-gen-047.tif"
preview_path = RECOVERED / "d-gen-047-preview.jpg"

def tiff_metadata(path):
    with path.open("rb") as f:
        header = f.read(8)
        if len(header) != 8 or header[:2] not in (b"II", b"MM"):
            raise ValueError("Not a classic TIFF header")
        endian = "<" if header[:2] == b"II" else ">"
        magic, ifd_offset = struct.unpack(endian + "HI", header[2:])
        if magic != 42:
            raise ValueError("Unsupported TIFF magic/version")
        f.seek(ifd_offset)
        count_raw = f.read(2)
        if len(count_raw) != 2:
            raise ValueError("Missing TIFF image directory")
        count = struct.unpack(endian + "H", count_raw)[0]
        tags = {}
        type_sizes = {1:1, 2:1, 3:2, 4:4, 5:8, 6:1, 7:1, 8:2, 9:4, 10:8, 11:4, 12:8}
        for _ in range(count):
            entry = f.read(12)
            if len(entry) != 12:
                raise ValueError("Truncated TIFF image directory")
            tag, typ, n, value = struct.unpack(endian + "HHII", entry)
            if tag not in (256, 257, 258, 259, 262, 274, 277):
                continue
            size = type_sizes.get(typ)
            if not size:
                continue
            total = size * n
            if total <= 4:
                raw = struct.pack(endian + "I", value)[:total]
            else:
                here = f.tell()
                f.seek(value)
                raw = f.read(total)
                f.seek(here)
            if typ == 3:
                vals = list(struct.unpack(endian + ("H" * n), raw))
            elif typ == 4:
                vals = list(struct.unpack(endian + ("I" * n), raw))
            else:
                vals = list(raw)
            tags[tag] = vals[0] if len(vals) == 1 else vals
        return {
            "byte_order": "little-endian" if endian == "<" else "big-endian",
            "width_px": tags.get(256), "height_px": tags.get(257),
            "bits_per_sample": tags.get(258), "compression_tag": tags.get(259),
            "photometric_interpretation_tag": tags.get(262),
            "orientation_tag": tags.get(274), "samples_per_pixel": tags.get(277)
        }

if not original or original.get("status") != "downloaded":
    issues.append("Original d-gen-047 TIFF was not recovered successfully.")
if not original or original.get("checksum_verified") is not True:
    issues.append("Original d-gen-047 TIFF checksum was not verified against the archive manifest.")
if not original_path.is_file():
    issues.append("Original d-gen-047 TIFF is missing from the recovered archive directory.")
if not preview_path.is_file() and original_path.is_file():
    # Create a lightweight browser preview from the checksum-verified source TIFF.
    # This is a derived display asset, not a replacement source or a georeferenced map.
    try:
        with Image.open(original_path) as source_image:
            source_image.seek(0)
            image = source_image.convert("RGB")
            image.thumbnail((1800, 2400), Image.Resampling.LANCZOS)
            image.save(preview_path, format="JPEG", quality=88, optimize=True)
        preview = {
            "filename": "d-gen-047-preview.jpg",
            "status": "generated-from-verified-original",
            "asset_type": "preview",
            "source_method": "local-thumbnail-from-checksum-verified-TIFF",
            "source_filename": "d-gen-047.tif",
            "width_px": image.width,
            "height_px": image.height,
            "note": "Derived browser preview; original TIFF remains authoritative."
        }
    except Exception as exc:
        warnings.append("Could not generate browser preview from the verified TIFF: " + str(exc)[:250])
if not preview_path.is_file():
    warnings.append("Browser preview of d-gen-047 is unavailable; original TIFF remains the authoritative asset.")
if preview_path.is_file():
    with preview_path.open("rb") as f:
        if not f.read(3) == bytes.fromhex("ffd8ff"):
            warnings.append("d-gen-047 preview does not have a valid JPEG signature.")

metadata = None
if original_path.is_file():
    try:
        metadata = tiff_metadata(original_path)
        if not metadata.get("width_px") or not metadata.get("height_px"):
            issues.append("TIFF width/height tags are missing.")
    except (OSError, ValueError, struct.error) as exc:
        issues.append("TIFF structure could not be read: " + str(exc))

report = {
    "dataset_id": "SOBELOW-DT-GIZA-23-GEOLOGICAL-MAP-AUDIT",
    "version": "1.0.0",
    "generated_utc": datetime.now(timezone.utc).isoformat(),
    "status": "source-and-preview-verified" if not issues and preview_path.is_file() else ("source-verified-preview-incomplete" if not issues else "review-required"),
    "drawing_id": "d-gen-047",
    "title": "SPHINX: GEOLOGIC MAP OF ROCK UNITS",
    "source": "Mark Lehner, ARCE Sphinx Project 1979–1983 Archive, Open Context; CC BY 4.0.",
    "source_url": "https://opencontext.org/media/48fb6172-647a-40f6-a576-e50d006a4f52",
    "original_asset": original,
    "preview_asset": preview,
    "preview_provenance": "Generated locally from the checksum-verified original TIFF when the hosted JPEG derivative was unavailable; preview is for browser display only.",
    "tiff_metadata": metadata,
    "map_scale": "not yet verified from original drawing",
    "map_crs": "unknown",
    "legend_review": "visually transcribed from the published Open Context preview; confirm fine detail against the checksum-verified original TIFF",
    "visually_identified_legend": [
        {"label": "Member I", "symbol": "solid grey fill", "status": "visible-on-preview"},
        {"label": "Member II", "symbol": "stippled fill", "status": "visible-on-preview"},
        {"label": "Member III", "symbol": "vertical-line pattern", "status": "visible-on-preview"},
        {"label": "Sand", "symbol": "dotted fill", "status": "visible-on-preview"},
        {"label": "Construction", "symbol": "unfilled outline", "status": "visible-on-preview"}
    ],
    "map_features_visible": ["Sphinx plan", "modern road", "mudbrick wall", "mudbrick temple", "sand deposits or sanded areas"],
    "scale_bar": {"labelled_range_m": [0, 50], "status": "visible-on-preview"},
    "orientation_marker": {"present": True, "cardinal_direction_verified": False},
    "interpretive_limit": "The map is a plan of mapped rock-unit distribution around the Sphinx enclosure. The preview does not establish geological age, absolute elevation, subsurface continuity, or any artificial underground structure.",
    "georeferencing_performed": False,
    "digitisation_performed": False,
    "status_note": "A verified image is not a registered map. Read the original legend, scale, orientation, grid annotations and control features before tracing geological boundaries.",
    "next_requirements": [
        "Transcribe the map legend and distinguish observed contacts from interpretive boundaries.",
        "Confirm printed scale, north arrow/orientation and any grid or coordinate annotations.",
        "Identify stable features shared with independently registered modern survey data.",
        "Record the original projection or local grid, if stated, and test control-point residuals.",
        "Digitise geological units only after map registration and preserve the original scan."
    ],
    "issues": issues,
    "warnings": warnings
}
(DATA / "arce-sphinx-geology-audit.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print("DT-GIZA-23 geological map audit: " + report["status"])
if issues:
    raise SystemExit(1)
