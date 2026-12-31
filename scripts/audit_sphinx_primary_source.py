#!/usr/bin/env python3
"""DT-GIZA-27: screen recovered ARCE archive metadata for Aigner's 1980 report."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data" / "arce-sphinx-research-index.json"
OUTPUT = ROOT / "data" / "sphinx-primary-source-acquisition-audit.json"

if not SOURCE.is_file():
    raise SystemExit("ARCE research index missing; archive recovery must run first.")
index = json.loads(SOURCE.read_text(encoding="utf-8"))
candidates = index.get("candidates", [])
documents = index.get("document_metadata_records") or [x for x in candidates if x.get("kind") == "document"]
exact_title = []
related = []
for item in documents:
    text = (item.get("search_text", "") + " " + item.get("filename", "")).lower()
    title_match = "an attempt to trace core blocks" in text
    aigner_match = "aigner" in text
    block_match = "core block" in text or "core-block" in text or "coreblock" in text
    if title_match:
        exact_title.append(item)
    elif aigner_match and block_match:
        related.append(item)

def compact(item):
    return {
        "filename": item.get("filename"),
        "part": item.get("part"),
        "open_context_uri": item.get("open_context_uri"),
        "keyword_hits": item.get("keyword_hits", []),
        "metadata_status": item.get("open_context_metadata_status"),
        "search_text": item.get("search_text", "")[:1600]
    }

report = {
    "dataset_id": "SOBELOW-DT-GIZA-27-PRIMARY-SOURCE-ACQUISITION",
    "version": "1.0.0",
    "status": "metadata-screened-primary-report-not-recovered",
    "target": {
        "author": "Thomas Aigner",
        "year": 1980,
        "title": "An Attempt to Trace Core Blocks of the Sphinx Temple at Giza Based on Sedimentary and Architectural Stratification",
        "holding_institution_reported_by_secondary_source": "AERA",
        "binary_report_recovered": False,
        "numbered_block_schedule_recovered": False
    },
    "screening": {
        "archive_metadata_records_retrieved": index.get("metadata_records_retrieved", 0),
        "archive_metadata_records_attempted": index.get("metadata_records_attempted", 0),
        "document_candidates_screened": len(documents),
        "exact_title_candidates": [compact(x) for x in exact_title],
        "related_aigner_core_block_candidates": [compact(x) for x in related],
        "matches_are_leads_not_verified_report_copies": True
    },
    "next_step": "Inspect candidate document records and request the cited Aigner 1980 report and original numbered block schedules from AERA if no verified digital copy is available.",
    "guardrails": {
        "metadata_match_claimed_as_report_recovery": False,
        "secondary_publication_claimed_as_original_report": False,
        "individual_block_records_invented": False
    }
}
OUTPUT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print("DT-GIZA-27: screened %d archive document candidates; exact-title leads=%d; related Aigner/core-block leads=%d; original report not claimed recovered." %
      (len(documents), len(exact_title), len(related)))
