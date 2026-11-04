"""Continue only the original frozen driver's post-generation argv; never import current n2s."""
import collections,datetime,json,os,subprocess,sys,time
from pathlib import Path
ROOT=Path('/workspace/n2s-cloud/claude-freeze2-replay')
RUN=Path('/workspace/n2s-cloud/continuation/nsx-freeze2-recovery-01')
PIN='c5f16e717589a442f25e8db7b54a2301d68be798'

def now(): return datetime.datetime.now(datetime.timezone.utc).isoformat()
def write(name,obj): (RUN/name).write_text(json.dumps(obj,indent=2,default=str)+'\n')
assert Path.cwd()==ROOT
assert subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()==PIN
assert os.environ['N2S_REPO']==str(ROOT)
assert os.environ['N2S_PROFILE']=='r3' and os.environ['PYTHONHASHSEED']=='0'
assert os.environ['N2S_CPSAT_DET']=='1' and os.environ['N2S_CPSAT_WORKERS']=='2'
assert Path(os.environ['N2S_XSCHEM_LIBRARY']).is_dir()
for key in ['N2S_XSCHEM','N2S_NETGEN','N2S_NGSPICE']: assert os.access(os.environ[key],os.X_OK)
sample=json.loads((RUN/'SAMPLE.json').read_text());ids=[c['id'] for c in sample['sample']]
built=[i for i in ids if (RUN/'inputs'/f'{i}.sp').is_file()]
assert len(ids)==49 and len(built)==48 and sample['freeze_commit']==PIN
owner=RUN/'DOWNSTREAM_ORCHESTRATOR.json'
with owner.open('x') as f: json.dump({'started_at':now(),'pid':os.getpid(),'source_commit':PIN,'status':'waiting_for_all_generation_receipts','original_driver':str(ROOT/'scripts/r7_nsx/run_sample.sh'),'expected_generation_receipts':len(built)},f,indent=2)
last=-1
while True:
 try:
  receipts=json.loads((RUN/'RUN_PROCESS_RECEIPTS.json').read_text())
  env=json.loads((RUN/'ENVIRONMENT.json').read_text())
 except (json.JSONDecodeError,FileNotFoundError):
  time.sleep(5);continue
 complete={r['id'] for r in receipts}
 assert complete<=set(built) and len(complete)==len(receipts)
 if len(receipts)!=last:
  print(json.dumps({'at':now(),'generation_completed':len(receipts),'expected':48,'returncodes':dict(collections.Counter(r['returncode'] for r in receipts))}),flush=True);last=len(receipts)
 if len(complete)==len(built) and env['status']=='generation_complete': break
 time.sleep(5)
# Fresh destinations only. Do not overwrite any earlier failed postprocessing output.
for name in ['del','ng','df.json','df.md','CRAW_CHECK.json','SUMMARY.json','SUMMARY.md','STATS.json']:
 assert not (RUN/name).exists(),f'preserve existing output; destination already exists: {name}'
write('ENVIRONMENT.generation-complete.json',env)
owner_data=json.loads(owner.read_text());owner_data.update(status='running_original_downstream_stages',generation_completed_at=now());write(owner.name,owner_data)
IDS=','.join(ids);BUILT=','.join(built)
# Exact argv of frozen run_sample.sh after `step run`, with absolute run-directory substitutions.
stages=[
 ('export',['python','scripts/r4_export_deliverables.py','--run',str(RUN/'run'),'--arm-suffix','r7','--seed','0','--out',str(RUN/'del'),'--inputs',str(RUN/'inputs')]),
 ('ngspice',['python','scripts/r6_ngspice_check.py','--deliverables',str(RUN/'del'),'--inputs',str(RUN/'inputs'),'--out',str(RUN/'ng'),'--mutations','12']),
 ('df',['python','scripts/r7_nsx/layout_fidelity.py','--drawings',str(RUN/'del'),'--annotations',str(RUN/'annotations'),'--inputs',str(RUN/'inputs'),'--json',str(RUN/'df.json'),'--md',str(RUN/'df.md')]),
 ('craw',['python','scripts/r7_nsx/check_craw.py','--ids',BUILT,'--nsx',str(RUN),'--drawings',str(RUN/'del')]),
 ('summary',['python','scripts/r7_nsx/summarize.py','--ids',IDS,'--nsx',str(RUN),'--run',str(RUN/'run'),'--deliverables',str(RUN/'del'),'--ngspice',str(RUN/'ng'),'--df',str(RUN/'df.json'),'--md',str(RUN/'SUMMARY.md')]),
 ('statistics',['python','scripts/r7_nsx/results_stats.py','--nsx',str(RUN),'--sample',str(RUN/'SAMPLE.json'),'--json',str(RUN/'STATS.json')]),
]
records=[]
for stage,argv in stages:
 log=RUN/'logs'/f'{stage}-reconstruction-01.log'
 assert not log.exists()
 start=now();t=time.monotonic();print(json.dumps({'at':start,'stage':stage,'status':'started','argv':argv}),flush=True)
 with log.open('x') as f: result=subprocess.run(argv,cwd=ROOT,stdout=f,stderr=subprocess.STDOUT)
 row={'stage':stage,'argv':argv,'cwd':str(ROOT),'source_commit':PIN,'started_at':start,'finished_at':now(),'returncode':result.returncode,'seconds':time.monotonic()-t,'log':str(log)}
 records.append(row);write('DOWNSTREAM_PROCESS_RECEIPTS.json',records)
 print(json.dumps(row),flush=True)
owner_data.update(status='downstream_processes_complete',finished_at=now(),returncodes={r['stage']:r['returncode'] for r in records});write(owner.name,owner_data)
print('FROZEN_DOWNSTREAM_PROCESSING_DONE',flush=True)
