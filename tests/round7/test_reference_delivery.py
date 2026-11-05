import json
from types import SimpleNamespace as NS

from n2s.layout_contracts import NoReferenceAdmissibleCandidate
from r4_run_designer import write_reference_failure
from test_reference_admission import pool_fixture


def test_structured_failure_retains_ledger_and_actual_diagnostic_text(monkeypatch,tmp_path):
    pool,state=pool_fixture(monkeypatch,'fixed')
    pool.propose(lambda:state,'one');pool.can_attempt()
    pool.reference_diagnostics[1]={'raw':'<actual_failed_fixture/>'}
    failure=NoReferenceAdmissibleCandidate(pool)
    write_reference_failure(failure,tmp_path)
    assert json.loads((tmp_path/'attempts.json').read_text())[0]['reason']=='fixed_template'
    report=json.loads((tmp_path/'generation_failure.json').read_text())
    assert report['stop_reason']=='attempt_limit' and report['n_attempts']==1
    assert (tmp_path/'attempt_1.raw.drawio').read_text()=='<actual_failed_fixture/>'
    assert not (tmp_path/'selected.drawio').exists()


def test_actual_persisted_mutation_fails_and_file_is_retained(monkeypatch,tmp_path):
    import hashlib
    from pathlib import Path
    from copy import deepcopy
    import xml.etree.ElementTree as ET
    from n2s.config import profile
    from n2s.drawio import to_drawio
    from n2s.layout_contracts import ReferenceCandidateRejected
    from n2s.saved_layout_observer import observe_saved_reference
    from probe.m3.designer_search import AcceptedView
    from r4_run_designer import persist_selection
    from test_saved_reference_observer import saved
    import pytest
    pool,_=pool_fixture(monkeypatch);sch=saved(pool.ctx)
    text=to_drawio(sch,cfg=profile('r3'));sha=hashlib.sha256(text.encode()).hexdigest()
    proof=observe_saved_reference(pool.ctx.reference_contract,text)
    metrics={'verified':True,'reference_layout':proof}
    view=AcceptedView(sch,text,None,metrics,{},sha,sha,dco={'DCO':1})
    candidate=NS(idx=0,source='fixture',stage='arr',parent=None,labels=frozenset(),m=metrics,
                 ev=NS(sch=sch,pl=None))
    pool.cands=[candidate]
    monkeypatch.setattr(pool,'accepted_view',lambda c:view)
    monkeypatch.setattr(pool,'metrics',lambda c:metrics)
    monkeypatch.setattr(pool,'dco',lambda c:{'DCO':1})
    row={'_pool':pool,'_normalized_sch':sch,'_sch':sch,'_final_sch':sch,
         'direction_frame':'resolved_actual','selection_artifact_sha256':sha,
         'final_artifact_sha256':sha,'raw_candidate_sha256':sha,
         'DCO_artifact_sha256':sha,'selected_idx':0,'dir_mirrored':False}
    original=Path.write_text
    def corrupt(path,data,*a,**kw):
        if path.name=='selected.drawio':
            root=ET.fromstring(data)
            obj=next(e for e in root.iter('object') if e.get('id')=='dev_M406')
            obj.find('mxCell/mxGeometry').set('x','99999')
            data=ET.tostring(root,encoding='unicode')
        return original(path,data,*a,**kw)
    monkeypatch.setattr(Path,'write_text',corrupt)
    with pytest.raises(ReferenceCandidateRejected,match='persisted_reference_failed'):
        persist_selection(row,tmp_path)
    assert (tmp_path/'selected.drawio').exists()
    assert json.loads((tmp_path/'reference_layout_saved.json').read_text())['status']=='failed'


def test_optional_mirror_keeps_independently_valid_parent(monkeypatch):
    from n2s.config import profile
    from n2s.drawio import to_drawio
    from n2s.saved_layout_observer import observe_saved_reference
    from probe.m3 import drawing
    from test_saved_reference_observer import saved
    pool,_=pool_fixture(monkeypatch);sch=saved(pool.ctx)
    before=to_drawio(sch,cfg=profile('r3'))
    assert observe_saved_reference(pool.ctx.reference_contract,before)['status']=='passed'
    # Isolate the additional layout conjunct; these tests do not claim that this
    # synthetic geometry-only drawing satisfies the electrical/annotation gates.
    monkeypatch.setattr(drawing,'verify',lambda ctx,s,*a,**kw:(True,to_drawio(s,cfg=profile('r3'))))
    monkeypatch.setattr(drawing,'_visibility_regressions',lambda *a:[])
    out,_,mirrored,ok=drawing.normalize(pool.ctx,sch,None,pool.cfg,force=True,execution_config=profile('r3'))
    assert out is sch and not mirrored and not ok
    assert sch.meta['direction_normalization_report']['reason']=='reference_postcondition_failed'
    assert to_drawio(sch,cfg=profile('r3'))==before


def test_presentation_mutation_fails_pipeline_despite_native_stub_pass(monkeypatch,tmp_path):
    """Exercise the actual orchestrator; search, renderer and native are stubs."""
    from copy import deepcopy
    import cairosvg
    from PIL import Image
    from n2s.config import profile
    from n2s.drawio import to_drawio
    from n2s.layout_contracts import bind_reference_source, derive_reference_contract, reference_intent
    from n2s.intent import Intent
    import n2s.align_inputs as inputs
    import n2s.junctions as junctions
    import n2s.reverify as rv
    import probe.m3.designer_search as designer
    import r4_run_designer as runner
    import r4_export_deliverables as exports
    import verify_align_ngspice as native
    import run_align_review as review
    from test_reference_contract import context, source
    from test_saved_reference_observer import electrically_bound_fixture

    ctx,cfg,it,_=context();_,source_text=source()
    src=tmp_path/'source.cir';src.write_text(source_text)
    meta={'id':'pure_pipeline','input_status':'parsed','normalized_path':str(src),'top':'independent_dual'}
    original=Intent(**json.loads(ctx.reference_contract.original_intent))
    binding=bind_reference_source(ctx.c,source_text,json.dumps(meta,sort_keys=True))
    contract=derive_reference_contract(ctx,original,binding,
                                      convention_origins=ctx.reference_contract.convention_origins)
    it,app=reference_intent(contract,original,ctx)
    ctx.reference_contract,ctx.reference_intent_binding,ctx.reference_search_intent=contract,app,it
    text=to_drawio(electrically_bound_fixture(ctx),cfg=profile('r3'))
    monkeypatch.setattr(inputs,'load_prepared',lambda meta:ctx.c)
    monkeypatch.setattr(runner,'build_arm',lambda *a,**kw:(ctx,cfg,it,{}))
    monkeypatch.setattr(designer,'run_designer_method',lambda *a,**kw:{'selected_artifact':{},'selected_idx':0})
    def persist(row,out):
        (out/'selected.drawio').write_text(text)
        (out/'selected_normalized.drawio').write_text(text)
        return row,[]
    monkeypatch.setattr(runner,'persist_selection',persist)
    monkeypatch.setattr(exports,'read_selected',lambda *a:(None,{'bound':True}))
    monkeypatch.setattr(rv,'reverify',lambda *a,**kw:NS(verified=True,issues=[]))
    def present(c,sch,path):
        changed=deepcopy(sch);changed.insts['dev_M406'].x=99999
        path.write_text(to_drawio(changed,cfg=profile('r3')))
        path.with_suffix('.svg').write_text('<svg/>')
        return {'presentation_ok':True,'after':{'visible_full':True},'node_names':{}}
    monkeypatch.setattr(junctions,'write_presentation',present)
    monkeypatch.setattr(cairosvg,'svg2png',lambda **kw:Image.new('RGB',(1,1)).save(kw['write_to']))
    native_calls=[]
    def native_pass(*a,**kw):
        native_calls.append(True)
        return {'simulation':{'status':'not_run'},'native':{'status':'passed'}}
    monkeypatch.setattr(native,'verify_saved_drawing',native_pass)
    monkeypatch.setattr(native,'required_structural_checks_passed',lambda result:True)
    result=review.generate_pair(meta,tmp_path/'out',target=1,max_attempts=1,max_seconds=1,
        direction_frame='resolved_actual',execution_config=profile('r3'),reference_layout_mode='external_core_left')
    assert result['reference_layout_selected']['status']=='passed',result
    assert result['reference_layout_final']['status']=='failed',result
    assert result['presentation']['status']=='passed' and native_calls==[True]
    assert result['generation']['status']=='failed' and result['pipeline_status']=='failed'
    assert (tmp_path/'out/pure_pipeline/schematic.drawio').exists()
