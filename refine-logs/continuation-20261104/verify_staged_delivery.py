"""Independently verify delivery manifests in actual staged Git bytes."""
from pathlib import Path
import argparse, datetime, hashlib, json, subprocess, tarfile, tempfile

p=argparse.ArgumentParser(); p.add_argument('output'); args=p.parse_args()
repo=Path('/workspace/Netlist2Schematic'); out=Path(args.output)
out.mkdir(parents=True,exist_ok=False)
branch=subprocess.check_output(['git','branch','--show-current'],cwd=repo,text=True).strip()
assert branch=='gpt/align-review-open-pdk-20261104',branch
tree=subprocess.check_output(['git','write-tree'],cwd=repo,text=True).strip()
packages=['align_review_20261104','open_pdk_review_20261104',
          'nsx_freeze2_reconstruction_20261104','continuation_validation_20261104']
for name in ('gate_driver_review_20261104','charge_pump_review_20261104'):
    if (repo/'results'/name).is_dir(): packages.append(name)
archive=out/'staged-packages.tar'
with archive.open('wb') as f:
    subprocess.run(['git','archive',tree,*['results/'+x for x in packages]],cwd=repo,stdout=f,check=True)
export=out/'export'; export.mkdir()
with tarfile.open(archive) as t:
    for m in t.getmembers():
        assert m.isfile() or m.isdir(),m.name
        assert not m.name.startswith('/') and '..' not in Path(m.name).parts,m.name
    t.extractall(export)
archive.unlink()
results=[]
for name in packages:
    root=export/'results'/name
    mf=root/('PACKAGE_FILES.json' if name.startswith('nsx_') else 'SHA256SUMS.json')
    expected=json.loads(mf.read_text())['files']; seen=set()
    for row in expected:
        rel=row['path']; assert rel not in seen,rel; seen.add(rel)
        assert not Path(rel).is_absolute() and '..' not in Path(rel).parts,rel
        path=root/rel; assert path.is_file() and not path.is_symlink(),str(path)
        b=path.read_bytes(); assert len(b)==row['bytes'] and hashlib.sha256(b).hexdigest()==row['sha256'],str(path)
    exclusions={mf.name}
    if name.startswith('nsx_'):
        exclusions|={'evidence.tar.gz','evidence.tar.gz.sha256'}
        a=root/'evidence.tar.gz'; actual=hashlib.sha256(a.read_bytes()).hexdigest()
        assert (root/'evidence.tar.gz.sha256').read_text().split()[0]==actual
    actual={str(x.relative_to(root)) for x in root.rglob('*') if x.is_file()}
    assert actual==seen|exclusions,{'package':name,'extra':sorted(actual-seen-exclusions),'missing':sorted(seen-actual)}
    row={'package':name,'manifest_sha256':hashlib.sha256(mf.read_bytes()).hexdigest(),
         'manifest_files':len(seen),'git_files':len(actual),'status':'passed',
         'git_subtree':subprocess.check_output(['git','rev-parse',tree+':results/'+name],cwd=repo,text=True).strip()}
    if (root/'verify_package.py').exists():
        run=subprocess.run([str(repo/'.venv/bin/python'),'-B',str(root/'verify_package.py')],cwd=root,capture_output=True,text=True)
        (out/(name+'-verify.log')).write_text(run.stdout+run.stderr)
        assert run.returncode==0,run.stdout+run.stderr
        row['portable_verifier_returncode']=run.returncode
    results.append(row)
result={'checked_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'branch':branch,'staged_git_tree':tree,'export':str(export),'results':results,
        'meaning':'Hashes and complete file sets verified from actual staged Git export, independent of ignored workspace files.',
        'status':'passed'}
(out/'ROOT_STAGED_DELIVERY_REVIEW.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
