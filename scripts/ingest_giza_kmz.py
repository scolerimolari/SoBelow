#!/usr/bin/env python3
"""Audit GPMP/Glen Dash KMZ placemarks without silently registering survey grids.

Usage:
  python scripts/ingest_giza_kmz.py input.kmz --output data/derived/name.json

This is an extraction/audit tool, not a coordinate transformation tool. KML
longitude/latitude are preserved separately from any GPMP grid values parsed
from placemark text. Unparsed descriptions are retained for manual review.
"""
from __future__ import annotations
import argparse, hashlib, html, json, re, zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

KML_NS = {'k': 'http://www.opengis.net/kml/2.2'}
GRID_PATTERNS = [
    re.compile(r'\bNorth(?:ing)?\s*[:=]?\s*(-?\d[\d,]*(?:\.\d+)?)\s*(?:m|metres?)?\b.*?\bEast(?:ing)?\s*[:=]?\s*(-?\d[\d,]*(?:\.\d+)?)', re.I|re.S),
    re.compile(r'\bN\s*[:=]\s*(-?\d[\d,]*(?:\.\d+)?)\s*(?:m)?\s*[,;/]\s*E\s*[:=]\s*(-?\d[\d,]*(?:\.\d+)?)', re.I),
]

def num(s):
    return float(s.replace(',', ''))

def parse_grid(desc):
    plain = re.sub(r'<[^>]+>', ' ', html.unescape(desc or ''))
    plain = re.sub(r'\s+', ' ', plain)
    for pat in GRID_PATTERNS:
        m = pat.search(plain)
        if m:
            return {'northing_m': num(m.group(1)), 'easting_m': num(m.group(2)), 'parse_status': 'pattern-match-review-required'}
    return {'northing_m': None, 'easting_m': None, 'parse_status': 'not-parsed'}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('kmz', type=Path)
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args()
    raw = args.kmz.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    with zipfile.ZipFile(args.kmz) as z:
        kml_names = [n for n in z.namelist() if n.lower().endswith('.kml')]
        if not kml_names:
            raise SystemExit('No KML member found in KMZ')
        root = ET.fromstring(z.read(kml_names[0]))
    features = []
    for pm in root.findall('.//k:Placemark', KML_NS):
        name = pm.findtext('k:name', default='', namespaces=KML_NS)
        desc = pm.findtext('k:description', default='', namespaces=KML_NS)
        coords = []
        for node in pm.findall('.//k:Point/k:coordinates', KML_NS):
            for token in (node.text or '').split():
                bits = token.split(',')
                if len(bits) >= 2:
                    try:
                        coords.append({'longitude_deg': float(bits[0]), 'latitude_deg': float(bits[1]),
                                       'altitude_m': float(bits[2]) if len(bits)>2 and bits[2] else None})
                    except ValueError:
                        pass
        features.append({'name': name, 'kml_coordinates': coords,
                         'gpmp_grid_candidate': parse_grid(desc),
                         'description_raw': desc,
                         'geometry_types': sorted({e.tag.rsplit('}',1)[-1] for e in pm.iter()
                                                   if e.tag.rsplit('}',1)[-1] in ('Point','LineString','Polygon')})})
    out = {'schema_version':'1.0.0','source_file':args.kmz.name,'sha256':digest,
           'source_crs_kml':'OGC KML longitude/latitude (normally WGS84; verify source metadata)',
           'gpmp_grid_crs':'unverified local grid; parsed values are candidates only',
           'registration_status':'NOT REGISTERED','placemark_count':len(features),
           'features':features}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(out, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
    print(json.dumps({'output':str(args.output),'sha256':digest,'placemarks':len(features),
                      'grid_candidates':sum(f['gpmp_grid_candidate']['northing_m'] is not None for f in features),
                      'registration':'NOT REGISTERED'}))

if __name__ == '__main__':
    main()
