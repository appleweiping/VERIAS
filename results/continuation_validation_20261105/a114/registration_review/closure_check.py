import hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
REG=Path('/workspace/n2s-cloud/continuation/A114-pilot-registration-01')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
ready=json.loads((REG/'READINESS.json').read_text());reg=json.loads((REG/'REGISTRATION.json').read_text());freeze=json.loads((REG/'SOURCE_FREEZE.json').read_text());v1=json.loads((HERE/'freeze001/REGISTRATION.json').read_text())
assert sha(REG/'READINESS.json')=='77a4fde83989d0132760d38eb9c3a8696cab98436700eb9b34befbdf8e3d5d18'
assert sha(REG/'REGISTRATION.json')=='7b3e7184c29635c666242fbf13ef2895a934595509ab1086c96af179c7f69516'
for r in ready['files']:assert sha(r['path'])==r['sha256']==sha(r['snapshot']),r['path']
for r in freeze['files']+reg['runner_files']:assert sha(r['path'])==r['sha256'],r['path']
for key in ('cases','common','outer_seconds','native_budget','generation_invocations_per_case','extra_seeds_or_retry','old_budget_reset'):assert v1[key]==reg[key],key
for name in ('SOURCE_FREEZE.json','CONFIG.json','EFFECTIVE_BEHAVIOR.json','run_pilot_once.py','mutations.py'):assert sha(HERE/'freeze001'/name)==sha(HERE/'freeze003'/name),name
cfg=json.loads((REG/'CONFIG.json').read_text());assert cfg['feature_options']==reg['common']['features'];assert cfg['testbench'] is None and reg['common']['testbench'] is None
pre=json.loads((REG/'SOURCE_PREFLIGHT.json').read_text());assert pre['configuration_identical_across_cases'] is True
OR=Path('/workspace/n2s-cloud/continuation/source-oracle-A114-expectations-01');of=json.loads((OR/'EXPECTATIONS_FREEZE.json').read_text())
for name,h in of['files'].items():assert sha(OR/name)==h
for key,file in [('ota','real_ota.json'),('dual','exposed_dual.json')]:
 expected=json.loads((OR/file).read_text());e=expected['expected'];pc=pre['cases'][key];c=reg['cases'][key]
 assert pc['counts']==c['expected_counts'];assert pc['ordered_formals']==expected['source']['ordered_formals']==c['ordered_formals']
 assert pc['contract']['status']=='required';r,=pc['contract']['records'];assert r['reference']==e['reference']==c['reference'];assert set(r['outputs'])==set(e['outputs'])==set(c['outputs'])
 assert {frozenset(h) for h in r['hosts']}=={frozenset(h) for h in e['host_active_sets']}
 assert c['reference_original_model']==e['reference_literal']['model'];assert c['reference_original_attribute_tokens']==e['reference_literal']['raw_attribute_tokens']
 assert c['seed']==0 and c['max_attempts']==64 and c['soft_search_seconds']==180
 command=c['generation_command'];assert command[command.index('--target')+1]==str(c['target']);assert command[command.index('--max-attempts')+1]=='64';assert command[command.index('--max-seconds')+1]=='180'
 assert c['native_limit']==1+7*c['target'];assert not Path(c['run_directory']).exists();assert not (REG/(key+'.STARTED.json')).exists();assert not (REG/(key+'.NATIVE_STARTED.json')).exists()
assert reg['cases']['ota']['target']==4 and reg['cases']['dual']['target']==1 and reg['outer_seconds']==600
assert reg['native_budget']['total_validation_invocations_max']==37
print(json.dumps({'status':'PASS','readiness_sha256':sha(REG/'READINESS.json'),'registration_sha256':sha(REG/'REGISTRATION.json'),'source_freeze_sha256':sha(REG/'SOURCE_FREEZE.json'),'readiness_files_verified':len(ready['files']),'producer_source_input_hashes_verified':len(freeze['files']),'runner_hashes_verified':len(reg['runner_files']),'source_expectation_files_verified':len(of['files']),'common_config_budgets_unchanged':True,'fresh_run_roots':True,'actual_generation':0,'native':0,'simulation':0},indent=2))
