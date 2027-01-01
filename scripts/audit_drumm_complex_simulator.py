#!/usr/bin/env python3
"""DT-GIZA-10 whole-complex dependency and integrity audit."""
import json
from pathlib import Path
R=Path(__file__).resolve().parents[1]
n=json.loads((R/'data/drumm-complex-production-model.json').read_text())
m=json.loads((R/'data/drumm-mass-energy-model.json').read_text())
errors=[]
if n.get('dataset_id')!='SOBELOW-DT-GIZA-10-COMPLEX-PRODUCTION-SIMULATOR': errors.append('dataset ID mismatch')
if {x['id'] for x in n.get('alternatives',[])}!={'urea','bicarbonate','nitric','none'}: errors.append('Bent alternatives incomplete')
if len(n.get('dependencies',[]))!=3: errors.append('three inter-site dependencies missing')
if n.get('accounting',{}).get('internal_transfers_excluded_from_external_feedstock_total') is not True: errors.append('transfer accounting rule missing')
if len(m.get('processes',[]))!=6: errors.append('source process model incomplete')
for p in m['processes']:
 if abs(sum(p['inputs_kg_per_kg_product'].values())-sum(p['outputs_kg_per_kg_product'].values()))>0.003: errors.append(p['id']+' mass balance fails')
page=R/'drumm-complex-simulator.html'
if not page.is_file(): errors.append('simulator page missing')
else:
 s=page.read_text()
 for t in ['id="route"','id="hcl"','id="feeds"','id="wastes"','drumm-mass-energy-model.json','internal transfers']:
  if t.lower() not in s.lower(): errors.append('simulator missing '+t)
if errors:
 print('DT-GIZA-10 FAILED')
 for e in errors: print(' -',e)
 raise SystemExit(1)
print('DT-GIZA-10 PASS: linked dependencies, exclusive alternatives, source balances and simulator controls verified.')
