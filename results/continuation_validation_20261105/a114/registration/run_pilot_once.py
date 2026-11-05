"""One registered A114 generation+native window; requires explicit root GO."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import signal
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = Path('/workspace/Netlist2Schematic')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path, value):
    with Path(path).open('x') as f:
        json.dump(value, f, indent=2, default=str); f.write('\n')


def check(records):
    return [dict(r, actual_sha256=sha(r['path']), matches=sha(r['path']) == r['sha256']) for r in records]


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--case',choices=('ota','dual'),required=True)
    ap.add_argument('--authorization',type=Path,required=True)
    args=ap.parse_args()
    reg=json.loads((HERE/'REGISTRATION.json').read_text())
    auth=json.loads(args.authorization.read_text())
    if (auth.get('decision') != 'GO_A114_REGISTERED_ONE_SHOT' or args.case not in auth.get('cases',[])
            or auth.get('registration_sha256') != sha(HERE/'REGISTRATION.json')
            or auth.get('source_freeze_sha256') != sha(HERE/'SOURCE_FREEZE.json')
            or auth.get('allow_native_matrix') is not True):
        ap.error('root authorization does not bind this complete generation/native window')
    cfg=reg['cases'][args.case]
    frozen=json.loads((HERE/'SOURCE_FREEZE.json').read_text())['files']+reg['runner_files']
    before=check(frozen)
    if not all(r['matches'] for r in before):ap.error('frozen source/input/script mismatch')
    out=Path(cfg['run_directory'])
    if out.exists():ap.error('run directory must be new')
    marker=HERE/(args.case+'.STARTED.json')
    started=time.time()
    write(marker,{'authorization':str(args.authorization),'authorization_sha256':sha(args.authorization),
                  'registration_sha256':sha(HERE/'REGISTRATION.json'),'started_unix':started,'out':str(out)})
    out.mkdir()
    write(out/'BEFORE.json',before)
    env=os.environ.copy()
    env.update(N2S_REPO=str(ROOT),N2S_PROFILE='r3',PYTHONHASHSEED='0',N2S_CPSAT_DET='1',N2S_CPSAT_WORKERS='2',
               PYTHONPATH=f'{ROOT}/src:{ROOT}:{ROOT}/scripts',OPENAI_OFFLINE='1',MPLBACKEND='Agg',
               N2S_XSCHEM='/workspace/n2s-cloud/eda/bin/xschem')
    commands=[cfg['generation_command'],[str(ROOT/'.venv/bin/python'),str(HERE/'native_matrix_once.py'),
              '--case',args.case,'--authorization',str(args.authorization)]]
    results=[]
    for phase,command in zip(('generation','native_matrix'),commands):
        remaining=reg['outer_seconds']-(time.time()-started)
        if remaining<=0:
            results.append({'phase':phase,'status':'outer_timeout_before_phase'});break
        with (out/(phase+'.log')).open('xb') as log:
            p=subprocess.Popen(command,cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
            try:code=p.wait(timeout=remaining);timed_out=False
            except subprocess.TimeoutExpired:
                os.killpg(p.pid,signal.SIGKILL);code=p.wait();timed_out=True
        results.append({'phase':phase,'command':command,'returncode':code,'timed_out':timed_out})
        if timed_out:break
        # Even a failed quality result may retain accepted candidates. Native
        # matrix inspects only those artifacts; it never starts another search.
    after=check(frozen)
    write(out/'AFTER.json',after)
    write(out/'PROCESS_RESULT.json',{'phases':results,'seconds':time.time()-started,'source_unchanged':all(r['matches'] for r in after),
                                    'generation_invocations':1,'retry':False})
    return 0 if all(r.get('returncode')==0 for r in results) and all(r['matches'] for r in after) else 2


if __name__=='__main__':raise SystemExit(main())
