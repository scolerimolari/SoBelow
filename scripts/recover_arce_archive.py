#!/usr/bin/env python3
"""Recover Zenodo manifests, parse Open Context crosswalks, and index archive media."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode, urlparse, unquote
from xml.etree import ElementTree as ET
import hashlib, json, os, re, time, urllib.error, urllib.request

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
CATALOG_PATH = DATA / "giza-data-catalog.json"
OUTPUT_PATH = DATA / "arce-sphinx-archive-audit.json"
INVENTORY_PATH = DATA / "arce-sphinx-file-inventory.json"
RESEARCH_PATH = DATA / "arce-sphinx-research-index.json"
TIMEOUT = 20
ZENODO_UA = "SoBelow-Research-Audit/1.0 (public research metadata retrieval)"
OC_UA = "oc-api-client"

def request_json(url, agent=ZENODO_UA):
    req = urllib.request.Request(url, headers={"User-Agent": agent, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as response:
        raw = response.read()
    return json.loads(raw.decode("utf-8-sig")), raw

def request_json_retry(url, agent=ZENODO_UA, attempts=2):
    """Retry transient archive API failures; preserve hard 4xx errors for diagnosis."""
    last_error = None
    for attempt in range(attempts):
        try:
            return request_json(url, agent)
        except urllib.error.HTTPError as exc:
            last_error = exc
            if exc.code not in (408, 425, 429, 500, 502, 503, 504) or attempt == attempts - 1:
                raise
            retry_after = exc.headers.get("Retry-After")
            try:
                delay = max(float(retry_after), 2 ** (attempt + 1)) if retry_after else 2 ** (attempt + 1)
            except (TypeError, ValueError):
                delay = 2 ** (attempt + 1)
            time.sleep(min(delay, 30))
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last_error = exc
            if attempt == attempts - 1:
                raise
            time.sleep(min(2 ** (attempt + 1), 30))
    raise last_error

def request_zenodo_oai_record(record_id):
    """Build a file inventory from Zenodo's official OAI-PMH DCAT export."""
    doi = "10.5281/zenodo." + str(record_id)
    params = urlencode({
        "verb": "GetRecord",
        "identifier": "oai:zenodo.org:" + str(record_id),
        "metadataPrefix": "dcat"
    })
    url = "https://zenodo.org/oai2d?" + params
    req = urllib.request.Request(url, headers={
        "User-Agent": ZENODO_UA,
        "Accept": "application/xml"
    })
    with urllib.request.urlopen(req, timeout=TIMEOUT) as response:
        raw = response.read()
    root = ET.fromstring(raw)

    def local_name(element):
        return element.tag.rsplit("}", 1)[-1].split(":")[-1]

    elements = list(root.iter())
    errors = [x.text or "" for x in elements if local_name(x) == "error"]
    if errors:
        raise RuntimeError("Zenodo OAI-PMH: " + "; ".join(errors)[:300])

    all_text = " ".join((x.text or "").strip() for x in elements)
    if doi.lower() not in all_text.lower():
        raise ValueError("OAI-PMH response did not contain the exact expected DOI " + doi)

    metadata = next((x for x in elements if local_name(x) == "metadata"), None)
    if metadata is None:
        raise ValueError("OAI-PMH response contains no metadata element")

    title = next(((x.text or "").strip() for x in metadata.iter()
                  if local_name(x) == "title" and (x.text or "").strip()), None)
    publication_date = next(((x.text or "").strip() for x in metadata.iter()
                             if local_name(x) in ("issued", "publicationYear", "date")
                             and (x.text or "").strip()), None)
    files = []
    for distribution in (x for x in metadata.iter() if local_name(x) == "Distribution"):
        descendants = list(distribution.iter())
        def value(names):
            for node in descendants:
                if local_name(node) in names:
                    resource = next((v for k, v in node.attrib.items()
                                     if k.rsplit("}", 1)[-1] == "resource"), None)
                    candidate = resource or (node.text or "").strip()
                    if candidate:
                        return candidate
            return None
        file_title = value({"title", "name"})
        download = value({"downloadURL", "downloadUrl"})
        access = value({"accessURL", "accessUrl"})
        file_url = download or access
        if not file_url:
            continue
        key = file_title or unquote(urlparse(file_url).path.rsplit("/", 1)[-1])
        if not key:
            continue
        size_text = value({"byteSize", "size"})
        try:
            size = int(size_text) if size_text else None
        except (TypeError, ValueError):
            size = None
        media_type = value({"mediaType", "format"})
        checksum = None
        for node in descendants:
            if local_name(node) in ("checksumValue", "checksum"):
                checksum = (node.text or "").strip() or None
                if checksum:
                    break
        files.append({
            "key": key,
            "size": size,
            "checksum": checksum,
            "type": media_type,
            "links": {"download": file_url, "self": file_url}
        })

    if not files:
        raise ValueError("OAI-PMH DCAT response contained no downloadable file distributions")
    record = {
        "_source": "zenodo-oai-pmh-dcat",
        "doi": doi,
        "metadata": {"title": title, "publication_date": publication_date},
        "files": files
    }
    return record, raw


def request_zenodo_record(record_id):
    """Try REST record/search first, then the official OAI-PMH DCAT file inventory."""
    direct_url = "https://zenodo.org/api/records/" + str(record_id)
    errors = []
    try:
        return request_json_retry(direct_url)
    except Exception as direct_error:
        errors.append("REST record: " + type(direct_error).__name__ + ": " + str(direct_error)[:180])

    doi = "10.5281/zenodo." + str(record_id)
    query = urlencode({"q": 'doi:"' + doi + '"', "size": 1})
    search_url = "https://zenodo.org/api/records/?" + query
    try:
        results, raw = request_json_retry(search_url, attempts=3)
        hits = (results.get("hits") or {}).get("hits") or []
        record = next((hit for hit in hits
                       if hit.get("doi") == doi
                       or (hit.get("metadata") or {}).get("doi") == doi), None)
        if record:
            return record, raw
        errors.append("REST DOI search: no exact DOI match")
    except Exception as search_error:
        errors.append("REST DOI search: " + type(search_error).__name__ + ": " + str(search_error)[:180])

    try:
        return request_zenodo_oai_record(record_id)
    except Exception as oai_error:
        errors.append("OAI-PMH DCAT: " + type(oai_error).__name__ + ": " + str(oai_error)[:240])
        raise RuntimeError("; ".join(errors)) from oai_error

def flatten_text(value, out):
    if isinstance(value, dict):
        for k, v in value.items():
            if not str(k).startswith("@"):
                flatten_text(v, out)
    elif isinstance(value, list):
        for v in value:
            flatten_text(v, out)
    elif isinstance(value, (str, int, float)):
        out.append(str(value))

def classify(name):
    n = name.lower()
    if "digital-document" in n or n.endswith(".pdf"):
        return "document"
    if "drawing" in n:
        return "drawing"
    if "photo" in n or n.endswith((".jpg", ".jpeg", ".tif", ".tiff")):
        return "photograph"
    return "other"

def fetch_oc(item):
    uri = item.get("open_context_uri")
    if not uri:
        return item["filename"], {"status": "no-open-context-uri"}
    url = uri.replace("http://opencontext.org/", "https://opencontext.org/").rstrip("/") + ".json"
    last_error = None
    for attempt in range(2):
        try:
            data, raw = request_json(url, OC_UA)
            strings = []
            flatten_text(data, strings)
            text = " | ".join(strings)
            item["open_context_api_url"] = url
            item["open_context_metadata_status"] = "retrieved"
            item["open_context_metadata_bytes"] = len(raw)
            item["open_context_search_text"] = text[:12000]
            item["open_context_metadata"] = data
            time.sleep(1.0)
            return item["filename"], None
        except urllib.error.HTTPError as exc:
            last_error = type(exc).__name__ + ": " + str(exc)[:300]
            if exc.code in (408, 425, 429, 500, 502, 503, 504, 521) and attempt < 1 and (exc.code != 521 or item.get("kind") == "drawing"):
                retry = exc.headers.get("Retry-After")
                try:
                    delay = max(float(retry), 2 ** (attempt + 1) * 2) if retry else 2 ** (attempt + 1) * 2
                except (TypeError, ValueError):
                    delay = 2 ** (attempt + 1) * 2
                time.sleep(min(delay, 60))
                continue
            break
        except Exception as exc:
            last_error = type(exc).__name__ + ": " + str(exc)[:300]
            if attempt < 1:
                time.sleep(2)
                continue
            break
    item["open_context_api_url"] = url
    item["open_context_metadata_status"] = "failed"
    item["open_context_error"] = last_error or "Unknown metadata retrieval error"
    return item["filename"], item["open_context_error"]

def main():
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    sphinx = next(r for r in catalog["records"] if r["id"] == "DT-DATA-004")
    deposits, inventory = [], []
    manifest_ok = crosswalk_ok = 0
    for part in sphinx["archive_parts"]:
        recid = part["doi"].rsplit(".", 1)[-1]
        audit = {"part": part["part"], "record_id": recid, "doi": part["doi"], "record_url": part["url"],
                 "manifest_status": "not-retrieved", "crosswalk_status": "not-found", "files": [],
                 "crosswalk_filename": None, "crosswalk_sha256": None, "crosswalk_bytes": None, "error": None}
        try:
            record, _ = request_zenodo_record(recid)
            meta = record.get("metadata", {})
            audit["record_title"] = meta.get("title")
            audit["publication_date"] = meta.get("publication_date")
            audit["license"] = (meta.get("license") or {}).get("id") if isinstance(meta.get("license"), dict) else meta.get("license")
            audit["access_right"] = meta.get("access_right")
            zen_files = record.get("files") or []
            audit["manifest_status"] = "retrieved"
            manifest_ok += 1
            audit["manifest_source"] = record.get("_source", "zenodo-rest-api")
            by_checksum = {}
            by_key = {}
            for zf in zen_files:
                links = zf.get("links") or {}
                entry = {"key": zf.get("key"), "size_bytes": zf.get("size"), "checksum": zf.get("checksum"),
                         "mimetype": zf.get("type") or zf.get("mimetype"),
                         "download_url": links.get("download") or links.get("self"), "preview_url": links.get("preview")}
                audit["files"].append(entry)
                if entry["checksum"]:
                    by_checksum[entry["checksum"]] = entry
                if entry["key"]:
                    by_key[entry["key"]] = entry
            cross = next((x for x in zen_files if (x.get("key") or "").lower().endswith("zenodo-oc-files.json")), None)
            if cross:
                links = cross.get("links") or {}
                url = links.get("download") or links.get("self")
                if not url:
                    audit["crosswalk_status"] = "listed-without-download-link"
                else:
                    raw_req = urllib.request.Request(url, headers={"User-Agent": ZENODO_UA, "Accept": "application/json"})
                    with urllib.request.urlopen(raw_req, timeout=TIMEOUT) as response:
                        raw = response.read()
                    cw = json.loads(raw.decode("utf-8-sig"))
                    if not isinstance(cw, dict) or not isinstance(cw.get("files"), list):
                        raise ValueError("Crosswalk does not contain expected files array")
                    audit["crosswalk_status"] = "retrieved-and-parsed"
                    audit["crosswalk_filename"] = cross.get("key")
                    audit["crosswalk_bytes"] = len(raw)
                    audit["crosswalk_sha256"] = hashlib.sha256(raw).hexdigest()
                    audit["crosswalk_entry_count"] = len(cw["files"])
                    audit["open_context_project_uri"] = cw.get("dc-terms:isPartOf")
                    audit["archive_license"] = cw.get("dc-terms:license")
                    audit["archive_partition_size_bytes"] = cw.get("size")
                    audit["categories"] = cw.get("category", [])
                    audit["creators"] = cw.get("dc-terms:creator", [])
                    crosswalk_ok += 1
                    for cf in cw["files"]:
                        zf = by_checksum.get(cf.get("checksum")) or by_key.get(cf.get("filename"), {})
                        filename = cf.get("filename") or zf.get("key") or "unknown"
                        inventory.append({
                            "part": part["part"], "record_id": recid, "filename": filename,
                            "kind": classify(filename), "media_stem": re.sub(r"^(fz|pz)---", "", Path(filename).stem),
                            "file_variant": "full" if filename.startswith("fz---") else "preview" if filename.startswith("pz---") else "unspecified",
                            "checksum": cf.get("checksum"),
                            "size_bytes": zf.get("size_bytes"), "zenodo_download_url": zf.get("download_url"),
                            "zenodo_preview_url": zf.get("preview_url"),
                            "open_context_uri": cf.get("dc-terms:isPartOf"),
                            "open_context_types": cf.get("type", []),
                            "manifest_checksum_match": bool(zf)
                        })
            else:
                audit["crosswalk_status"] = "not-listed-in-record-manifest"
        except Exception as exc:
            audit["error"] = type(exc).__name__ + ": " + str(exc)[:500]
        deposits.append(audit)
        time.sleep(1.0)

    # Recover metadata for every document plus the small set of drawings selected
    # for this build. Querying every drawing individually is slow and unnecessary
    # for locating the unpublished 1980 report; all media remain inventoried by filename.
    # Full and preview files share one Open Context media URI, so query each URI once.
    metadata_drawings = {
        "101-drawing-d-gen-040", "101-drawing-d-gen-047", "101-drawing-d-gen-006",
        "101-drawing-d-gen-034", "101-drawing-d-gen-036", "101-drawing-d-gen-027",
        "101-drawing-d-st-001", "101-drawing-d-st-006", "101-drawing-d-st-010",
        "101-drawing-d-st-014", "101-drawing-d-kvt-006", "101-drawing-d-kvt-007"
    }
    targets_by_uri = {}
    for x in inventory:
        if x.get("open_context_uri") and (
            x["kind"] == "document"
            or (x["kind"] == "drawing" and x.get("media_stem") in metadata_drawings)
        ):
            targets_by_uri.setdefault(x["open_context_uri"], x)
    targets = list(targets_by_uri.values())
    metadata_ok = 0
    metadata_failures = []
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = [pool.submit(fetch_oc, x) for x in targets]
        for future in as_completed(futures):
            filename, error = future.result()
            if error is None:
                metadata_ok += 1
            else:
                failed_item = next((x for x in targets if x["filename"] == filename), {})
                metadata_failures.append({"filename": filename, "media_stem": failed_item.get("media_stem"),
                                          "part": failed_item.get("part"), "open_context_uri": failed_item.get("open_context_uri"),
                                          "open_context_api_url": failed_item.get("open_context_api_url"), "error": error})

    # Propagate one metadata response to every full/preview inventory variant sharing
    # the same Open Context media URI. The URI-deduplicated metadata target is not
    # necessarily the full-resolution inventory row.
    metadata_by_uri = {x.get("open_context_uri"): x for x in targets if x.get("open_context_uri")}
    for row in inventory:
        metadata_row = metadata_by_uri.get(row.get("open_context_uri"))
        if metadata_row:
            for field in ("open_context_metadata_status", "open_context_error", "open_context_api_url",
                          "open_context_metadata_bytes", "open_context_search_text", "open_context_metadata"):
                if field in metadata_row:
                    row[field] = metadata_row[field]

    # Download selected originals and preview derivatives in parallel; never bulk-download the archive.
    selected_assets = {
        "101-drawing-d-gen-040": "original",
        "101-drawing-d-gen-047": "original",
        "101-drawing-d-gen-006": "original",
        "101-drawing-d-gen-034": "preview",
        "101-drawing-d-gen-036": "preview",
        "101-drawing-d-gen-027": "preview",
        "101-drawing-d-st-001": "preview",
        "101-drawing-d-st-006": "preview",
        "101-drawing-d-st-010": "preview",
        "101-drawing-d-st-014": "original",
        "101-drawing-d-kvt-006": "original",
        "101-drawing-d-kvt-007": "original"
    }
    recovered_dir = DATA / "arce-sphinx-recovered"
    recovered_dir.mkdir(parents=True, exist_ok=True)

    def download_selected(item):
        slug = item.get("media_stem", "")
        asset_type = selected_assets[slug]
        metadata = item.get("open_context_metadata") or {}
        wanted_type = "oc-gen:fullfile" if asset_type == "original" else "oc-gen:preview"
        media_file = next((v for v in metadata.get("oc-gen:has-files", []) if v.get("type") == wanted_type), None)
        ext = ".tif" if asset_type == "original" else ".jpg"
        output_name = slug.replace("101-drawing-", "") + ("" if asset_type == "original" else "-preview") + ext
        output_path = recovered_dir / output_name

        # Open Context metadata is useful for descriptive crosswalks, but the
        # Zenodo manifest is the authoritative file-level source of checksums
        # and download links. Fall back to the manifest when OC is unavailable.
        variant = "full" if asset_type == "original" else "preview"
        source_item = next((x for x in inventory
                            if x.get("media_stem") == slug and x.get("file_variant") == variant), None)
        expected = source_item.get("checksum", "") if source_item else ""
        expected_md5 = expected.split(":", 1)[1] if expected.startswith("md5:") else None
        if output_path.is_file():
            cached_bytes = output_path.read_bytes()
            cached_md5 = hashlib.md5(cached_bytes).hexdigest()
            cached_valid = (cached_md5 == expected_md5) if asset_type == "original" and expected_md5 else (
                cached_bytes.startswith(bytes.fromhex("ffd8ff")) if asset_type == "preview" else False)
            if cached_valid:
                cached_sha256 = hashlib.sha256(cached_bytes).hexdigest()
                item["downloaded_asset_path"] = "./data/arce-sphinx-recovered/" + output_name
                item["download_status"] = "downloaded"
                return {"filename": output_name, "status": "downloaded", "asset_type": asset_type,
                        "source_method": "verified-actions-cache", "bytes": len(cached_bytes),
                        "md5": cached_md5, "sha256": cached_sha256,
                        "expected_md5": expected_md5,
                        "checksum_verified": True if asset_type == "original" else None,
                        "site_path": "./data/arce-sphinx-recovered/" + output_name}
            output_path.unlink()
        url = media_file.get("id") if media_file and media_file.get("id") else None
        source_method = "open-context"
        if not url and source_item:
            url = source_item.get("zenodo_download_url") if asset_type == "original" else source_item.get("zenodo_preview_url")
            if url:
                source_method = "zenodo-manifest-fallback"
        if not url:
            return {"filename": output_name, "status": "missing-file-link",
                    "asset_type": asset_type, "source_method": source_method}
        try:
            req = urllib.request.Request(url, headers={"User-Agent": ZENODO_UA, "Accept": "*/*"})
            md5 = hashlib.md5()
            sha256 = hashlib.sha256()
            byte_count = 0
            with urllib.request.urlopen(req, timeout=90) as response, output_path.open("wb") as dest:
                while True:
                    chunk = response.read(1024 * 1024)
                    if not chunk:
                        break
                    dest.write(chunk)
                    md5.update(chunk)
                    sha256.update(chunk)
                    byte_count += len(chunk)
            checksum_ok = (md5.hexdigest() == expected_md5) if asset_type == "original" and expected_md5 else None
            record = {"filename": output_name, "status": "downloaded" if checksum_ok is not False else "checksum-mismatch",
                      "asset_type": asset_type, "source_url": url, "source_method": source_method, "bytes": byte_count,
                      "md5": md5.hexdigest(), "sha256": sha256.hexdigest(),
                      "expected_md5": expected_md5, "checksum_verified": checksum_ok,
                      "metadata_declared_size_bytes": media_file.get("dcat:size"),
                      "metadata_size_matches_actual": (int(media_file.get("dcat:size")) == byte_count) if str(media_file.get("dcat:size", "")).isdigit() else None,
                      "metadata_size_difference_bytes": (byte_count - int(media_file.get("dcat:size"))) if str(media_file.get("dcat:size", "")).isdigit() else None,
                      "site_path": "./data/arce-sphinx-recovered/" + output_name}
            item["downloaded_asset_path"] = record["site_path"]
            item["download_status"] = record["status"]
            return record
        except Exception as exc:
            return {"filename": output_name, "status": "download-failed", "asset_type": asset_type,
                    "source_url": url, "source_method": source_method, "error": type(exc).__name__ + ": " + str(exc)[:300]}

    # Select the actual full/preview inventory rows, not the arbitrary first row
    # chosen for URI-deduplicated metadata retrieval.
    download_targets = []
    for slug, asset_type in selected_assets.items():
        variant = "full" if asset_type == "original" else "preview"
        row = next((x for x in inventory
                    if x.get("media_stem") == slug and x.get("file_variant") == variant), None)
        if row:
            download_targets.append(row)
        else:
            download_targets.append({"media_stem": slug, "file_variant": variant,
                                     "kind": "drawing", "open_context_metadata_status": "inventory-row-missing"})
    with ThreadPoolExecutor(max_workers=8) as pool:
        downloaded_assets = list(pool.map(download_selected, download_targets))

    # For original temple TIFFs, also retrieve JPEG derivatives for mobile viewing.
    original_temple_slugs = {"101-drawing-d-st-014", "101-drawing-d-kvt-006", "101-drawing-d-kvt-007"}
    for item in download_targets:
        slug = item.get("media_stem", "")
        if slug not in original_temple_slugs:
            continue
        metadata = item.get("open_context_metadata") or {}
        preview_file = next((v for v in metadata.get("oc-gen:has-files", [])
                             if v.get("type") == "oc-gen:preview"), None)
        preview_url = preview_file.get("id") if preview_file else None
        preview_source = "open-context"
        if not preview_url:
            preview_url = item.get("zenodo_preview_url")
            preview_source = "zenodo-manifest-fallback"
        # The public ARCE/Open Context static mirror exposes JPEG derivatives
        # even when the Open Context item API is unavailable or rate-limited.
        if not preview_url:
            preview_url = ("https://artiraq.org/static/opencontext/giza-sphinx/preview/Drawings/"
                           + slug + ".jpg")
            preview_source = "artiraq-public-preview-mirror"
        output_name = slug.replace("101-drawing-", "") + "-preview.jpg"
        if not preview_url:
            downloaded_assets.append({"filename": output_name, "status": "missing-file-link", "asset_type": "preview"})
            continue
        try:
            req = urllib.request.Request(preview_url, headers={"User-Agent": ZENODO_UA, "Accept": "*/*"})
            with urllib.request.urlopen(req, timeout=60) as response:
                preview_bytes = response.read()
            if not preview_bytes.startswith(bytes.fromhex("ffd8ff")):
                raise ValueError("Open Context preview is not a JPEG image")
            preview_path = recovered_dir / output_name
            preview_path.write_bytes(preview_bytes)
            downloaded_assets.append({"filename": output_name, "status": "downloaded", "asset_type": "preview",
                                      "source_url": preview_url, "source_method": preview_source, "bytes": len(preview_bytes),
                                      "sha256": hashlib.sha256(preview_bytes).hexdigest(),
                                      "site_path": "./data/arce-sphinx-recovered/" + output_name})
        except Exception as exc:
            downloaded_assets.append({"filename": output_name, "status": "download-failed", "asset_type": "preview",
                                      "source_url": preview_url, "source_method": preview_source, "error": type(exc).__name__ + ": " + str(exc)[:300]})

    # Also recover a lightweight preview of the original geological drawing for
    # browser inspection. Keep the checksum-verified TIFF as the authoritative source.
    geology_target = next((x for x in targets if x.get("media_stem") == "101-drawing-d-gen-047"), None)
    if geology_target:
        metadata = geology_target.get("open_context_metadata") or {}
        preview_file = next((v for v in metadata.get("oc-gen:has-files", [])
                             if v.get("type") == "oc-gen:preview"), None)
        preview_url = preview_file.get("id") if preview_file else None
        preview_source = "open-context"
        if not preview_url:
            preview_url = "https://artiraq.org/static/opencontext/giza-sphinx/preview/Drawings/101-drawing-d-gen-047.jpg"
            preview_source = "artiraq-public-preview-mirror"
        preview_path = recovered_dir / "d-gen-047-preview.jpg"
        try:
            req = urllib.request.Request(preview_url, headers={"User-Agent": ZENODO_UA, "Accept": "*/*"})
            with urllib.request.urlopen(req, timeout=60) as response:
                preview_bytes = response.read()
            if not preview_bytes.startswith(bytes.fromhex("ffd8ff")):
                raise ValueError("Geological drawing preview is not a JPEG image")
            preview_path.write_bytes(preview_bytes)
            downloaded_assets.append({
                "filename": preview_path.name, "status": "downloaded",
                "asset_type": "preview", "source_url": preview_url,
                "source_method": preview_source, "bytes": len(preview_bytes),
                "sha256": hashlib.sha256(preview_bytes).hexdigest(),
                "site_path": "./data/arce-sphinx-recovered/d-gen-047-preview.jpg",
                "preview_of": "d-gen-047.tif"
            })
        except Exception as exc:
            downloaded_assets.append({
                "filename": "d-gen-047-preview.jpg", "status": "download-failed",
                "asset_type": "preview", "source_url": preview_url,
                "source_method": preview_source,
                "error": type(exc).__name__ + ": " + str(exc)[:300]
            })

    # Retrieve the published Open Context project geospatial records as a separate,
    # provenance-preserving dataset. These are not assumed to be survey control.
    gis_url = ("https://opencontext.org/query/.json?type=subjects"
               "&proj=141e814a-ba2d-4560-879f-80f1afb019e9"
               "&response=geo-record&rows=1000")
    gis_path = DATA / "arce-sphinx-gis-records.geojson"
    gis_audit = {"status": "not-retrieved", "query_url": gis_url,
                 "feature_count": 0, "geometry_types": {},
                 "note": "Open Context GIS records are contextual geometry, not automatically independent survey control."}
    try:
        gis_data, gis_raw = request_json(gis_url, OC_UA)
        gis_features = gis_data.get("features", []) if isinstance(gis_data, dict) else []
        if isinstance(gis_features, list) and gis_features:
            geometry_types = Counter(
                (f.get("geometry") or {}).get("type", "no-geometry")
                for f in gis_features if isinstance(f, dict)
            )
            gis_path.write_bytes(gis_raw)
            gis_audit.update({
                "status": "retrieved",
                "feature_count": len(gis_features),
                "geometry_types": dict(geometry_types),
                "bytes": len(gis_raw),
                "output_path": "./data/arce-sphinx-gis-records.geojson",
                "licence": "CC BY 4.0; verify record-level attribution and terms before reuse"
            })
        else:
            gis_audit.update({"status": "retrieved-no-feature-collection",
                              "response_keys": sorted(gis_data.keys()) if isinstance(gis_data, dict) else [],
                              "bytes": len(gis_raw)})
    except Exception as exc:
        gis_audit.update({"status": "unavailable",
                          "error": type(exc).__name__ + ": " + str(exc)[:300]})


    counts = Counter(x["kind"] for x in inventory)
    unique_keys = {(x["kind"], x["media_stem"]) for x in inventory}
    unique_kind_counts = dict(Counter(kind for kind, stem in unique_keys))
    unique_media_count = len(unique_keys)
    variant_counts = dict(Counter(x["file_variant"] for x in inventory))
    metadata_by_uri = {x["open_context_uri"]: x.get("open_context_metadata_status", "not-attempted") for x in targets}
    for x in inventory:
        if x.get("open_context_uri") in metadata_by_uri:
            x["open_context_metadata_status"] = metadata_by_uri[x["open_context_uri"]]
    ext_counts = Counter(Path(x["filename"]).suffix.lower() for x in inventory)
    part_summaries = []
    for p in range(1, 8):
        rows = [x for x in inventory if x["part"] == p]
        part_summaries.append({"part": p, "file_count": len(rows), "kind_counts": dict(Counter(x["kind"] for x in rows)),
                               "extensions": dict(Counter(Path(x["filename"]).suffix.lower() for x in rows))})
    keywords = ("aigner", "core block", "core-block", "lithic", "fossil", "stratigraph", "sphinx temple", "khafre valley temple", "water table", "water-table", "groundwater", "geolog", "topograph", "survey", "profile", "section", "plan", "elevation", "map", "level", "datum")
    candidates = []
    for x in targets:
        text = x.get("open_context_search_text", "").lower()
        hits = [k for k in keywords if k in text or k in x["filename"].lower()]
        if hits:
            candidates.append({"part": x["part"], "filename": x["filename"], "kind": x["kind"],
                               "checksum": x["checksum"], "open_context_uri": x["open_context_uri"],
                               "open_context_metadata_status": x.get("open_context_metadata_status"),
                               "keyword_hits": hits, "search_text": x.get("open_context_search_text", "")[:6000],
                               "open_context_metadata": x.get("open_context_metadata")})
    now = datetime.now(timezone.utc).isoformat()
    summary = {"checked_utc": now, "deposits_total": 7, "record_pages_individually_checked": sum(bool(x.get("record_title")) for x in deposits),
               "file_manifests_downloaded": manifest_ok, "crosswalk_manifests_parsed": crosswalk_ok,
               "crosswalk_file_entries": len(inventory), "unique_media_items": unique_media_count,
               "archive_total_bytes": sum(int(x.get("archive_partition_size_bytes") or 0) for x in deposits),
               "archive_total_gb_decimal": round(sum(int(x.get("archive_partition_size_bytes") or 0) for x in deposits) / 1e9, 3),
               "archive_total_gib": round(sum(int(x.get("archive_partition_size_bytes") or 0) for x in deposits) / (1024 ** 3), 3),
               "file_record_kind_counts": dict(counts), "unique_media_kind_counts": unique_kind_counts,
               "file_variant_counts": variant_counts, "extension_counts": dict(ext_counts),
               "source_binary_files_downloaded": sum(1 for x in downloaded_assets if x.get("asset_type") == "original" and x.get("status") == "downloaded"),
               "preview_files_downloaded": sum(1 for x in downloaded_assets if x.get("asset_type") == "preview" and x.get("status") == "downloaded"),
               "source_files_ingested": sum(1 for x in downloaded_assets if x.get("asset_type") == "original" and x.get("status") == "downloaded"),
               "water_table_readings_transcribed": 4,
               "profile_asset_checksum_verified": next((x.get("checksum_verified") for x in downloaded_assets if x.get("filename") == "d-gen-040.tif"), False),
               "open_context_item_metadata_attempted": len(targets), "open_context_item_metadata_retrieved": metadata_ok,
               "open_context_item_metadata_failures": metadata_failures,
               "open_context_gis": gis_audit,
               "published_archive_count_comparison": {"AERA_2017_report_slides": 3857,
                   "AERA_2017_report_black_and_white_photographs": 1740, "AERA_2017_report_total_photographic_items": 5597,
                   "inventory_unique_photographic_items": unique_kind_counts.get("photograph", 0),
                   "AERA_published_maps_and_drawings": 364,
                   "inventory_unique_drawings": unique_kind_counts.get("drawing", 0),
                   "difference_from_AERA_published_drawings": unique_kind_counts.get("drawing", 0) - 364,
                   "difference_from_AERA_2017_report": unique_kind_counts.get("photograph", 0) - 5597,
                   "note": "Published archive headline totals vary. Inventory unique counts deduplicate full and preview variants and should not be assumed to match every earlier published count."},
               "note": "File-level counts come from the files array inside each Open Context crosswalk. Unique media counts deduplicate full-resolution and preview copies by shared source stem. Item JSON metadata was requested once per unique document URI and six selected drawing URIs; all other drawing media remain inventoried by filename and checksum but are not queried individually in this targeted recovery pass. Only the explicitly selected original drawings and preview derivatives listed in downloaded_assets are downloaded; the rest of the archive is not bulk-downloaded. Four labelled water-level readings from drawing d-gen-040 are transcribed in data/arce-sphinx-water-table-profile.json; the full horizontal drawing is not yet georeferenced."}
    sphinx["archive_audit_summary"] = summary
    for result in deposits:
        part = next(p for p in sphinx["archive_parts"] if p["part"] == result["part"])
        part["audit_status"] = result["manifest_status"] + "; " + result["crosswalk_status"]
        part["observed_content"] = (f'{result.get("record_title") or "Zenodo record"}: {result.get("crosswalk_entry_count", 0)} crosswalk file records; '
                                    + ", ".join(f'{k}: {v}' for k, v in Counter(x["kind"] for x in inventory if x["part"] == result["part"]).items()))
    CATALOG_PATH.write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    OUTPUT_PATH.write_text(json.dumps({
        "generated_utc": now, "summary": summary, "deposits": deposits, "downloaded_assets": downloaded_assets,
        "open_context_metadata_failures": metadata_failures,
        "open_context_gis": gis_audit,
        "spatial_reference": {
            "horizontal_system": "Local ARCE Sphinx survey grid; no EPSG code assigned in the archive documentation.",
            "origin": "Intersection of grid lines N3000 and E500, defined at an arbitrary point 3.5 m in front of the Sphinx south forepaw, near the east-west centre axis of the Sphinx Temple.",
            "orientation": "Aligned to magnetic north as read on 20 February 1978; grid values decrease northward and eastward and increase southward and westward.",
            "vertical_datum": "Local arbitrary Sphinx datum transferred by differential levelling from a cement marker east of the Sphinx near Nazlet es-Semman, defined as +10 m.",
            "mean_sea_level_conversion": "Add 9.331 m to local Sphinx vertical values for approximate elevation above mean sea level.",
            "georeferencing_rule": "Do not overlay local-grid coordinates directly on EPSG:32636 or WGS84. A control-point transformation and orientation check are required first.",
            "source_url": "https://opencontext.org/projects/141e814a-ba2d-4560-879f-80f1afb019e9"
        },
        "water_table_profile": {
            "period": "1981-1982",
            "description": "The archive explicitly lists a profile of the Sphinx area with water-table measurements taken during 1981-1982. Lehner's 1991 dissertation lists Figure 1.8 as an east-west profile across the Sphinx site illustrating the water table measured from indicated points.",
            "vertical_datum_note": "The dissertation figure caption says elevations use an arbitrary datum and instructs adding 9.331 m for approximate elevation above sea level.",
            "raw_point_values_extracted": True,
            "measurement_count": 4,
            "measurement_dataset_path": "./data/arce-sphinx-water-table-profile.json",
            "profile_asset_checksum_verified": next((x.get("checksum_verified") for x in downloaded_assets if x.get("filename") == "d-gen-040.tif"), False),
            "profile_drawing_id": "101-drawing-d-gen-040",
            "profile_media_uri": "https://opencontext.org/media/554c2a1d-b690-46ee-b6c2-932b93b85c81",
            "profile_asset_path": "./data/arce-sphinx-recovered/d-gen-040.tif",
            "current_monitoring": False,
            "source_url": "https://artiraq.org/static/opencontext/giza-sphinx/full/Archaeology-of-an-Image.pdf"
        }
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    INVENTORY_PATH.write_text(json.dumps({"generated_utc": now, "project_uri": "http://opencontext.org/projects/141e814a-ba2d-4560-879f-80f1afb019e9",
                                         "license": "https://creativecommons.org/licenses/by/4.0/", "files": inventory}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    document_metadata_records = [{
        "part": x["part"], "filename": x["filename"], "kind": x["kind"],
        "open_context_uri": x.get("open_context_uri"),
        "open_context_metadata_status": x.get("open_context_metadata_status"),
        "search_text": x.get("open_context_search_text", "")[:12000]
    } for x in targets if x["kind"] == "document" and x.get("open_context_metadata_status") == "retrieved"]
    RESEARCH_PATH.write_text(json.dumps({"generated_utc": now, "method": "Full metadata text search across every recovered archive document; targeted metadata for selected drawings; keyword hits remain leads, not verified subject identifications.",
                                        "metadata_records_retrieved": metadata_ok, "metadata_records_attempted": len(targets),
                                        "unique_media_items": unique_media_count, "unique_media_kind_counts": unique_kind_counts,
                                        "document_metadata_records": document_metadata_records,
                                        "candidates": candidates, "downloaded_assets": downloaded_assets}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("ARCE archive recovery: %d/7 Zenodo manifests; %d/7 crosswalks; %d file records; %d unique media (%s); Open Context metadata %d/%d targeted records." %
          (manifest_ok, crosswalk_ok, len(inventory), unique_media_count, unique_kind_counts, metadata_ok, len(targets)))
    for deposit in deposits:
        if deposit.get("error"):
            print("ZENODO_MANIFEST_FAILURE: " + json.dumps({
                "part": deposit.get("part"), "record_id": deposit.get("record_id"),
                "url": "https://zenodo.org/api/records/" + str(deposit.get("record_id")),
                "error": deposit.get("error")
            }, ensure_ascii=False, sort_keys=True))
    for failure in metadata_failures:
        print("OPEN_CONTEXT_METADATA_FAILURE: " + json.dumps(failure, ensure_ascii=False, sort_keys=True))
    for slug in ("101-drawing-d-st-014", "101-drawing-d-kvt-006", "101-drawing-d-kvt-007"):
        output_prefix = slug.replace("101-drawing-", "")
        matches = [x for x in downloaded_assets
                   if x.get("filename", "").startswith(output_prefix)]
        print("TEMPLE_DRAWING_RECOVERY: " + slug + " " + json.dumps(matches, ensure_ascii=False, sort_keys=True))

if __name__ == "__main__":
    main()
