"""Registered per-accepted-view native/mutation matrix. No generator or simulator."""
from pathlib import Path
import argparse
import json
import shutil
import sys
import time

from run_pilot_once import HERE, ROOT, sha, write, check


def intended_axis_detected(name, result, observed, config):
    """Credit the registered mutated field only after an actual native run."""
    if result.get('native', {}).get('status') != 'passed':
        return False
    if name == 'whole_scene_reflection':
        return observed.get('status') == 'failed'
    if name == 'missing_formal':
        return result.get('ports', {}).get('status') == 'failed'
    targets = {
        'gate_disconnect': ('pins_status', 'OrderedPinMismatch', config['outputs'][0], 'pins.g'),
        'bulk_disconnect': ('pins_status', 'OrderedPinMismatch', config['reference'], 'pins.b'),
        'changed_model': ('attributes_status', 'AttributeMismatch', config['reference'], 'model'),
        'changed_width': ('attributes_status', 'AttributeMismatch', config['reference'], 'params.w'),
    }
    if name not in targets:
        return False
    subaxis, code, device, field = targets[name]
    fidelity = result.get('pin_fidelity', {})
    if fidelity.get('status') != 'failed' or fidelity.get(subaxis) != 'failed':
        return False
    # Both registered inputs are SPICE and use case-insensitive identities.
    # Require the concrete mutated instance and field, not an unrelated error.
    return any(isinstance(issue, dict) and issue.get('code') == code
               and isinstance(issue.get('ref'), str)
               and issue['ref'].casefold() == device.casefold()
               and issue.get('field') == field
               for issue in fidelity.get('issues', ()))


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--case',choices=('ota','dual'),required=True)
    ap.add_argument('--authorization',type=Path,required=True)
    args=ap.parse_args()
    reg=json.loads((HERE/'REGISTRATION.json').read_text());auth=json.loads(args.authorization.read_text())
    assert auth['decision']=='GO_A114_REGISTERED_ONE_SHOT' and args.case in auth['cases']
    assert auth['allow_native_matrix'] is True and auth['registration_sha256']==sha(HERE/'REGISTRATION.json')
    assert auth['source_freeze_sha256']==sha(HERE/'SOURCE_FREEZE.json')
    frozen=json.loads((HERE/'SOURCE_FREEZE.json').read_text())['files']+reg['runner_files']
    assert all(r['matches'] for r in check(frozen))
    started=json.loads((HERE/(args.case+'.STARTED.json')).read_text())
    assert time.time()-started['started_unix']<reg['outer_seconds']
    write(HERE/(args.case+'.NATIVE_STARTED.json'),{'authorization_sha256':sha(args.authorization),'at':time.time()})
    sys.path[:0]=[str(ROOT/'src'),str(ROOT),str(ROOT/'scripts')]
    from n2s.align_inputs import load_prepared,registry_for
    from n2s.config import profile
    from n2s.drawio import read_drawio
    from n2s.pipeline import evaluate
    from n2s.saved_layout_observer import observe_saved_reference
    from n2s.layout_contracts import bind_reference_source
    from r4_run_designer import build_arm
    from verify_align_ngspice import verify_saved_drawing,verify_native_bundle,required_structural_checks_passed
    from mutations import mutate,downgrade_formal
    cfg=reg['cases'][args.case];run=Path(cfg['run_directory']);case=run/'output'/cfg['id']
    out=run/'native_matrix';out.mkdir(exist_ok=False)
    meta=json.loads(Path(cfg['inputs']).read_text())['pairs'][0];source=load_prepared(meta)
    deck=Path(meta['normalized_path']).read_text();registry=registry_for(meta)
    ctx,_,_,_=build_arm({'id':meta['id'],'circuit':source},reg['common']['arm'],0,
        source_binding=bind_reference_source(source,deck,json.dumps(meta,sort_keys=True)),
        execution_config=profile('r3'),**reg['common']['features'])
    assert ctx.reference_contract.status=='required'
    # Reserve the final native allowance even if its attempt left no report.
    count=1
    final_report_observed=(case/'native/report.json').exists()
    records=[]; errors=[]
    def native_call(label,callback):
        nonlocal count
        if count>=cfg['native_limit'] or time.time()-started['started_unix']>=reg['outer_seconds']:
            raise RuntimeError('registered native/time ceiling exhausted')
        count+=1
        write(out/f'{count:02d}.STARTED.json',{'label':label,'charged_native_request':count})
        result=callback()
        write(out/f'{count:02d}.RESULT.json',{'label':label,'passed':required_structural_checks_passed(result)})
        return result
    candidates=[];expected_n=None
    try:
        inventory=case/'candidates.json'
        candidates=json.loads(inventory.read_text()) if inventory.exists() else []
        row_path=case/'search.json'
        row=json.loads(row_path.read_text()) if row_path.exists() else {}
        expected_n=row.get('n_unique')
        if len(candidates)>cfg['target'] or expected_n!=len(candidates) or [c.get('idx') for c in candidates]!=list(range(len(candidates))):
            errors.append('candidate inventory count/indices disagree with row.n_unique or target')
        if errors:
            raise ValueError('invalid frozen candidate inventory')
        for candidate in candidates:
            metrics=candidate.get('accepted_metrics') or {}
            if not metrics.get('verified') or (metrics.get('reference_layout') or {}).get('status')!='passed':
                records.append({'idx':candidate.get('idx'),'positive_native':False,'mutations':[], 'error':'required accepted inventory proof missing or false'})
                errors.append('invalid required accepted inventory entry')
                continue
            path=case/candidate['accepted_file'];text=path.read_text()
            assert sha(path)==candidate['DCO_artifact_sha256']
            branch=out/f"candidate_{candidate['idx']:03d}";branch.mkdir()
            proof=observe_saved_reference(ctx.reference_contract,text)
            assert proof['status']=='passed'
            positive=native_call('accepted_positive',lambda:verify_saved_drawing(source,path,source_deck=deck,
                top=source.name,out_dir=branch/'positive',registry=registry,testbench=None))
            good=required_structural_checks_passed(positive)
            record={'idx':candidate['idx'],'file':str(path),'sha256':sha(path),'positive_native':good,'mutations':[]}
            records.append(record)
            write(branch/'POSITIVE.json',record)
            if not good:
                record['mutations_status']='blocked_by_failed_native_positive';continue
            for category in reg['mutations']:
                name=category['id'];target=branch/name;target.mkdir()
                if name=='missing_formal':
                    shutil.copytree(branch/'positive/bundle',target/'bundle')
                    downgrade_formal(target/'bundle','vout')
                    result=native_call(name,lambda:verify_native_bundle(source,target/'bundle',source_deck=deck,
                        top=source.name,out_dir=target/'native',boundary_drawing=path,registry=registry,testbench=None))
                    observed={'status':'passed'};p=None
                else:
                    changed,mutation=mutate(text,name,cfg['reference'],cfg['outputs'][0])
                    mutation['independent_source_expectation']={'model':cfg['reference_original_model'],'attribute_tokens':cfg['reference_original_attribute_tokens']}
                    write(target/'MUTATION.json',mutation)
                    changed_path=target/'mutant.drawio';changed_path.write_text(changed)
                    observed=observe_saved_reference(ctx.reference_contract,changed)
                    p=evaluate(source,read_drawio(changed),via_drawio=False,cfg=profile('r3'))['verified']
                    result=native_call(name,lambda:verify_saved_drawing(source,changed_path,source_deck=deck,
                        top=source.name,out_dir=target/'native',registry=registry,testbench=None))
                n=required_structural_checks_passed(result)
                expected=intended_axis_detected(name,result,observed,cfg)
                record['mutations'].append({'category':name,'layout':observed,'saved_structural':p,
                                            'native':n,'expected_axis_detected':expected})
                write(target/'AXES.json',record['mutations'][-1])
    except Exception as exc:
        errors.append(type(exc).__name__+': '+str(exc))
    try:
        unchanged=all(r['matches'] for r in check(frozen))
    except Exception as exc:
        unchanged=False;errors.append('postcheck: '+str(exc))
    summary={'records':records,'charged_native_requests_including_final':count,'ceiling':cfg['native_limit'],
        'reserved_final_native_allowance':1,'final_native_report_observed':final_report_observed,
        'errors':errors,'expected_inventory_count':expected_n,
        'all_expected':not errors and len(records)==len(candidates) and len(records)>0 and all(r['positive_native'] and len(r['mutations'])==6 and
            all(m['expected_axis_detected'] for m in r['mutations']) for r in records),
        'simulation':0,'retry':False,'source_unchanged':unchanged}
    write(out/'SUMMARY.json',summary)
    return 0 if summary['all_expected'] and summary['source_unchanged'] else 2


if __name__=='__main__':
    try:
        raise SystemExit(main())
    except Exception as exc:
        # Once a native phase directory exists, even a source/precondition error
        # must leave a summary. Never allocate a run for an unauthorized call.
        try:
            key=sys.argv[sys.argv.index('--case')+1]
            registration=json.loads((HERE/'REGISTRATION.json').read_text())
            directory=Path(registration['cases'][key]['run_directory'])/'native_matrix'
            if directory.exists() and not (directory/'SUMMARY.json').exists():
                starts=list(directory.glob('*.STARTED.json'))
                write(directory/'SUMMARY.json',{'all_expected':False,'error':type(exc).__name__+': '+str(exc),
                      'reserved_final_native_allowance':1,'native_start_markers':len(starts),'retry':False})
        finally:
            raise

