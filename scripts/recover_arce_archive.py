#!/usr/bin/env python3
"""Recover ARCE Sphinx Zenodo manifests and Open Context crosswalks.

Downloads only small JSON metadata/crosswalk files. It does not download archive
photographs, drawings or other binary media. Outputs are generated at build time.
"""
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
CATALOG_PATH = ROOT / "data" / "giza-data-catalog.json"
OUTPUT_PATH = ROOT / "data" / "arce-sphinx-archive-audit.json"
USER_AGENT = "SoBelow-Research-Audit/1.0 (public research metadata retrieval)"
TIMEOUT = 45

def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as response:
        raw = response.read()
        return json.loads(raw.decode("utf-8")), raw

def safe_text(value):
    if value is None:
        return ""
    if isinstance(value, (str, int, float, bool)):
        return str(value)
    return json.dumps(value, ensure_ascii=False)

def main():
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    sphinx = next(r for r in catalog["records"] if r["id"] == "DT-DATA-004")
    results = []
    manifests_ok = crosswalks_ok = 0

    for part in sphinx["archive_parts"]:
        recid = part["doi"].rsplit(".", 1)[-1]
        item = {
            "part": part["part"], "record_id": recid, "doi": part["doi"],
            "record_url": part["url"], "manifest_status": "not-retrieved",
            "files": [], "crosswalk_status": "not-found",
            "crosswalk_filename": None, "crosswalk_entry_count": None,
            "crosswalk_summary": [], "error": None
        }
        try:
            record, _ = get_json(f"https://zenodo.org/api/records/{recid}")
            metadata = record.get("metadata", {})
            item["record_title"] = metadata.get("title")
            item["publication_date"] = metadata.get("publication_date")
            item["license"] = (metadata.get("license") or {}).get("id") if isinstance(metadata.get("license"), dict) else metadata.get("license")
            item["access_right"] = metadata.get("access_right")
            files = record.get("files") or []
            item["manifest_status"] = "retrieved"
            manifests_ok += 1
            for f in files:
                links = f.get("links") or {}
                item["files"].append({
                    "key": f.get("key"),
                    "size_bytes": f.get("size"),
                    "checksum": f.get("checksum"),
                    "mimetype": f.get("type") or f.get("mimetype"),
                    "download_url": links.get("download") or links.get("self"),
                    "preview_url": links.get("preview")
                })
            cross = next((f for f in files if (f.get("key") or "").lower().endswith("zenodo-oc-files.json")), None)
            if cross:
                links = cross.get("links") or {}
                url = links.get("download") or links.get("self")
                if url:
                    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
                    with urllib.request.urlopen(req, timeout=TIMEOUT) as response:
                        raw = response.read()
                    parsed = json.loads(raw.decode("utf-8-sig"))
                    item["crosswalk_status"] = "retrieved-and-parsed"
                    item["crosswalk_filename"] = cross.get("key")
                    item["crosswalk_bytes"] = len(raw)
                    item["crosswalk_sha256"] = hashlib.sha256(raw).hexdigest()
                    item["crosswalk_entry_count"] = len(parsed) if isinstance(parsed, (list, dict)) else None
                    if isinstance(parsed, list):
                        rows = parsed
                    elif isinstance(parsed, dict):
                        rows = next((v for v in parsed.values() if isinstance(v, list)), [])
                    else:
                        rows = []
                    # Preserve the crosswalk itself; summarise likely fields without assuming schema.
                    item["crosswalk_summary"] = [
                        {str(k): safe_text(v)[:500] for k, v in row.items()}
                        for row in rows[:100] if isinstance(row, dict)
                    ]
                    item["crosswalk_full"] = parsed
                    crosswalks_ok += 1
                else:
                    item["crosswalk_status"] = "listed-without-download-link"
            else:
                item["crosswalk_status"] = "not-listed-in-record-manifest"
        except (urllib.error.URLError, TimeoutError, OSError, ValueError, KeyError) as exc:
            item["error"] = f"{type(exc).__name__}: {exc}"
        results.append(item)
        time.sleep(0.25)

    total_files = sum(len(x["files"]) for x in results)
    catalog["updated_utc"] = datetime.now(timezone.utc).date().isoformat()
    sphinx["archive_audit_summary"] = {
        "checked_utc": datetime.now(timezone.utc).isoformat(),
        "deposits_total": len(results),
        "record_pages_individually_checked": sum(1 for x in results if x.get("record_title")),
        "file_manifests_downloaded": manifests_ok,
        "crosswalk_manifests_parsed": crosswalks_ok,
        "listed_file_count": total_files,
        "source_files_ingested": 0,
        "note": "Zenodo record manifests and Open Context crosswalk JSON are retrieved by the build audit. Binary photographs, drawings and survey files are not downloaded or treated as ingested. A crosswalk is metadata linking archive media to Open Context records; it is not itself the source image or measurement."
    }
    for result in results:
        part = next(p for p in sphinx["archive_parts"] if p["part"] == result["part"])
        part["audit_status"] = result["manifest_status"] + "; " + result["crosswalk_status"]
        part["observed_content"] = (
            f'{result.get("record_title") or "Zenodo record"}: {len(result["files"])} files listed; '
            f'crosswalk {result["crosswalk_status"]}. '
            + (f'Crosswalk entries: {result["crosswalk_entry_count"]}.' if result["crosswalk_entry_count"] is not None else "")
            + (f' Retrieval note: {result["error"]}' if result.get("error") else "")
        )
    CATALOG_PATH.write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    OUTPUT_PATH.write_text(json.dumps({
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "purpose": "ARCE Sphinx archive manifest and Open Context crosswalk recovery",
        "binary_source_files_downloaded": 0,
        "deposits": results
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"ARCE archive audit: {manifests_ok}/7 record manifests; {crosswalks_ok}/7 crosswalks; {total_files} listed files; 0 binary source files downloaded.")

if __name__ == "__main__":
    main()
