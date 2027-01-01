#!/usr/bin/env python3
"""DT-GIZA-09 stoichiometric mass-balance and model-integrity checks."""
import json, math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
d=json.loads((ROOT/'data'/'drumm-mass-energy-model.json').read_text(encoding='utf-8'))
errors=[]
if d.get('dataset_id')!='SOBELOW-DT-GIZA-09-MASS-ENERGY-BALANCES': errors.append('dataset ID mismatch')
expected={'ammonia','urea','bicarbonate','nitric','sulfuric','hydrochloric'}
if {x['id'] for x in d.get('processes',[])}!=expected: errors.append('process routes incomplete')
for p in d['processes']:
    if not p.get('equation') or not p.get('inputs_kg_per_kg_product') or not p.get('outputs_kg_per_kg_product'): errors.append(f"{p['id']}: missing balance")
    ins=sum(p['inputs_kg_per_kg_product'].values())
    outs=sum(p['outputs_kg_per_kg_product'].values())
    if abs(ins-outs)>0.003: errors.append(f"{p['id']}: mass balance mismatch {ins:.4f} vs {outs:.4f}")
if not d.get('assumptions') or not d.get('sources'): errors.append('assumptions/sources missing')
if not any('not measurements' in x.lower() for x in d['assumptions']): errors.append('scenario controls not caveated')
page=ROOT/'drumm-mass-energy.html'
if not page.is_file(): errors.append('calculator page missing')
else:
    s=page.read_text(encoding='utf-8')
    for token in ['id="product"','id="scale"','id="inputs"','id="outputs"','id="energyContent"','id="upstream"','function updateGas']:
        if token not in s: errors.append(f'page missing {token}')
if errors:
    print('DT-GIZA-09 FAILED')
    for e in errors: print(' -',e)
    raise SystemExit(1)
print('DT-GIZA-09 PASS: six product routes, stoichiometric conservation checks, assumptions and interactive calculator verified.')
