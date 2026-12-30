#!/usr/bin/env python3
"""Lightweight static checks for the SoBelow GitHub Pages site."""
from collections import Counter
from pathlib import Path
import re
import subprocess
import tempfile
import sys

ROOT = Path(__file__).resolve().parents[1]
FILES = [ROOT / "index.html", ROOT / "drumm-giza.html"]
SCRIPT_RE = re.compile(r"<script\\b([^>]*)>([\\s\\S]*?)</script\\s*>", re.I)
ID_RE = re.compile(r"""\\bid\\s*=\\s*["']([^"']+)["']""", re.I)
HREF_RE = re.compile(r"""\\bhref\\s*=\\s*["']#([^"']+)["']""", re.I)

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
    id_set = set(ids)
    missing = sorted(set(HREF_RE.findall(source)) - id_set)
    if missing:
        errors.append(f"{path.name}: fragment links without matching ids: {', '.join(missing)}")

    scripts = [body for attrs, body in SCRIPT_RE.findall(source)
               if body.strip() and not re.search(r"""\\bsrc\\s*=""", attrs, re.I)]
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
            errors.append(f"{path.name}: inline script {number} failed Node syntax check:\\n{detail}")
    print(f"Checked {path.name}: {len(ids)} ids, {len(scripts)} inline scripts")

if errors:
    print("\\n".join(errors), file=sys.stderr)
    sys.exit(1)
print("SoBelow static validation passed.")
