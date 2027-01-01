#!/usr/bin/env python3
import json
from pathlib import Path
R=Path(__file__).resolve().parents[1]
d=json.loads((R/'data/drumm-saqqara-hydrocarbon-audit.json').read_text())
e=[]
if d.get('dataset_id')!='SOBELOW-DT-GIZA-36-SAQQARA-HYDROCARBON-SOURCE-AUDIT':e.append('wrong dataset id')
if len(d.get('findings',[]))<4:e.append('findings incomplete')
if len(d.get('tests',[]))<4:e.append('falsifiable tests incomplete')
if len(d.get('kill_criteria',[]))<4:e.append('kill criteria incomplete')
if not all(x.get('url','').startswith('https://') for x in d.get('findings',[])):e.append('source URL missing')
p=R/'drumm-saqqara-hydrocarbon-audit.html'
if not p.exists():e.append('page missing')
else:
 s=p.read_text()
 for t in ['DT-GIZA-36','id="findings"','id="tests"','id="kills"','drumm-complex-flow.html','index.html','rel="noopener noreferrer"']:
  if t not in s:e.append('page missing '+t)
if e:print('DT-GIZA-36 FAILED');[print(' - '+x) for x in e];raise SystemExit(1)
print('DT-GIZA-36 PASS: evidence, limits, tests, kill criteria and navigation.')
