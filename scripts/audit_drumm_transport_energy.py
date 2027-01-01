#!/usr/bin/env python3
"""DT-GIZA-11 transport, water and energy screening audit."""
import json
from pathlib import Path
R=Path(__file__).resolve().parents[1]
m=json.loads((R/'data/drumm-transport-energy-model.json').read_text())
d=json.loads((R/'data/drumm-mass-energy-model.json').read_text())
errors=[]
if m.get('dataset_id')!='SOBELOW-DT-GIZA-11-TRANSPORT-WATER-ENERGY-SCREEN': errors.append('dataset ID mismatch')
if len(d.get('processes',[]))!=6: errors.append('DT-GIZA-09 source processes missing')
if m.get('methods',{}).get('transport_energy') is None: errors.append('transport energy method missing')
if m.get('methods',{}).get('water') is None: errors.append('water boundary missing')
if m.get('methods',{}).get('ammonia_heat') is None: errors.append('ammonia energy boundary missing')
page=R/'drumm-transport-energy.html'
if not page.exists(): errors.append('screen page missing')
else:
 s=page.read_text()
 for x in ['id="sourceDist"','id="transferDist"','id="payload"','id="water"','id="knownEnergy"','id="checks"','drumm-mass-energy-model.json']:
  if x not in s: errors.append('missing UI control '+x)
if any(x not in ' '.join(m['limitations']).lower() for x in ['not established','not included','excluded','unknown']): errors.append('limitations insufficient')
if errors:
 print('DT-GIZA-11 FAILED')
 for e in errors: print(' - '+e)
 raise SystemExit(1)
print('DT-GIZA-11 PASS: source links, user-controlled logistics, water and energy boundaries verified.')
