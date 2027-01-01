#!/usr/bin/env python3
"""Integrity checks for DT-GIZA-08 complex industrial process network."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
p=ROOT/'data'/'drumm-complex-industrial-flow.json'
d=json.loads(p.read_text(encoding='utf-8'))
errors=[]
if d.get('dataset_id')!='SOBELOW-DT-GIZA-08-COMPLEX-INDUSTRIAL-FLOW': errors.append('wrong dataset id')
if len(d.get('proposed_plants',[]))!=5: errors.append('expected five proposed plant roles')
ids={x.get('id') for x in d.get('proposed_plants',[])}
if ids!={'saqqara','red','bent','great','central'}: errors.append('plant IDs incomplete')
if len(d.get('shared_production_chain',[]))<4: errors.append('documented construction chain incomplete')
if len(d.get('network_edges',[]))<4: errors.append('cross-site links missing')
for e in d.get('network_edges',[]):
    if e.get('status') not in {'documented','proposed_unverified','open_question'}: errors.append('invalid network edge status')
    if e.get('status')=='proposed_unverified' and not e.get('note'): errors.append('unverified edge lacks caveat')
if not any('not interchangeable' in x.get('transformation','') for x in d.get('proposed_plants',[]) if x.get('id')=='great'): errors.append('sulfur feedstock distinctions missing')
if not any('separate' in x.get('transformation','').lower() for x in d.get('proposed_plants',[]) if x.get('id')=='bent'): errors.append('Bent alternative pathways not separated')
if not d.get('rules') or not d.get('evidence'): errors.append('research rules or evidence missing')
page=ROOT/'drumm-complex-flow.html'
if not page.is_file(): errors.append('complex flow page missing')
else:
    s=page.read_text(encoding='utf-8')
    for token in ['id="mainChain"','id="siteSelect"','id="monumentTargets"','data-site="saqqara"','data-site="central"','rel="noopener noreferrer"']:
        if token not in s: errors.append(f'page missing {token}')
if errors:
    print('DT-GIZA-08 FAILED')
    for e in errors: print(' -',e)
    raise SystemExit(1)
print('DT-GIZA-08 PASS: 5 proposed plants, 4 shared production stages, cross-site edge caveats, alternative pathways and evidence links checked.')
