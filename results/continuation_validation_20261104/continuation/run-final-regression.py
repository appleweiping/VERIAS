from pathlib import Path
import datetime, hashlib, json, subprocess, sys, time, xml.etree.ElementTree as ET
repo=Path('/workspace/Netlist2Schematic')
out=Path(sys.argv[1]); out.mkdir(parents=True,exist_ok=False)
def now(): return datetime.datetime.now(datetime.timezone.utc).isoformat()
def fingerprint():
    return {str(p.relative_to(repo)):hashlib.sha256(p.read_bytes()).hexdigest()
            for root in ('src','probe','scripts','tests') for p in sorted((repo/root).rglob('*.py'))}
start={'started_utc':now(),'branch':subprocess.check_output(['git','branch','--show-current'],cwd=repo,text=True).strip(),
       'head':subprocess.check_output(['git','rev-parse','HEAD'],cwd=repo,text=True).strip(),'sha256':fingerprint(),
       'scope':'Current core acceptance followed by current rounds4–7 and migrated active legacy contracts; historical removed proposal stubs remain in original whole-repository audit.'}
(out/'START_SNAPSHOT.json').write_text(json.dumps(start,indent=2)+'\n')
extra=[]
for pattern in ('test_I1*.py','test_I2*.py','test_I5*.py','test_I6*.py','test_I7*.py','test_DATA*.py'):
    extra += [str(p.relative_to(repo)) for p in sorted((repo/'tests/round3').glob(pattern))]
extra += ['tests/round3/test_EVALA_oracles.py','tests/round3/test_I4_readback_scoring.py',
          'tests/round3/test_I8_final_contract.py','tests/round3/test_I8_pdk_hierarchy_inputs.py',
          'tests/round3/test_I8_revised_acceptance.py']
stages=[('core',['bash','scripts/server/verify_round3b.sh',str(repo),str(out/'core')]),
        ('extended',[sys.executable,'-m','pytest','-q','tests/round4','tests/round5','tests/round6','tests/round7',*extra,
                     '--junitxml='+str(out/'extended.xml'),'--basetemp='+str(out/'pytest-tmp')])]
results=[]
for name,cmd in stages:
    t=time.monotonic(); row={'stage':name,'command':cmd,'started_utc':now()}; print('start',name,flush=True)
    with (out/(name+'-process.log')).open('w') as f:
        p=subprocess.run(cmd,cwd=repo,stdout=f,stderr=subprocess.STDOUT)
    row.update(returncode=p.returncode,wall_seconds=time.monotonic()-t,ended_utc=now())
    xml=out/'core/acceptance.xml' if name=='core' else out/'extended.xml'
    if xml.exists():
        root=ET.parse(xml); ts=root.findall('.//testcase')
        row['tests']={'collected':len(ts),'failures':sum(x.find('failure') is not None for x in ts),
                      'errors':sum(x.find('error') is not None for x in ts),'skips':sum(x.find('skipped') is not None for x in ts)}
    results.append(row); (out/'STAGES.json').write_text(json.dumps(results,indent=2)+'\n'); print(row,flush=True)
end=fingerprint(); changes={p:{'start':start['sha256'].get(p),'end':end.get(p)} for p in start['sha256'].keys()|end.keys() if start['sha256'].get(p)!=end.get(p)}
final={'ended_utc':now(),'stages':results,'source_changes_during_run':changes,'same_source_snapshot':not changes,
       'status':'passed' if all(r['returncode']==0 for r in results) and not changes else 'review_required'}
(out/'FINAL.json').write_text(json.dumps(final,indent=2)+'\n'); print(final['status'],flush=True)
sys.exit(0 if final['status']=='passed' else 1)
