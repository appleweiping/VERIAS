"""Plan, or explicitly execute, the captured final05 command scopes on a checkout.

This does not reconstruct an older checkout or claim the old totals for new code.
"""
from pathlib import Path
import argparse
import hashlib
import json
import subprocess
import sys
import time


def fingerprint(repo):
    return {str(p.relative_to(repo)): hashlib.sha256(p.read_bytes()).hexdigest()
            for name in ('src', 'probe', 'scripts', 'tests') for p in sorted((repo/name).rglob('*.py'))}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--python',default=sys.executable)
    p.add_argument('--execute',action='store_true',help='Without this flag only print the mapped commands')
    p.add_argument('--require-recorded-source',action='store_true')
    a=p.parse_args();repo=a.repo.resolve();out=a.out.resolve();package=Path(__file__).resolve().parent
    capture=package/'continuation/final-regression-05'
    stages=json.loads((capture/'STAGES.json').read_text())
    expected=json.loads((capture/'START_SNAPSHOT.json').read_text())['sha256']
    start=fingerprint(repo)
    differences={n:{'recorded05':expected.get(n),'supplied_checkout':start.get(n)}
                 for n in sorted(start.keys()|expected.keys()) if start.get(n)!=expected.get(n)}
    plan=[]
    for stage in stages:
        command=[arg.replace('/workspace/n2s-cloud/continuation/final-regression-05',str(out))
                 .replace('/workspace/Netlist2Schematic',str(repo)) for arg in stage['command']]
        if stage['stage']=='extended':command[0]=a.python
        plan.append({'stage':stage['stage'],'original_command':stage['command'],'replay_command':command})
    print(json.dumps({'recorded_source_matches':not differences,'source_difference_count':len(differences),
                      'scope':'The same selected command scopes, not the entire historical suite',
                      'commands':plan},indent=2))
    if not a.execute:return 0
    if a.require_recorded_source and differences:
        raise SystemExit('Supplied checkout differs from the recorded Python snapshot; no test executed.')
    out.mkdir(parents=True,exist_ok=False)
    (out/'SOURCE_AT_START.json').write_text(json.dumps(start,indent=2)+'\n')
    (out/'DIFFERENCES_FROM_RECORDED05.json').write_text(json.dumps(differences,indent=2)+'\n')
    results=[]
    for row in plan:
        t=time.monotonic()
        with (out/(row['stage']+'-process.log')).open('w') as log:
            rc=subprocess.run(row['replay_command'],cwd=repo,stdout=log,stderr=subprocess.STDOUT).returncode
        results.append(dict(row,returncode=rc,wall_seconds=time.monotonic()-t))
    end=fingerprint(repo)
    changed={n:{'start':start.get(n),'end':end.get(n)} for n in sorted(start.keys()|end.keys())
             if start.get(n)!=end.get(n)}
    result={'stages':results,'same_as_recorded05_source':not differences,
            'source_changes_during_this_replay':changed,
            'passed':all(r['returncode']==0 for r in results) and not changed}
    (out/'REPLAY_RESULT.json').write_text(json.dumps(result,indent=2)+'\n')
    return 0 if result['passed'] else 1


if __name__=='__main__':
    raise SystemExit(main())
