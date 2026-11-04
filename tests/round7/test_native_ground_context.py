"""Canonical nonzero GND survives actual saved native export and simulation."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil

import pytest

from n2s import simcheck
from n2s.config import profile
from n2s.drawio import to_drawio
from n2s.eda import names as N, xschem as X
from n2s.eda.spice_out import write_spice, read_spice
from n2s.netlist import Circuit, Device, parse_top
from n2s.pipeline import generate
from scripts import verify_align_ngspice as H

native = pytest.mark.skipif(not (os.environ.get('N2S_XSCHEM') or shutil.which('xschem')),
                            reason='actual xschem required')
numeric = pytest.mark.skipif(not (os.environ.get('N2S_NGSPICE') or shutil.which('ngspice')),
                             reason='actual ngspice required')


def fixture(name='GND', formal=False, aliases=False):
    ports = 'p ' + name if formal else 'p'
    body = f'R1 p {name} 1k\nR2 {name} 0 1k'
    deck = f'* explicit ground context\n.subckt separate {ports}\n{body}\n.ends separate\n.end\n'
    context = {'dialect': 'spice', 'ground_aliases': aliases}
    source = parse_top(deck, 'separate', top='separate', profile='r3', **context)
    bench = H.Testbench(label='Explicit distinct-node resistor OP',
        body=('V1 p 0 1\nVG q 0 .25\nXdut p q {dut}' if formal else 'V1 p 0 1\nXdut p {dut}'),
        models='* Passive resistors; no semiconductor model or surrogate', analyses=('op',))
    return deck, source, context, bench


@pytest.mark.parametrize('name', ('GND', 'gnd'))
@pytest.mark.parametrize('fmt', ('spice', 'ngspice', 'xschem'))
def test_nonzero_gnd_has_reversible_collision_checked_spelling(name, fmt):
    _, c, _, _ = fixture(name)
    nm = N.build_map(c, fmt)
    assert nm.net[name] == '__n2s_node_gnd'
    assert nm.net['0'] == '0'
    assert nm.inverse()[1]['__n2s_node_gnd'] == name
    assert N.emit_name(name, 'spectre') == name
    assert N.emit_name(name, 'drawio') == name


@pytest.mark.parametrize('other', ('__n2s_node_gnd', '__N2S_NODE_GND', 'gnd'))
def test_reserved_spelling_or_case_collision_fails_closed(other):
    c = Circuit(name='collision', devices=[Device('R1', 'res', {'p': 'GND', 'n': other})])
    for fmt in ('spice', 'ngspice', 'xschem'):
        with pytest.raises(ValueError, match='net name collision'):
            N.build_map(c, fmt)


def test_spice_write_map_roundtrip_and_explicit_default_alias():
    _, c, _, _ = fixture()
    emitted = write_spice(c, dialect='spice')
    assert '*n2s:map net __n2s_node_gnd GND' in emitted
    assert 'R1 p __n2s_node_gnd 1k' in emitted
    read = read_spice(emitted, profile='r3', ground_aliases=False)
    assert [(d.name, d.pins) for d in read.devices] == [(d.name, d.pins) for d in c.devices]
    _, aliased, _, _ = fixture(aliases=True)
    assert all('GND' not in d.pins.values() for d in aliased.devices)
    assert N.build_map(aliased, 'xschem').net['0'] == '0'
    assert '__n2s_node_gnd' not in write_spice(aliased, dialect='spice')


def test_actual_reader_uses_explicit_canonical_context_without_incidence_backfill():
    text = '.subckt cell p GND\nR1 p GND 1k\nR2 p 0 2k\n.ends\n.end\n'
    actual = X.parse_xschem_netlist(text, ground_aliases=False)
    assert actual.devices[0].pins['n'] == 'GND'
    assert actual.devices[1].pins['n'] == '0'
    assert actual.meta['renetlist']['by_incidence'] == 0
    legacy = X.parse_xschem_netlist(text)
    assert legacy.devices[0].pins['n'] == '0'


@native
@numeric
@pytest.mark.parametrize('name', ('GND', 'gnd'))
@pytest.mark.parametrize('formal', (False, True))
def test_actual_saved_lvs_simulation_and_all_op_vectors_keep_nonzero_gnd(tmp_path, name, formal):
    deck, source, context, bench = fixture(name, formal)
    sch, _, _ = generate(source, cfg=profile('r3'), time_limit=1)
    drawing = tmp_path/'saved.drawio'; drawing.write_text(to_drawio(sch))
    report = H.verify_saved_drawing(source, drawing, source_deck=deck, top='separate',
        out_dir=tmp_path/'native', testbench=bench, source_context=context)
    assert report['drawing']['status'] == 'passed', report
    assert H.required_structural_checks_passed(report), report
    assert report['simulation']['status'] == 'passed', report
    assert report['simulation']['comparison']['compared'] >= 3
    assert report['simulation']['comparison']['comparison_scope'] == 'all_actual_raw_vectors_after_recorded_net_rename'
    assert (tmp_path/'native/source_dut.sp').read_text() == deck  # original DUT cards unchanged
    for lvs in (True, False):
        actual = X.renetlist(tmp_path/'native/bundle', lvs=lvs)
        assert H.compare_pin_fidelity(source, actual)['status'] == 'passed'
        assert '__n2s_node_gnd' in actual.meta['xschem_netlist']
        assert any(name in d.pins.values() for d in actual.devices)
        assert any('0' in d.pins.values() for d in actual.devices)
    side = next((tmp_path/'native/bundle').glob('*.n2s.json'))
    assert json.loads(side.read_text())['name_map']['net'][name] == '__n2s_node_gnd'
    for side in ('source', 'other'):
        p = tmp_path/'native/ngspice'/side
        receipt = json.loads((p/'process.json').read_text())
        assert receipt['ground_aliases'] is False and receipt['private_home']
        assert (p/'.spiceinit').read_text() == 'set no_auto_gnd\n'
        assert receipt['spiceinit_sha256'] == hashlib.sha256((p/'.spiceinit').read_bytes()).hexdigest()
    plots = simcheck.parse_raw_ascii((tmp_path/'native/ngspice/source/op.raw').read_text())
    vars_ = [v.lower() for v in plots[0]['vars']]
    expected = 'q' if formal else 'v(xdut.gnd)'
    vector = next(i for i,v in enumerate(vars_) if v in (expected, f'v({expected})'))
    assert plots[0]['points'][0][vector] == pytest.approx(.25 if formal else .5)


@native
@numeric
def test_default_spice_alias_zero_path_keeps_default_numeric_semantics(tmp_path):
    deck, source, _, bench = fixture(aliases=True)
    sch, _, _ = generate(source, cfg=profile('r3'), time_limit=1)
    drawing=tmp_path/'saved.drawio'; drawing.write_text(to_drawio(sch))
    report=H.verify_saved_drawing(source,drawing,source_deck=deck,top='separate',
        out_dir=tmp_path/'native',testbench=bench)
    assert H.required_structural_checks_passed(report), report
    assert report['simulation']['status']=='passed', report
    assert '__n2s_node_gnd' not in (tmp_path/'native/xschem_actual.sp').read_text()
    for side in ('source','other'):
        receipt=json.loads((tmp_path/'native/ngspice'/side/'process.json').read_text())
        assert receipt['ground_aliases'] is True and receipt['spiceinit']==''


@numeric
def test_shorted_vsource_exit_zero_is_rejected_and_explicit_context_is_finite(tmp_path):
    deck='* literal GND\nV1 p 0 1\nVG GND 0 .25\nR1 p GND 1k\nR2 p 0 2k\n.end\n'
    bad=simcheck.sim_agree(deck,deck,models='* resistors only',analyses=('op',),evidence_dir=tmp_path/'bad')
    assert not bad['agree'] and bad['compared']==0
    assert any('shorted' in e.lower() for e in bad['errors'])
    assert json.loads((tmp_path/'bad/source/process.json').read_text())['returncode']==0
    good=simcheck.sim_agree(deck,deck,models='* resistors only',analyses=('op',),
        evidence_dir=tmp_path/'good',ground_aliases=False)
    assert good['agree'] and good['compared']==4,good


@native
@numeric
def test_nonzero_source_is_not_silently_given_a_numeric_noalias_context(tmp_path):
    deck,source,_,bench=fixture()
    sch,_,_=generate(source,cfg=profile('r3'),time_limit=1)
    drawing=tmp_path/'saved.drawio';drawing.write_text(to_drawio(sch))
    report=H.verify_saved_drawing(source,drawing,source_deck=deck,top='separate',
        out_dir=tmp_path/'native',testbench=bench)
    assert H.required_structural_checks_passed(report),report
    assert report['simulation']['status']=='failed',report
    assert not report['simulation']['comparison']['agree']
    assert json.loads((tmp_path/'native/ngspice/source/process.json').read_text())['spiceinit']==''


@numeric
def test_actual_ngspice_accepts_reversible_spice_export_of_canonical_gnd(tmp_path):
    from n2s.netlist import parse_netlist
    deck='* source-authorized nonzero GND\nV1 p 0 1\nR1 p GND 1k\nR2 GND 0 1k\n.end\n'
    c=parse_netlist(deck,profile='r3',ground_aliases=False)
    emitted=write_spice(c,dialect='spice')
    assert 'R1 p __n2s_node_gnd 1k' in emitted
    result=simcheck.sim_agree(deck,emitted,models='* resistors only',analyses=('op',),
        rename={'__n2s_node_gnd':'gnd'},ground_aliases=False,evidence_dir=tmp_path/'compare')
    assert result['agree'] and result['compared']==3,result


@pytest.mark.parametrize('raw', ('.ic V(GND)=.5', '.save V(GND)', '.save GND', '.nodeset V(GND)=.5'))
def test_reserved_node_opaque_directive_is_explicitly_unsupported(raw):
    _,c,_,_=fixture()
    c.directives=[raw]
    for fmt in ('spice','xschem'):
        with pytest.raises(ValueError,match='unsupported reserved GND reference'):
            N.build_map(c,fmt)


@pytest.mark.parametrize('field', ('expr','params_raw','params'))
def test_reserved_node_opaque_behavioral_reference_is_explicitly_unsupported(field):
    _,c,_,_=fixture()
    if field=='expr':
        c.devices[0].expr='V(GND)'
    elif field=='params_raw':
        c.devices[0].params_raw={'value':'{V(GND)}'}
    else:
        c.params={'offset':'{V(GND)}'}
    with pytest.raises(ValueError,match='unsupported reserved GND reference'):
        write_spice(c,dialect='spice')


def test_explicit_name_map_cannot_bypass_reserved_reference_rejection():
    _,c,_,_=fixture()
    nm=N.build_map(c,'spice')
    c.directives=['.save V(GND)']
    with pytest.raises(ValueError,match='unsupported reserved GND reference'):
        write_spice(c,dialect='spice',name_map=nm)


@numeric
def test_retained_child_formal_and_body_share_the_local_ground_map(tmp_path):
    from n2s.netlist import parse_netlist
    deck=('* retained child formal GND\n.subckt child p GND\nR1 p GND 1k\nR2 GND 0 1k\n'
          '.ends child\nX1 p q child\nV1 p 0 1\nV2 q 0 .25\n.end\n')
    c=parse_netlist(deck,profile='r3',ground_aliases=False)
    emitted=write_spice(c,dialect='spice')
    assert '.subckt child p __n2s_node_gnd' in emitted
    assert 'R1 p __n2s_node_gnd 1k' in emitted
    result=simcheck.sim_agree(deck,emitted,models='* resistors only',analyses=('op',),
                             ground_aliases=False,evidence_dir=tmp_path/'compare')
    assert result['agree'] and result['compared']==4,result


def test_retained_child_reserved_prefix_collision_is_rejected():
    from n2s.netlist import parse_netlist
    deck=('* local collision\n.subckt child p GND __n2s_node_gnd\nR1 p GND 1k\n'
          'R2 p __n2s_node_gnd 2k\n.ends child\nX1 a b c child\n.end\n')
    c=parse_netlist(deck,profile='r3',ground_aliases=False)
    with pytest.raises(ValueError,match='net name collision'):
        write_spice(c,dialect='spice')


@native
@numeric
def test_authorized_source_context_metadata_is_consumed_and_bound(tmp_path):
    deck,source,context,bench=fixture()
    source.meta['source_parse_context']=context
    source.meta['source_parse_policy']={'policy_version':'fixture_operator_context','parser_kwargs':context}
    source.meta['source_parse_policy_sha256']='operator_fixture_identity'
    sch,_,_=generate(source,cfg=profile('r3'),time_limit=1)
    drawing=tmp_path/'saved.drawio';drawing.write_text(to_drawio(sch))
    report=H.verify_saved_drawing(source,drawing,source_deck=deck,top='separate',
                                 out_dir=tmp_path/'native',testbench=bench)
    assert report['simulation']['status']=='passed',report
    assert report['source']['parser_context']==context
    assert report['source']['source_parse_policy_sha256']=='operator_fixture_identity'
    assert report['source']['parser_context_sha256']==hashlib.sha256(
        json.dumps(context,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    with pytest.raises(ValueError,match='differs from the source-authorized'):
        H.verify_native_bundle(source,tmp_path/'native/bundle',source_deck=deck,top='separate',
            out_dir=tmp_path/'conflicting',testbench=bench,source_context={'dialect':'spice','ground_aliases':True})


@native
@numeric
def test_actual_native_ground_short_cannot_be_repaired_from_source_sidecar(tmp_path):
    deck,source,context,bench=fixture()
    sch,_,_=generate(source,cfg=profile('r3'),time_limit=1)
    drawing=tmp_path/'saved.drawio';drawing.write_text(to_drawio(sch))
    positive=H.verify_saved_drawing(source,drawing,source_deck=deck,top='separate',
        out_dir=tmp_path/'positive',testbench=bench,source_context=context)
    assert positive['simulation']['status']=='passed',positive
    bundle=tmp_path/'positive/bundle'
    saved=next(bundle.glob('*.sch'));raw=saved.read_text()
    assert 'lab=__n2s_node_gnd' in raw
    saved.write_text(raw.replace('lab=__n2s_node_gnd','lab=0'))
    negative=H.verify_native_bundle(source,bundle,source_deck=deck,top='separate',
        out_dir=tmp_path/'negative',testbench=bench,source_context=context)
    assert negative['pin_fidelity']['status']=='failed',negative
    assert not H.required_structural_checks_passed(negative)
    assert negative['simulation']['status']!='passed'


HIERARCHICAL_GND = {
    'formal': '.subckt child p GND\nR1 p GND 1k\nR2 GND 0 1k\n.ends child\n'
              'X1 a b child\nV1 a 0 1\nV2 b 0 .25\n',
    'internal': '.subckt child p q\nR1 p GND 1k\nR2 GND q 2k\n.ends child\n'
                'X1 a 0 child\nV1 a 0 1\n',
    'nested': '.subckt leaf p GND\nR1 p GND 1k\nR2 GND 0 1k\n.ends leaf\n'
              '.subckt middle p GND\nXleaf p GND leaf\n.ends middle\n'
              'X1 a b middle\nV1 a 0 1\nV2 b 0 .25\n',
    'multiple': '.subckt one p GND\nR1 p GND 1k\n.ends one\n'
                '.subckt two p GND\nR2 p GND 2k\n.ends two\n'
                'X1 a 0 one\nX2 a 0 two\nV1 a 0 1\n',
    'unused': '.subckt child p GND\nR1 p 0 1k\n.ends child\n'
              'X1 a b child\nV1 a 0 1\nV2 b 0 .25\n',
}


def hierarchy_names(c):
    def names(cell):
        return (list(cell.ports), [(d.name, dict(d.pins)) for d in cell.devices])
    return {'root': names(c), **{k:names(v) for k,v in c.subckts.items()}}


@numeric
@pytest.mark.parametrize('case', HIERARCHICAL_GND)
def test_retained_reserved_ground_map_restores_all_definition_names_and_actual_op(tmp_path, case):
    from n2s.netlist import parse_netlist
    from n2s.eda.spice_out import write_spice_map
    deck='* retained reserved ground\n'+HIERARCHICAL_GND[case]+'.end\n'
    source=parse_netlist(deck,profile='r3',ground_aliases=False)
    assert 'GND' not in source.nets()  # the changed spelling exists only in a child scope
    custom=N.NameMap('spice')
    emitted,nm=write_spice_map(source,dialect='spice',name_map=custom)
    assert nm.net['GND']=='__n2s_node_gnd'
    assert custom.net=={}  # caller's map is not mutated
    assert '*n2s:map net __n2s_node_gnd GND' in emitted
    restored=read_spice(emitted,profile='r3',ground_aliases=False)
    assert hierarchy_names(restored)==hierarchy_names(source)
    result=simcheck.sim_agree(deck,emitted,models='* passive hierarchy only',analyses=('op',),
        rename={'x1.__n2s_node_gnd':'x1.gnd'},ground_aliases=False,evidence_dir=tmp_path/'compare')
    assert result['agree'] and result['compared']>0,result


@pytest.mark.parametrize('prefix', ('__n2s_node_gnd','__N2S_NODE_GND'))
@pytest.mark.parametrize('scope', ('root','other_child','unused_formal'))
def test_shared_reserved_ground_map_rejects_literal_prefix_in_any_scope(prefix, scope):
    from n2s.netlist import parse_netlist
    body=HIERARCHICAL_GND['formal']
    if scope=='root':
        body+=f'Rprefix {prefix} 0 9k\n'
    elif scope=='other_child':
        body+=f'.subckt other p\nRprefix p {prefix} 9k\n.ends other\nXother a other\n'
    else:
        body+=f'.subckt other p {prefix}\nRprefix p 0 9k\n.ends other\nXother a b other\n'
    source=parse_netlist('* cross-scope literal collision\n'+body+'.end\n',profile='r3',ground_aliases=False)
    before=hierarchy_names(source)
    with pytest.raises(ValueError,match='collision across source scopes'):
        write_spice(source,dialect='spice')
    assert hierarchy_names(source)==before


def test_shared_reserved_ground_map_rejects_ambiguous_original_case_across_cells():
    from n2s.netlist import parse_netlist
    deck=('* distinct source spelling\n.subckt upper p GND\nR1 p GND 1k\n.ends upper\n'
          '.subckt lower p gnd\nR2 p gnd 2k\n.ends lower\nX1 a b upper\nX2 a b lower\n.end\n')
    source=parse_netlist(deck,profile='r3',ground_aliases=False)
    with pytest.raises(ValueError,match='ambiguous across source scopes'):
        write_spice(source,dialect='spice')


def test_shared_reserved_map_cannot_reinterpret_a_root_behavioral_prefix_reference():
    from n2s.netlist import parse_netlist
    deck=('* root typed node reference\n'+HIERARCHICAL_GND['formal']+
          'Rprefix __n2s_node_gnd 0 9k\nB1 out 0 V=V(__n2s_node_gnd)\n.end\n')
    source=parse_netlist(deck,profile='r3',ground_aliases=False)
    assert source.devices[-1].refs['v_nodes']==['__n2s_node_gnd']
    with pytest.raises(ValueError,match='collision across source scopes'):
        write_spice(source,dialect='spice')


@native
def test_actual_unused_ground_formal_is_restored_only_when_present_in_native_header(tmp_path):
    deck='* unused formal\n.subckt unused p GND\nR1 p 0 1k\n.ends unused\n.end\n'
    source=parse_top(deck,'unused',top='unused',profile='r3',ground_aliases=False)
    sch,_,_=generate(source,cfg=profile('r3'),time_limit=1)
    drawing=tmp_path/'saved.drawio';drawing.write_text(to_drawio(sch))
    positive=H.verify_saved_drawing(source,drawing,source_deck=deck,top='unused',out_dir=tmp_path/'positive')
    assert positive['drawing']['status']=='passed',positive
    assert H.required_structural_checks_passed(positive),positive
    bundle=tmp_path/'positive/bundle'
    for lvs in (True,False):
        actual=X.renetlist(bundle,lvs=lvs)
        assert [p.name for p in actual.interface.ports]==['p','GND']
        assert actual.meta['net_rename']['__n2s_node_gnd']=='GND'
        raw=actual.meta['xschem_netlist']
        (tmp_path/('actual_unused_lvs.sp' if lvs else 'actual_unused_sim.sp')).write_text(raw)
        assert '__n2s_node_gnd' in raw
    saved=next(bundle.glob('*.sch'))
    lines=saved.read_text().splitlines(keepends=True)
    removed=[s for s in lines if s.startswith('C {devices/iopin.sym}') and 'lab=__n2s_node_gnd' in s]
    assert len(removed)==1
    saved.write_text(''.join(s for s in lines if s not in removed))
    negative=H.verify_native_bundle(source,bundle,source_deck=deck,top='unused',out_dir=tmp_path/'negative')
    assert negative['ports']['status']=='failed',negative
    assert negative['ports']['actual']==['p']
    assert not H.required_structural_checks_passed(negative)


@native
@pytest.mark.parametrize('visible', ('gnd','GND'))
def test_native_writer_uses_recorded_authorized_alias_for_observed_labels(tmp_path,visible):
    from n2s.extract import extract
    from n2s.realize import _netlabel_symbol
    from n2s.schematic import Inst
    deck='* parsed SPICE alias\n.subckt alias p out\nR1 p out 1k\nR2 out gnd 2k\n.ends alias\n.end\n'
    source=parse_top(deck,'alias',top='alias',profile='r3',dialect='ngspice')
    sch,_,_=generate(source,cfg=profile('r3'),time_limit=1)
    ground=next(i for i in sch.insts.values() if i.role=='gnd');point=ground.pin_xy('t')
    sym=_netlabel_symbol(visible)
    sch.insts[ground.id]=Inst(ground.id,sym,point[0],point[1]-sym.h,
                             role='netlabel',net=visible,label=visible)
    # No wire hint is changed: the observed label alone must use the explicit
    # source-established alias, and its actual spelling must appear in the trace.
    drawing=tmp_path/'saved.drawio';drawing.write_text(to_drawio(sch))
    from n2s.drawio import read_drawio
    observed=read_drawio(drawing.read_text())
    actual,_=extract(observed,naming='r3',ir='canon',net_aliases=source.interface.aliases,
                     net_alias_dialect=source.dialect)
    assert actual.meta['net_alias_context']=={'aliases':{'gnd':'0'},'dialect':'ngspice'}
    X.write_bundle(observed,actual,tmp_path/'bundle')
    side=json.loads(next((tmp_path/'bundle').glob('*.n2s.json')).read_text())
    assert side['observed_net_aliases'][visible]=='0'
    assert side['emission_net_alias_context']==actual.meta['net_alias_context']
    assert 'gnd' not in side['name_map']['net'] and 'GND' not in side['name_map']['net']
    for lvs in (True,False):
        native=X.renetlist(tmp_path/'bundle',lvs=lvs)
        assert native.meta['parser_context']=={'ground_aliases':False}
        assert H.compare_pin_fidelity(source,native)['status']=='passed'
        assert '__n2s_node_gnd' not in native.meta['xschem_netlist']


@native
def test_native_alias_emission_does_not_rename_model_or_parameter_identifiers(tmp_path):
    deck=('* identifiers are not net aliases\n.subckt identifiers drain gate\n'
          'M1 drain gate 0 gnd gnd w=2u l=1u\n.ends identifiers\n'
          '.model gnd nmos\n.param gnd=3\n.end\n')
    source=parse_top(deck,'identifiers',top='identifiers',profile='r3',dialect='ngspice')
    sch,_,_=generate(source,cfg=profile('r3'),time_limit=1)
    drawing=tmp_path/'saved.drawio';drawing.write_text(to_drawio(sch))
    report=H.verify_saved_drawing(source,drawing,source_deck=deck,top='identifiers',out_dir=tmp_path/'native')
    assert report['drawing']['status']=='passed',report
    assert H.required_structural_checks_passed(report),report
    actual=X.renetlist(tmp_path/'native/bundle',lvs=True)
    assert str(getattr(actual.devices[0].model,'text',actual.devices[0].model))=='gnd'
    assert 'gnd' in actual.params and 'gnd' in actual.models
