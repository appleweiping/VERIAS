"""Actual executable native context cannot substitute for drawn devices."""
import os
import shutil

import pytest

from n2s.config import profile
from n2s.drawio import to_drawio
from n2s.netlist import parse_top
from n2s.pipeline import generate
from scripts import verify_align_ngspice as H

native = pytest.mark.skipif(not (os.environ.get('N2S_XSCHEM') or shutil.which('xschem')),
                            reason='actual xschem required')


def physical_divider(tmp_path):
    deck, top, bench=H.diagnostic_fixture('divider')
    source=parse_top(deck,top,top=top,profile='r3',title=False)
    sch,_,_=generate(source,cfg=profile('r3'),time_limit=1)
    drawing=tmp_path/'saved.drawio';drawing.write_text(to_drawio(sch))
    positive=H.verify_saved_drawing(source,drawing,source_deck=deck,top=top,
                                   out_dir=tmp_path/'positive')
    assert H.required_structural_checks_passed(positive),positive
    assert positive['native_artifact']['count']==3  # two resistors and the explicitly drawn load capacitor
    bundle=tmp_path/'positive/bundle'
    path=next(bundle.glob('*.sch'))
    lines=path.read_text().splitlines(keepends=True)
    original=next(l for l in lines if l.startswith('C {devices/res.sym}') and 'name=R1 ' in l)
    return deck,top,source,bench,bundle,path,lines,original


@native
def test_actual_primitive_code_card_replacement_is_rejected_despite_identical_native_electrical_text(tmp_path):
    deck,top,source,bench,bundle,path,lines,original=physical_divider(tmp_path)
    raw=(tmp_path/'positive/xschem_actual.sp').read_text()
    primitive=next(l for l in raw.splitlines() if l.startswith('R1 '))
    replacement='C {devices/code_shown.sym} 0 0 0 0 {name=forged value="'+primitive+'"}\n'
    path.write_text(''.join(replacement if l==original else l for l in lines))
    report=H.verify_native_bundle(source,bundle,source_deck=deck,top=top,
                                  out_dir=tmp_path/'negative',testbench=bench)
    assert report['native']['status']=='passed',report
    assert report['legacy_graph']['status']=='passed',report
    assert report['pin_fidelity']['status']=='passed',report
    assert report['native_artifact']['status']=='failed',report
    assert 'NativeElementBodyInCode' in str(report['native_artifact'])
    assert report['structure']['status']=='failed'
    assert not H.required_structural_checks_passed(report)
    assert report['simulation']['status']=='blocked'


@native
@pytest.mark.parametrize('comment', ('', ' $ @pinlist'))
def test_actual_device_hardcoded_format_is_rejected_even_with_correct_primitive_card(tmp_path, comment):
    from n2s.eda import xschem as X
    from n2s.eda.xschem_read import parse_attrs
    deck,top,source,bench,bundle,path,lines,original=physical_divider(tmp_path)
    raw=(tmp_path/'positive/xschem_actual.sp').read_text()
    card=next(l for l in raw.splitlines() if l.startswith('R1 ')).split()
    prefix,properties=original.split(' {name=',1)
    props=parse_attrs('name='+properties.rsplit('}',1)[0])
    props['format']='@name '+' '.join(card[1:3])+' @value'+comment
    changed=prefix+' '+X._props(props)+'\n'
    path.write_text(''.join(changed if l==original else l for l in lines))
    report=H.verify_native_bundle(source,bundle,source_deck=deck,top=top,
                                  out_dir=tmp_path/'negative',testbench=bench)
    assert report['native']['status']=='passed',report
    assert report['pin_fidelity']['status']=='passed',report
    assert report['legacy_graph']['status']=='passed',report
    assert report['native_artifact']['status']=='failed',report
    assert 'NativePhysicalPinReferencesUnavailable' in str(report['native_artifact'])
    assert not H.required_structural_checks_passed(report)
    assert report['simulation']['status']=='blocked'


def test_missing_physical_audit_cannot_satisfy_required_native_profile():
    report={k:{'status':'passed'} for k in ('native','structure','name_bound','pin_fidelity','ports')}
    assert not H.required_structural_checks_passed(report)


@native
def test_simulation_artifact_audit_uses_actual_simulation_format_not_lvs_override(tmp_path, monkeypatch):
    from n2s import simcheck
    from n2s.eda import xschem as X
    from n2s.eda.xschem_read import parse_attrs
    deck,top,source,bench,bundle,path,lines,original=physical_divider(tmp_path)
    raw=(tmp_path/'positive/xschem_actual.sp').read_text()
    card=next(l for l in raw.splitlines() if l.startswith('R1 ')).split()
    prefix,properties=original.split(' {name=',1)
    props=parse_attrs('name='+properties.rsplit('}',1)[0])
    props['lvs_format']='@name @pinlist @value'
    props['format']='@name '+' '.join(card[1:3])+' @value'
    path.write_text(''.join(prefix+' '+X._props(props)+'\n' if l==original else l for l in lines))
    calls=[]
    monkeypatch.setattr(simcheck,'sim_agree',lambda *a,**k: calls.append('numerical') or {'agree':True})
    report=H.verify_native_bundle(source,bundle,source_deck=deck,top=top,
                                  out_dir=tmp_path/'mode_negative',testbench=bench)
    assert report['native_artifact']['status']=='passed',report
    assert H.required_structural_checks_passed(report),report
    assert report['simulation']['status']=='not_simulatable',report
    assert report['simulation']['native']['mode']=='simulation'
    assert report['simulation']['native']['artifact']['status']=='failed'
    assert 'NativePhysicalPinReferencesUnavailable' in str(report['simulation']['blockers'])
    assert calls==[]


@native
@pytest.mark.parametrize('card,ports,model', [
    ('R1 p n 1k','p n',''), ('E1 p n cp cn 2','p n cp cn',''),
    ('R1 p n r=20k','p n',''),('C1 p n c=1p','p n',''),('L1 p n l=10u','p n',''),
    ('I1 p n dc=200u','p n',''),('V1 p n dc=1','p n',''),
    ('G1 p n cp cn 1m','p n cp cn',''),
    ('Vctrl cp cn 0\nF1 p n Vctrl 2','p n cp cn',''),
    ('Vctrl cp cn 0\nH1 p n Vctrl 10','p n cp cn',''),
    ('M1 d g s b nm w=1u l=.2u','d g s b','.model nm nmos level=1'),
    ('Q1 c b e qm','c b e','.model qm npn'),
    ('Q1 c b e substrate qm','c b e substrate','.model qm npn')])
def test_actual_stock_primitive_modes_have_complete_physical_arity(tmp_path,card,ports,model):
    from n2s.eda import xschem as X
    deck='* actual finite primitive fixture\n.subckt primitive '+ports+'\n'+card+'\n.ends primitive\n'+model+'\n.end\n'
    source=parse_top(deck,'primitive',top='primitive',profile='r3',title=False)
    sch,_,_=generate(source,cfg=profile('r3'),time_limit=1)
    drawing=tmp_path/'saved.drawio';drawing.write_text(to_drawio(sch))
    report=H.verify_saved_drawing(source,drawing,source_deck=deck,top='primitive',out_dir=tmp_path/'native')
    assert report['drawing']['status']=='passed',report
    assert H.required_structural_checks_passed(report),report
    for lvs in (True,False):
        actual=X.renetlist(tmp_path/'native/bundle',lvs=lvs)
        audit=H._audit_native_artifact(tmp_path/'native/bundle',actual,lvs=lvs)
        assert audit['count']==len(actual.devices)
        assert all(i['mode']==('lvs' if lvs else 'simulation') for i in audit['instances'])


@native
def test_actual_saved_reference_only_coupling_has_real_coils_and_rejects_code_replacement(tmp_path):
    deck=('* actual two-coil source\n.subckt transformer a b\nL1 a 0 10u\nL2 b 0 20u\n'
          'K1 L1 L2 .99\n.ends transformer\n.end\n')
    source=parse_top(deck,'transformer',top='transformer',profile='r3',title=False)
    sch,_,_=generate(source,cfg=profile('r3'),time_limit=1)
    drawing=tmp_path/'saved.drawio';drawing.write_text(to_drawio(sch))
    report=H.verify_saved_drawing(source,drawing,source_deck=deck,top='transformer',out_dir=tmp_path/'positive')
    assert report['drawing']['status']=='passed',report
    assert H.required_structural_checks_passed(report),report
    assert report['native_artifact']['count']==3
    bundle=tmp_path/'positive/bundle';saved=next(bundle.glob('*.sch'))
    lines=saved.read_text().splitlines(keepends=True)
    coupling=next(l for l in lines if l.startswith('C {devices/k.sym}'))
    actual=(tmp_path/'positive/xschem_actual.sp').read_text()
    primitive=next(l for l in actual.splitlines() if l.startswith('K1 '))
    fake='C {devices/code_shown.sym} 0 0 0 0 {name=forged value="'+primitive+'"}\n'
    saved.write_text(''.join(fake if l==coupling else l for l in lines))
    bad=H.verify_native_bundle(source,bundle,source_deck=deck,top='transformer',out_dir=tmp_path/'negative')
    assert bad['native']['status']=='passed',bad
    assert bad['pin_fidelity']['status']=='passed',bad
    assert bad['native_artifact']['status']=='failed',bad
    assert not H.required_structural_checks_passed(bad)


@native
def test_actual_sky130_simulation_and_lvs_formats_preserve_registered_physical_interface(tmp_path):
    from dataclasses import replace
    from n2s.eda import xschem as X
    from n2s.pdk import lookup
    from scripts import run_open_pdk_review as R
    source=parse_top(R.SOURCE,R.TOP,top=R.TOP,profile='r3',title=False,registry=lookup)
    cfg=profile('r3');cfg=replace(cfg,representation=replace(cfg.representation,size_text=True))
    sch,_,_=generate(source,cfg=cfg,time_limit=1);R.annotate_geometry_units(sch)
    drawing=tmp_path/'saved.drawio';drawing.write_text(to_drawio(sch))
    report=H.verify_saved_drawing(source,drawing,source_deck=R.SOURCE,top=R.TOP,
        out_dir=tmp_path/'native',registry=lookup)
    assert report['drawing']['status']=='passed',report
    assert H.required_structural_checks_passed(report),report
    for lvs in (True,False):
        actual=X.renetlist(tmp_path/'native/bundle',lvs=lvs,registry=lookup)
        audit=H._audit_native_artifact(tmp_path/'native/bundle',actual,lvs=lvs)
        assert audit['count']==2
        assert all(i['actual_letter']=='X' and len(i['physical_pins'])==4 for i in audit['instances'])


@native
def test_actual_installed_ihp_literal_lvs_head_and_simulation_wrapper(tmp_path):
    from pathlib import Path
    from n2s.eda import xschem as X
    root=Path(os.environ.get('PDK_ROOT','/not-installed'))
    symbol=root/'ihp-sg13g2/libs.tech/xschem/sg13g2_pr/sg13_lv_nmos.sym'
    if not symbol.is_file():
        pytest.skip('actual installed IHP symbol required')
    bundle=tmp_path/'bundle';bundle.mkdir()
    saved=bundle/'actual.sch'
    saved.write_text('v {xschem version=3.4.4 file_version=1.2}\nG {}\nK {}\nV {}\nS {}\nE {}\n'
                     +'C {'+str(symbol)+'} 0 0 0 0 {name=unit}\n')
    (bundle/'xschemrc').write_text(X._rc_text('ihp-sg13g2'))
    for lvs in (True,False):
        actual=X.renetlist(bundle,lvs=lvs)
        (tmp_path/('actual_lvs.sp' if lvs else 'actual_simulation.sp')).write_text(actual.meta['xschem_netlist'])
        audit=H._audit_native_artifact(bundle,actual,lvs=lvs)
        assert audit['count']==1
        item=audit['instances'][0]
        assert item['actual_letter']==('M' if lvs else 'X')
        assert item['effective_format'].split()[0]==('M@name' if lvs else '@spiceprefix@name')
