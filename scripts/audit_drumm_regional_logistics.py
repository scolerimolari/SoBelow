#!/usr/bin/env python3
"""Validate the DT-GIZA-29 regional logistics screen and its scientific guardrails."""
import json, math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
d=json.loads((ROOT/'data'/'drumm-regional-logistics-model.json').read_text(encoding='utf-8'))
errors=[]
if d.get('dataset_id')!='SOBELOW-DT-GIZA-29-REGIONAL-LOGISTICS-SCREEN': errors.append('Dataset ID mismatch')
if d.get('status')!='regional-distance-screen-not-ancient-route-reconstruction': errors.append('Status must retain non-reconstruction warning')
sites=d.get('sites',[])
if len(sites)!=5: errors.append('Expected five monument reference sites')
ids={s.get('id') for s in sites}
if len(ids)!=len(sites) or None in ids: errors.append('Site IDs missing or duplicated')
for s in sites:
    for k,lo,hi in [('latitude',-90,90),('longitude',-180,180)]:
        v=s.get(k)
        if not isinstance(v,(int,float)) or not math.isfinite(v) or not lo<=v<=hi: errors.append(f'Invalid {k} for {s.get("id")}')
    if s.get('plant_status')!='hypothesis_only': errors.append(f'Plant role must remain hypothetical: {s.get("id")}')
    if not s.get('source_url') or not s.get('critical_gap'): errors.append(f'Missing source or critical gap: {s.get("id")}')
edges=d.get('candidate_transfers',[])
if len(edges)!=3: errors.append('Expected three candidate transfer links')
for e in edges:
    if e.get('from') not in ids or e.get('to') not in ids: errors.append(f'Unknown endpoint in {e.get("id")}')
    if e.get('status') not in ('proposed_unverified','open_question'): errors.append(f'Unsupported transfer status in {e.get("id")}')
if 'straight-line' not in d.get('logistics_method',{}).get('straight_line_km','').lower(): errors.append('Distance method must explicitly be straight-line')
if len(d.get('limitations',[]))<5: errors.append('Insufficient limitations')
if len(d.get('sources',[]))<3: errors.append('Expected three coordinate-source leads')
report={'dataset_id':'SOBELOW-DT-GIZA-29-REGIONAL-LOGISTICS-AUDIT','version':'1.0.0','status':'validated-scenario-screen' if not errors else 'review-required','site_count':len(sites),'candidate_transfer_count':len(edges),'all_plant_roles_hypothetical':all(s.get('plant_status')=='hypothesis_only' for s in sites),'distances_are_straight_line_lower_bounds':True,'ancient_routes_claimed':False,'transfers_archaeologically_verified':False,'issues':errors}
(ROOT/'data'/'drumm-regional-logistics-audit.json').write_text(json.dumps(report,indent=2)+chr(10),encoding='utf-8')
if errors:
    print(chr(10).join(errors)); raise SystemExit(1)
print('DT-GIZA-29 validated: five sites, three unverified transfer links; no ancient routes asserted.')
