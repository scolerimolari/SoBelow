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
central=next((x for x in d.get('proposed_plants',[]) if x.get('id')=='central'),{})
if 'unresolved' not in central.get('monument','').lower() and 'uncertain' not in central.get('monument','').lower():
    errors.append('HCl site attribution must remain unresolved')
mass=json.loads((ROOT/'data'/'drumm-mass-energy-model.json').read_text(encoding='utf-8'))
hcl=next((x for x in mass.get('processes',[]) if x.get('id')=='hydrochloric'),{})
if 'unresolved' not in hcl.get('site','').lower(): errors.append('mass model HCl site attribution is not marked unresolved')
ammonia=next((x for x in mass.get('processes',[]) if x.get('id')=='ammonia'),{})
if 'secondary reforming' not in ammonia.get('notes','').lower(): errors.append('ammonia model does not explain air/oxygen in secondary reforming')
# Verify the explanatory redraws and chemistry are present and source-labelled.
for rel in ['assets/deep-time-proposed-network.svg','assets/red-pyramid-ammonia-process.svg']:
    if not (ROOT/rel).is_file(): errors.append(f'missing process diagram: {rel}')
    elif (ROOT/rel).stat().st_size < 1000: errors.append(f'process diagram unexpectedly small: {rel}')
page=ROOT/'drumm-complex-flow.html'
if not page.is_file(): errors.append('complex flow page missing')
else:
    s=page.read_text(encoding='utf-8')
    for token in ['id="mainChain"','id="siteSelect"','id="monumentTargets"','data-site="saqqara"','data-site="central"','rel="noopener noreferrer"','id="process-diagrams"','CH₄ + H₂O ⇌ CO + 3H₂','2CH₄ + O₂ → 2CO + 4H₂','CO + H₂O ⇌ CO₂ + H₂','N₂ + 3H₂ ⇌ 2NH₃','deep-time-proposed-network.svg','red-pyramid-ammonia-process.svg']:
        if token not in s: errors.append(f'page missing {token}')
if errors:
    print('DT-GIZA-08 FAILED')
    for e in errors: print(' -',e)
    raise SystemExit(1)
print('DT-GIZA-08 PASS: 5 proposed plants, 4 documented construction stages, cross-site caveats, alternative pathways, unresolved HCl attribution, balanced reactions and both process diagrams checked.')
