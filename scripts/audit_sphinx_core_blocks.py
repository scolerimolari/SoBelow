#!/usr/bin/env python3
"""DT-GIZA-25: validate source-linked core-block provenance evidence."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
data=json.loads((ROOT/"data"/"sphinx-core-block-provenance.json").read_text(encoding="utf-8"))
errors=[]
if data.get("status")!="published-secondary-synthesis-primary-archive-recovery-pending":
    errors.append("DT-GIZA-25 must identify its source status and pending primary archive recovery.")
types=data.get("types",[])
if {x.get("type") for x in types}!={"A","B","C","D","E","F","G"}:
    errors.append("Expected block types A through G.")
if data.get("archive",{}).get("reported_block_count")!=173:
    errors.append("Reported 173-block count missing.")
if data.get("archive",{}).get("block_level_original_dataset_recovered") is not False:
    errors.append("Do not claim original block-level dataset has been recovered.")
for item in types:
    for key in ("published_assignment","marker","source_pages","confidence","open_test"):
        if not item.get(key): errors.append(f"Type {item.get('type')}: missing {key}.")
    if not item.get("source_pages"): errors.append(f"Type {item.get('type')}: no page references.")
if len(data.get("falsifiable_predictions",[]))<4:
    errors.append("At least four falsifiable predictions required.")
guards=data.get("guardrails",{})
for key in ("original_173_block_log_claimed_present","unique_quarry_provenance_claimed","all_blocks_assumed_local","construction_sequence_proven","map_georeferencing_performed"):
    if guards.get(key) is not False: errors.append(f"Guardrail {key} must remain false.")
spatial=data.get("spatial_data_status",{})
for key in ("original_block_map_recovered","original_block_schedule_recovered","individual_block_coordinates_available","quarry_face_registered_to_modern_survey","spatial_overlay_performed"):
    if spatial.get(key) is not False: errors.append(f"Spatial limitation {key} must remain false.")
if errors:
    print("\\n".join(errors)); raise SystemExit(1)
report={
 "dataset_id":"SOBELOW-DT-GIZA-25-AUDIT","version":"1.0.0",
 "status":"core-block-evidence-register-validated",
 "reported_blocks":data["archive"]["reported_block_count"],
 "block_types":len(types),
 "falsifiable_predictions":len(data["falsifiable_predictions"]),
 "original_block_level_records_recovered":False,
 "spatial_overlay_performed":False,
 "issues":[]
}
(ROOT/"data"/"sphinx-core-block-provenance-audit.json").write_text(json.dumps(report,indent=2)+"\\n",encoding="utf-8")
print("DT-GIZA-25 validated: 173 reported blocks; A-G synthesis; primary block logs not yet recovered.")
