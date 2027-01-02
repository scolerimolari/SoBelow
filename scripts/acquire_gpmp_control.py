#!/usr/bin/env python3
"""Acquire the published GPMP control-monument KMZ and audit its contents."""
from __future__ import annotations
import hashlib
import html
import json
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin
from datetime import datetime, timezone

INDEX_URL = "https://www.dashfoundation.com/archaeology/survey.html"
OUT = Path("build/gpmp-control")
USER_AGENT = "SoBelow-research-data-acquisition/1.2 (+https://github.com/scolerimolari/SoBelow)"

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
        if tag in ("h1", "h2", "h3", "h4", "h5"):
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
            self.heading = re.sub(r"\s+", " ", self.heading).strip()
            self.heading_tag = None
            self.capture_heading = False
        if tag == "a" and self.anchor_href is not None:
            self.links.append({
                "heading": self.heading,
                "href": self.anchor_href,
                "text": re.sub(r"\s+", " ", " ".join(self.anchor_text)).strip()
            })
            self.anchor_href = None
            self.anchor_text = []

def fetch(url, timeout):
    last_error = None
    for attempt in range(1, 6):
        try:
            req = urllib.request.Request(url, headers={
                "User-Agent": USER_AGENT,
                "Accept": "text/html,application/vnd.google-earth.kmz,application/octet-stream,*/*"
            })
            with urllib.request.urlopen(req, timeout=timeout) as response:
                return response.read(), response.geturl()
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as exc:
            last_error = exc
            if attempt == 5:
                break
            delay = min(2 ** (attempt - 1), 12)
            print(f"Fetch attempt {attempt}/5 failed for {url}: {exc}; retrying in {delay}s",
                  file=sys.stderr, flush=True)
            time.sleep(delay)
    raise RuntimeError(f"Could not fetch {url} after 5 attempts: {last_error}")

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    page_bytes, page_url = fetch(INDEX_URL, 45)
    page = page_bytes.decode("utf-8", errors="replace")
    parser = SurveyIndexParser()
    parser.feed(page)
    candidates = [
        item for item in parser.links
        if "gpmp control monuments" in item["heading"].lower()
        and item["href"]
        and (".kmz" in item["href"].lower() or "download" in item["text"].lower())
    ]
    if not candidates:
        # Restrict fallback extraction to the GPMP section; never guess a URL.
        section = re.search(r"GPMP Control Monuments.{0,5000}", page, re.I | re.S)
        if section:
            match = re.search(r"""href=["']([^"']+\.kmz(?:\?[^"']*)?)["']""",
                              section.group(0), re.I)
            if match:
                candidates = [{"href": match.group(1)}]
    if not candidates:
        raise SystemExit("Could not resolve the GPMP Control Monuments KMZ from the published index; no fallback URL guessed.")

    href = urljoin(page_url, html.unescape(candidates[0]["href"]))
    payload, source_url = fetch(href, 90)
    if not payload.startswith(b"PK\x03\x04"):
        raise SystemExit("Resolved download is not a ZIP/KMZ archive; refusing to ingest.")

    kmz = OUT / "GPMP-Control-Monuments.kmz"
    kmz.write_bytes(payload)
    manifest = {
        "dataset": "GPMP Control Monuments",
        "index_url": INDEX_URL,
        "index_final_url": page_url,
        "download_url": source_url,
        "filename": kmz.name,
        "bytes": len(payload),
        "sha256": hashlib.sha256(payload).hexdigest(),
        "acquired_utc": datetime.now(timezone.utc).isoformat(),
        "coordinate_policy": "Preserve KML coordinates and GPMP grid candidates separately; no transformation or registration is performed."
    }
    (OUT / "source-manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    subprocess.run([
        sys.executable, "scripts/ingest_giza_kmz.py", str(kmz),
        "--output", str(OUT / "gpmp-control-audit.json")
    ], check=True)
    print(json.dumps({"status": "acquired-and-audited", **manifest}))

if __name__ == "__main__":
    main()
