#!/usr/bin/env python3
"""Static integrity checks for the SoBelow GitHub Pages research app."""
from collections import Counter
import json
from pathlib import Path
import re
import subprocess
import tempfile
import sys

ROOT = Path(__file__).resolve().parents[1]
FILES = [ROOT / "index.html", ROOT / "drumm-giza.html"]
CATALOG = ROOT / "data" / "giza-data-catalog.json"
REQUIRED_IDS = {
    "index.html": ["surveyAtlas", "coupledLab", "predictionBench", "spatialIntelligence", "stage4Mechanisms", "dataAcquisition"],
    "drumm-giza.html": ["nodeInspector", "stormSimulator", "materialFlow", "modelBoundary"],
}
SCRIPT_RE = re.compile(r"<script\b([^>]*)>([\s\S]*?)</script\s*>", re.I)
ID_RE = re.compile(r"""\bid\s*=\s*["']([^"']+)["']""", re.I)
HREF_RE = re.compile(r"""\bhref\s*=\s*["']#([^"']+)["']""", re.I)
LINK_RE = re.compile(r"""\bhref\s*=\s*["']([^"']+)["']""", re.I)

errors = []
for path in FILES:
    if not path.is_file():
        errors.append(f"Missing required page: {path.name}")
        continue
    source = path.read_text(encoding="utf-8")
    ids = ID_RE.findall(source)
    duplicates = sorted(key for key, count in Counter(ids).items() if count > 1)
    if duplicates:
        errors.append(f"{path.name}: duplicate HTML ids: {', '.join(duplicates)}")

    missing = sorted(set(HREF_RE.findall(source)) - set(ids))
    required = sorted(set(REQUIRED_IDS.get(path.name, [])) - set(ids))
    if required:
        errors.append(f"{path.name}: required application sections missing: {', '.join(required)}")

    if path.name == "index.html":
        main_start = source.find("<main")
        main_end = source.find("</main>", main_start)
        for section_id in ("surveyAtlas", "spatialIntelligence", "stage4Mechanisms", "dataAcquisition"):
            position = source.find(f'id="{section_id}"')
            if main_start < 0 or main_end < 0 or not (main_start < position < main_end):
                errors.append(f"index.html: {section_id} must be inside the scrollable main workspace")
        stage4 = re.search(r"""<section[^>]+id=["']stage4Mechanisms["'][^>]*>\s*<div[^>]*class=["'][^"']*eyebrow""", source, re.I)
        if not stage4:
            errors.append("index.html: Stage 4 heading is not discoverable by the mobile section navigator")
        if source.find('sobelow-black-gold-blue-theme') > source.find('</head>'):
            errors.append("index.html: shared theme styles must remain in the document head")
        if "dataAcquisition:'Data acquisition'" not in source:
            errors.append("index.html: Stage 5 is missing from the mobile section navigator")
        if "link.rel='noopener noreferrer'" not in source:
            errors.append("index.html: Stage 5 source links must set noopener noreferrer")
        for token in ('data-dt4="electrical"', 'data-dt4="hydraulic"', 'data-dt4="chemical"', 'data-dt4="materials"'):
            if token not in source:
                errors.append(f"index.html: Stage 4 mechanism control missing: {token}")

    if re.search(r"""<a\b(?=[^>]*target=["']_blank["'])(?![^>]*rel=["'][^"']*noopener)[^>]*>""", source, re.I):
        errors.append(f"{path.name}: target=_blank link without rel=noopener")

    for link in LINK_RE.findall(source):
        if link.startswith(("#", "https://", "http://", "mailto:", "tel:", "data:")):
            continue
        relative = link.split("#", 1)[0].split("?", 1)[0]
        if not relative:
            continue
        target = (ROOT / relative).resolve()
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
                   "archive-identified-not-ingested", "report-only", "digitised-reference-only", "reference-only"}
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
        print(f"Checked Giza catalogue: {len(records)} source records")
    except (json.JSONDecodeError, OSError, AttributeError) as exc:
        errors.append(f"Giza catalogue: cannot parse source register: {exc}")

if errors:
    print("\n".join(errors), file=sys.stderr)
    sys.exit(1)
print("SoBelow static validation passed.")
