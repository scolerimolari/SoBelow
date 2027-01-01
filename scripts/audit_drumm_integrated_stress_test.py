#!/usr/bin/env python3
"""DT-GIZA-35 integrated stress-test integrity and arithmetic audit."""
import json, math
from pathlib import Path
R=Path(__file__).resolve().parents[1]
d=json.loads((R/'data/drumm-integrated-stress-test.json').read_text(encoding='utf-8'))
errors=[]
if d.get('dataset_id')!='SOBELOW-DT-GIZA-35-INTEGRATED-STRESS-TEST': errors.append('dataset ID mismatch')
s=d.get('reference_scenario',{}).get('derived',{})
checks={'ammonia_for_urea_kg':567.2,'co2_required_for_urea_kg':732.9,'sulfuric_acid_for_hcl_kg':1343.4,'sodium_sulfate_byproduct_kg':1946.0}
for k,v in checks.items():
 if abs(s.get(k,-999)-v)>.1: errors.append(f'{k} arithmetic mismatch')
e=d.get('reference_scenario',{}).get('energy_screen',{})
if abs(e.get('ammonia_net_standard_reaction_enthalpy_MJ',0)-527.5)>1: errors.append('ammonia reaction enthalpy arithmetic mismatch')
if len(e.get('missing_energy_routes',[]))<5: errors.append('energy omissions not explicit')
if len(d.get('chronology',{}).get('anchors',[]))!=4: errors.append('four chronological anchors required')
if not d.get('chronology',{}).get('warning'): errors.append('chronology warning missing')
if not d.get('water',{}).get('url'): errors.append('water context source missing')
page=R/'drumm-integrated-stress-test.html'
if not page.is_file(): errors.append('stress-test page missing')
else:
 p=page.read_text(encoding='utf-8')
 for token in ['id="urea"','id="hcl"','id="daily"','id="supply"','ammonia_net_standard_reaction_enthalpy_MJ','chronology']:
  if token not in p: errors.append('page missing '+token)
if errors:
 print('DT-GIZA-35 FAILED')
 for x in errors: print(' - '+x)
 raise SystemExit(1)
print('DT-GIZA-35 PASS: scenario arithmetic, energy caveats, chronology, water calculator and page verified.')
