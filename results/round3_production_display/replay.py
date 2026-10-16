"""Replay one already-authorized final production artifact, without API calls."""
import argparse, hashlib, json, os, sys
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--runtime',type=Path,required=True,help='Directory containing the extracted runtime src/ and probe/')
p.add_argument('--case',required=True,help='Original input basename, e.g. five_transistor_ota')
p.add_argument('--method',choices=['anchor_v3','anchor_v3_twinE'],default='anchor_v3_twinE')
p.add_argument('--release12',action='store_true',help='Use no model plan, as in the independent acceptance')
p.add_argument('--out',type=Path,required=True,help='New artifact stem; do not overwrite archived artifacts')
a=p.parse_args();base=Path(__file__).resolve().parent;runtime=a.runtime.resolve()
required_env={'PYTHONHASHSEED':'0','N2S_PROFILE':'r3','N2S_CPSAT_DET':'1','N2S_CPSAT_WORKERS':'2'}
if any(os.environ.get(k)!=v for k,v in required_env.items()):
 raise SystemExit('Set the recorded environment before launching Python: '+ ' '.join(k+'='+v for k,v in required_env.items()))
manifest=json.loads((base/'fixed12_manifest.json').read_text(encoding='utf-8'))
entry=next((r for r in manifest['items'] if r['file']==a.case+'.sp'),None)
if entry is None:raise SystemExit('Case is absent from the fixed input manifest')
input_path=base/'inputs'/entry['file']
if hashlib.sha256(input_path.read_bytes()).hexdigest()!=entry['sha256']:
 raise SystemExit('Input SHA256 differs from the frozen manifest')
for name,expected in json.loads((base/'source_hashes.json').read_text(encoding='utf-8')).items():
 if hashlib.sha256((runtime/name).read_bytes()).hexdigest()!=expected:raise SystemExit('Frozen runtime mismatch: '+name)
if a.release12 and a.method!='anchor_v3_twinE':raise SystemExit('release12 uses anchor_v3_twinE without a model plan')
if a.out.with_suffix('.drawio').exists():raise SystemExit('Choose a new output stem')
sys.path[:0]=[str(runtime/'src'),str(runtime)]
from n2s import llm
from scripts.run_align_deepseek import load_item
from n2s.search import run_arrangement
def no_api(*args,**kwargs):raise RuntimeError('API disabled for archived replay')
llm._call=no_api
item=load_item(input_path)
plan=None if a.release12 else json.loads((base/'plans'/f'al_{a.case}.json').read_text(encoding='utf-8'))
if plan is not None and plan.get('input_sha256')!=entry['sha256']:
 raise SystemExit('Plan input SHA256 differs from the frozen manifest')
row=run_arrangement(item,method=a.method,seed_block=0,plan_record=plan,artifact_stem=a.out)
a.out.with_suffix('.row.json').write_text(json.dumps(row,indent=2),encoding='utf-8')
print(json.dumps({'verified':row['verified'],'presentation':row.get('presentation'),'J':row['J']},indent=2))
