#!/usr/bin/env python3
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
d=json.loads((ROOT/'data'/'drumm-geology-model.json').read_text(encoding='utf-8'))
errors=[]
if d.get('status')!='evidence-constrained-conceptual-model': errors.append('Wrong model status')
if len(d.get('evidence',[]))<4: errors.append('Expected four evidence records')
w=d.get('water_profile',{})
if {x.get('id') for x in w.get('plottable_points',[])}!={'WT-01','WT-02','WT-03'}: errors.append('Only three chainage-known observations may be plotted')
if w.get('interpolation_performed') is not False: errors.append('Interpolation must remain disabled')
if w.get('unlocated_water_observation',{}).get('id')!='WT-06': errors.append('Unlocated observation must remain separate')
if len(d.get('hypotheses',[]))<3: errors.append('Expected three testable hypotheses')
for k in ('georeferencing_performed','continuous_groundwater_surface_created','unmeasured_layer_thicknesses_invented','ancient_conductive_route_claimed','artificial_subsurface_network_claimed','3d_site_reconstruction_claimed'):
 if d.get('guardrails',{}).get(k) is not False: errors.append('Guardrail must remain false: '+k)
if len(d.get('layers',[]))!=3: errors.append('Expected three conceptual layers')
if errors: print('\n'.join(errors)); raise SystemExit(1)
report={'dataset_id':'SOBELOW-DT-GIZA-06-GEOLOGY-AUDIT','version':'1.0.0','status':'geology-model-validated','evidence_records':len(d['evidence']),'conceptual_layers':len(d['layers']),'plottable_historical_water_observations':3,'unlocated_water_observations':1,'hypotheses':len(d['hypotheses']),'interpolation_performed':False,'georeferencing_performed':False,'issues':[]}
(ROOT/'data'/'drumm-geology-model-audit.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print('DT-GIZA-06 validated; no spatial interpolation or invented 3D geometry.')
