"""Finite original-source checks use parsed categories, never name heuristics."""
from types import SimpleNamespace as NS
import pytest
from n2s.eda.source_invocation import compare_source_invocations


def circuit(*rows):
    return NS(dialect='spice',devices=[NS(name=name,letter=letter) for name,letter in rows])


def test_explicit_and_spectre_named_subckt_calls_remain_x():
    source=circuit(('Xdecl','X'),('I0','X'),('OddCapName','C'),('I_like_mos_name','M'))
    assert compare_source_invocations(source,source)['status']=='passed'


@pytest.mark.parametrize('letter',['C','M'])
def test_registered_x_cannot_replace_source_primitive_invocation(letter):
    report=compare_source_invocations(circuit(('same','M' if letter=='M' else 'C')),circuit(('same','X')))
    assert report['status']=='failed'
    assert report['issues']==[{'device':'same','source_letter':letter,'actual_letter':'X'}]


def test_missing_source_category_is_unsupported_not_inferred_from_name_or_kind():
    report=compare_source_invocations(circuit(('M5','')),circuit(('M5','M')))
    assert report['status']=='unsupported' and report['issues'][0]['code']=='SourceInvocationUnavailable'


def test_duplicate_actual_identity_cannot_hide_a_changed_category():
    report=compare_source_invocations(circuit(('M5','M')),circuit(('M5','M'),('M5','X')))
    assert report['status']=='failed' and report['issues'][0]['actual_count']==2


# Actual original-source supplemental artifacts share this cause-level guard.
from pathlib import Path
from copy import deepcopy
import base64
import hashlib
import json
import os
import re
import shutil

ROOT=Path(__file__).resolve().parents[2]
NATIVE=bool(os.environ.get('N2S_XSCHEM') or shutil.which('xschem'))


@pytest.fixture(scope='module',params=[0,1,2])
def actual_supplement(request,tmp_path_factory):
    if not NATIVE:pytest.skip('actual xschem required')
    from n2s.align_inputs import prepare_gate_driver_supplement,prepare_comparator_supplement
    from scripts.verify_align_supplement import verify_supplemental_artifact
    out=tmp_path_factory.mktemp('invocation-original-profile')
    if request.param==0:
        meta=prepare_gate_driver_supplement(ROOT/'data/align_pairs',out/'inputs')['pairs'][0]
        drawing=ROOT/'tests/round7/fixtures/gate_driver_bulk4.drawio';target='M5'
    else:
        meta=prepare_comparator_supplement(ROOT/'data/align_pairs',out/'inputs')['pairs'][request.param-1]
        drawing=ROOT/'tests/round7/fixtures/clocked_comparator_bulk4.drawio';target='M0'
    positive=verify_supplemental_artifact(meta,drawing,out_dir=out/'positive')
    assert positive['status']=='passed',positive
    assert positive['drawing_source_invocations']['status']==positive['native_source_invocations']['status']=='passed'
    return meta,drawing,target,positive


def test_wrong_actual_saved_category_is_not_repaired_by_legacy_correct_native(actual_supplement,tmp_path):
    from n2s.drawio import read_drawio,to_drawio
    from n2s.extract import extract
    from scripts.verify_align_supplement import verify_supplemental_artifact
    meta,drawing,target,positive=actual_supplement
    original=drawing.read_bytes();scene=read_drawio(original.decode(),scene=True)
    inst=next(i for i in scene.insts.values() if i.dev==target)
    assert inst.attrs['n2s_letter']=='M';inst.attrs['n2s_letter']='X'
    path=tmp_path/'wrong-invocation.drawio';path.write_text(to_drawio(scene))
    observed,_=extract(read_drawio(path.read_text(),scene=True),naming='r3',ir='canon')
    assert next(d for d in observed.devices if d.name==target).letter=='X'
    failed=verify_supplemental_artifact(meta,path,out_dir=tmp_path/'fresh-wrong')
    assert failed['status']=='failed' and failed['drawing_source_invocations']['status']=='failed'
    # Same legacy failed-receipt scenario already required for wrong D/S artifacts.
    legacy=deepcopy(positive['native_report']);legacy['supplemental_artifact_binding']=failed['artifact_binding']
    reused=verify_supplemental_artifact(meta,path,out_dir=tmp_path/'legacy-reuse',native_report=legacy)
    assert reused['native_required_profile'] and reused['drawing_pin_fidelity']['status']=='passed'
    assert reused['drawing_source_invocations']['status']=='failed'
    assert reused['native_source_invocations']['status']=='passed' and reused['status']=='failed'
    assert drawing.read_bytes()==original


def test_actual_native_prefix_change_is_observed_after_actual_name_map_restoration(actual_supplement,tmp_path):
    from n2s.eda.xschem import run_xschem,read_sidecar
    from scripts.verify_align_supplement import verify_supplemental_artifact
    meta,drawing,target,positive=actual_supplement
    report=deepcopy(positive['native_report']);bundle=tmp_path/'native'
    shutil.copytree(report['native']['bundle'],bundle);schematic=next(bundle.glob('*.sch'))
    text=schematic.read_text();side=read_sidecar(text)
    assert side['name_map']['inst'][target]==target
    side['name_map']['inst'][target]='X'+target
    encoded=base64.b64encode(json.dumps(side).encode()).decode()
    text,count=re.subn(r'n2s_sidecar=[A-Za-z0-9+/=]+','n2s_sidecar='+encoded,text);assert count==1
    lines=text.splitlines();i=next(i for i,line in enumerate(lines) if 'name='+target+' ' in line)
    lines[i]=lines[i].replace('name='+target+' ','name='+target+' spiceprefix=X ')
    schematic.write_text('\n'.join(lines)+'\n')
    for p in bundle.glob('*.n2s.json'):
        d=json.loads(p.read_text())
        if target in d.get('name_map',{}).get('inst',{}):
            d['name_map']['inst'][target]='X'+target;p.write_text(json.dumps(d,indent=2)+'\n')
    raw=run_xschem(schematic,lvs=True);(tmp_path/'actual_mutated.sp').write_text(raw)
    assert any(line.startswith('X'+target+' ') for line in raw.splitlines())
    report['native']['bundle']=str(bundle)
    result=verify_supplemental_artifact(meta,drawing,out_dir=tmp_path/'check',native_report=report)
    assert result['drawing_source_invocations']['status']=='passed'
    assert result['native_source_invocations']['status']=='failed' and result['status']=='failed'
    assert {'device':target,'source_letter':'M','actual_letter':'X'} in result['native_source_invocations']['issues']
