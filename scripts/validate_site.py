#!/usr/bin/env python3
"""Static integrity checks for the SoBelow GitHub Pages research app."""
from collections import Counter
from pathlib import Path
import re
import subprocess
import tempfile
import sys

ROOT = Path(__file__).resolve().parents[1]
FILES = [ROOT / "index.html", ROOT / "drumm-giza.html"]
REQUIRED_IDS = {
    "index.html": ["surveyAtlas", "coupledLab", "predictionBench", "spatialIntelligence", "stage4Mechanisms"],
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
        for section_id in ("surveyAtlas", "spatialIntelligence", "stage4Mechanisms"):
            position = source.find(f'id="{section_id}"')
            if main_start < 0 or main_end < 0 or not (main_start < position < main_end):
                errors.append(f"index.html: {section_id} must be inside the scrollable main workspace")
        stage4 = re.search(r"""<section[^>]+id=["']stage4Mechanisms["'][^>]*>\s*<div[^>]*class=["'][^"']*eyebrow""", source, re.I)
        if not stage4:
            errors.append("index.html: Stage 4 heading is not discoverable by the mobile section navigator")
        if source.find('sobelow-black-gold-blue-theme') > source.find('</head>'):
            errors.append("index.html: shared theme styles must remain in the document head")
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

if errors:
    print("\n".join(errors), file=sys.stderr)
    sys.exit(1)
print("SoBelow static validation passed.")
