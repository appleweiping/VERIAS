"""Synthetic tests for the sole-derivative script; never reads the real parent."""
import importlib.util
from pathlib import Path
from copy import deepcopy
import pytest
from n2s.schematic import Schematic,Inst
from n2s.symbols import LIB
from n2s.drawio import to_drawio,read_drawio

spec=importlib.util.spec_from_file_location('a110_artifact',Path(__file__).with_name('derive_a110.py'))
M=importlib.util.module_from_spec(spec)
spec.loader.exec_module(M)


def fixture():
    s=Schematic('synthetic')
    for name,x in [('M8',100),('M10',200)]:
        s.add(Inst('dev_'+name,LIB['nmos4'],x,100,dev=name,
            label=name+'\nlr=120n nr=1\nwr=600n',
            attrs={'n2s_name':name,'n2s_kind':'nmos','n2s_p_lr':'120.0n',
                   'n2s_p_nr':'1','n2s_p_wr':'600n','n2s_src':'literal/source'}))
    return s


def test_only_original_newlines_and_offsets_change_with_placeholders_intact():
    before=fixture()
    raw=to_drawio(before,writer='object')
    before=read_drawio(raw,scene=True)
    after=deepcopy(before)
    for inst in after.insts.values():
        inst.label=inst.label.replace(' nr=1','\nnr=1')
        inst.attrs.update(n2s_label_dx='1.125',n2s_label_dy='-2.125')
    result=M.patch_original(raw,before,after)
    assert M.masked(result)==M.masked(raw)
    actual=read_drawio(result,scene=True)
    assert M.physical(actual)==M.physical(before)
    assert all(i.label==after.insts[k].label for k,i in actual.insts.items())
    assert '%n2s_name%' in result and 'lr=120n' in result and 'lr=120.0n' not in result


@pytest.mark.parametrize('change',['value','drop','reorder'])
def test_visible_token_mutations_cannot_be_saved(change):
    before=fixture()
    after=deepcopy(before)
    i=after.insts['dev_M8']
    if change=='value': i.label=i.label.replace('120n','121n')
    elif change=='drop': i.label=i.label.replace(' nr=1','')
    else: i.label='M8\nwr=600n\nlr=120n nr=1'
    with pytest.raises(AssertionError):
        M.patch_original(to_drawio(before,writer='object'),before,after)


def test_native_attribute_mutation_is_detected_by_physical_allowlist():
    before=fixture()
    after=deepcopy(before)
    after.insts['dev_M8'].attrs['n2s_p_nr']='2'
    assert M.physical(before)!=M.physical(after)
