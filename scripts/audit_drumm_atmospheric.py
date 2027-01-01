#!/usr/bin/env python3
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
d=json.loads((ROOT/'data'/'drumm-atmospheric-model.json').read_text(encoding='utf-8'))
errors=[]
if d.get('status')!='scenario-screening-model': errors.append('Wrong model status')
p=d.get('published_parameters',{}).get('lightning_nox_production_efficiency_mol_per_flash',{})
if (p.get('min'),p.get('max'),p.get('central'))!=(150,350,250): errors.append('Published global flash yield range missing or changed')
if len(d.get('evidence',[]))<5: errors.append('Expected five evidence records')
if len(d.get('limitations',[]))<7: errors.append('Required limitations missing')
if len(d.get('next_measurements',[]))<4: errors.append('Next measurement plan incomplete')
if 'no Giza local annual flash count' not in d.get('scenario_defaults',{}).get('source_footprint_flashes_per_year',{}).get('status',''): errors.append('Local flash count must remain an explicit scenario, not an observation')
if 'not a predicted field yield' not in d.get('model_equations',{}).get('pyrite_ceiling_note','').lower(): errors.append('Pyrite output must remain a theoretical ceiling')
if errors:
    print('\n'.join(errors))
    raise SystemExit(1)
report={'dataset_id':'SOBELOW-DT-GIZA-07-ATMOSPHERIC-AUDIT','version':'1.0.0','status':'atmospheric-model-validated','evidence_records':len(d['evidence']),'published_flash_yield_mol_per_flash':[p['min'],p['max']],'scenario_inputs':len(d['scenario_defaults']),'limitations':len(d['limitations']),'local_flash_count_is_measured':False,'deposition_fraction_is_measured':False,'pyrite_ceiling_is_field_prediction':False,'issues':[]}
(ROOT/'data'/'drumm-atmospheric-model-audit.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print('DT-GIZA-07 validated; local lightning and deposition remain scenario inputs.')
