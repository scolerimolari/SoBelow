#!/usr/bin/env python3
"""Acquire the published GPMP control-monument KMZ and audit its contents.

The download URL is resolved from Glen Dash Foundation's published survey
index at runtime; no guessed asset URL is embedded here. Raw source and
derived audit JSON are kept together for provenance and uploaded as a CI
artifact. This script does not transform or register coordinate systems.
"""
from __future__ import annotations
import hashlib
import html
import json
import re
import subprocess
import sys
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

INDEX_URL = "https://www.dashfoundation.org/Surveys-at-Giza.htm"
OUT = Path("build/gpmp-control")
USER_AGENT = "SoBelow-research-data-acquisition/1.0 (+https://github.com/scolerimolari/SoBelow)"

class SurveyIndexParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.heading = ""
        self.heading_tag = None
        self.capture_heading = False
        self.links = []
        self.anchor_href = None
        self.anchor_text = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in ("h1", "h2", "h3", "h4"):
            self.heading_tag = tag
            self.capture_heading = True
            self.heading = ""
        if tag == "a":
            self.anchor_href = attrs.get("href")
            self.anchor_text = []

    def handle_data(self, data):
        if self.capture_heading:
            self.heading += data
        if self.anchor_href is not None:
            self.anchor_text.append(data)

    def handle_endtag(self, tag):
        if self.heading_tag == tag:
            self.heading = re.sub(r"\\s+", " ", self.heading).strip()
            self.heading_tag = None
            self.capture_heading = False
        if tag == "a" and self.anchor_href is not None:
            self.links.append({
                "heading": self.heading,
                "href": self.anchor_href,
                "text": re.sub(r"\\s+", " ", " ".join(self.anchor_text)).strip()
            })
            self.anchor_href = None
            self.anchor_text = []

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(INDEX_URL, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=45) as response:
        page = response.read().decode("utf-8", errors="replace")
        page_url = response.geturl()
    parser = SurveyIndexParser()
    parser.feed(page)
    candidates = [x for x in parser.links
                  if "gpmp control monuments" in x["heading"].lower()
                  and x["href"] and (".kmz" in x["href"].lower() or "download" in x["text"].lower())]
    if not candidates:
        # Some site revisions omit heading context from the download anchor;
        # only accept a KMZ link adjacent to the exact section's text.
        section = re.search(r"GPMP Control Monuments.{0,2500}", page, re.I | re.S)
        if section:
            match = re.search(r'href=["\\']([^"\\']+\\.kmz(?:\\?[^"\\']*)?)["\\']', section.group(0), re.I)
            if match:
                from urllib.parse import urljoin
                candidates = [{"heading": "GPMP Control Monuments",
                               "href": urljoin(page_url, html.unescape(match.group(1))),
                               "text": "section KMZ link"}]
    if not candidates:
        raise SystemExit("Could not resolve GPMP Control Monuments KMZ from the published index; no fallback URL guessed.")
    from urllib.parse import urljoin
    href = urljoin(page_url, html.unescape(candidates[0]["href"]))
    req = urllib.request.Request(href, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=90) as response:
        payload = response.read()
        source_url = response.geturl()
    if not payload.startswith(b"PK\\x03\\x04"):
        raise SystemExit("Resolved download is not a ZIP/KMZ archive; refusing to ingest.")
    kmz = OUT / "GPMP-Control-Monuments.kmz"
    kmz.write_bytes(payload)
    sha = hashlib.sha256(payload).hexdigest()
    manifest = {
        "dataset": "GPMP Control Monuments",
        "index_url": INDEX_URL,
        "index_final_url": page_url,
        "download_url": source_url,
        "filename": kmz.name,
        "bytes": len(payload),
        "sha256": sha,
        "acquired_utc": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(),
        "coordinate_policy": "Preserve KML coordinates and GPMP grid candidates separately; no transformation or registration is performed."
    }
    (OUT / "source-manifest.json").write_text(json.dumps(manifest, indent=2) + "\\n", encoding="utf-8")
    subprocess.run([sys.executable, "scripts/ingest_giza_kmz.py", str(kmz),
                    "--output", str(OUT / "gpmp-control-audit.json")], check=True)
    print(json.dumps({"status": "acquired-and-audited", **manifest}))

if __name__ == "__main__":
    main()
