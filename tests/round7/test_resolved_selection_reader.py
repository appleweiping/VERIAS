"""Actual persist_selection -> read_selected seam, using saved unit fixtures only."""
import copy
from dataclasses import replace
import hashlib
import json

import pytest

from test_actual_direction_score import case
from scripts.r4_run_designer import persist_selection
from scripts.r4_export_deliverables import read_selected
from n2s.drawio import read_drawio, to_drawio
from n2s.config import profile


def persisted(case, directory, *, mirrored=True, rejected=False):
    ctx,cfg,intent,pool,candidate=case
    if not mirrored:
        pool.cfg=replace(cfg,direction=False)
    view=pool.accepted_view(candidate)
    assert view.error is None and view.metrics['verified']
    assert view.decision['mirrored'] is mirrored
    if rejected:
        # Synthetic record of an unsuccessful request retaining a verified
        # identical parent; the reader must not equate requested with applied.
        assert not mirrored
        view.decision.update(requested=True,applied=False,mirrored=False,norm_ok=False,
                             reason='reference_postcondition_failed',before_sha256=view.raw_sha256)
    row={'cid':ctx.cid,'selected_idx':0,'direction_frame':'resolved_actual',
         'execution_config':{'profile':'r3','writer':'object','gate':'cert'},
         'dir_mirrored':view.decision['mirrored'],'dir_ok':view.decision['norm_ok'],
         'raw_candidate_sha256':view.raw_sha256,'selection_artifact_sha256':view.sha256,
         'DCO_artifact_sha256':view.sha256,'final_artifact_sha256':view.sha256,
         '_pool':pool,'_normalized_sch':view.sch,'_sch':view.sch,'_final_sch':view.sch}
    row,records=persist_selection(row,directory)
    return ctx.c,row,records


@pytest.mark.parametrize('mirrored,rejected',[(True,False),(False,False),(False,True)])
def test_actual_writer_reader_seam(case,tmp_path,mirrored,rejected):
    source,row,records=persisted(case,tmp_path,mirrored=mirrored,rejected=rejected)
    before={p.name:p.read_bytes() for p in tmp_path.iterdir() if p.is_file()}
    saved,receipt=read_selected(tmp_path,row,source)
    assert receipt['direction_frame']=='resolved_actual'
    assert receipt['accepted_sha256']==row['selection_artifact_sha256']
    assert receipt['final_sha256']==row['final_artifact_sha256']
    assert receipt['direction_mirrored'] is mirrored
    assert {p.name:p.read_bytes() for p in tmp_path.iterdir() if p.is_file()}==before


@pytest.mark.parametrize('change',[
    'unknown_key','missing_frame','wrong_frame','wrong_context','raw_hash','accepted_hash',
    'final_hash','missing_record','duplicate_record','accepted_path','unverified',
    'direction_record','missing_artifact','bool_index','missing_accepted_file'])
def test_independent_provenance_mismatches_are_rejected(case,tmp_path,change):
    source,row,records=persisted(case,tmp_path)
    if change=='unknown_key':row['selected_artifact']['unknown']='x'
    elif change=='missing_frame':row['selected_artifact'].pop('direction_frame')
    elif change=='wrong_frame':row['selected_artifact']['direction_frame']='legacy_anticipated'
    elif change=='wrong_context':row['execution_config']['profile']='r2'
    elif change=='raw_hash':row['raw_candidate_sha256']='0'*64
    elif change=='accepted_hash':row['DCO_artifact_sha256']='0'*64
    elif change=='final_hash':row['final_artifact_sha256']='0'*64
    elif change=='missing_record':records=[]
    elif change=='duplicate_record':records.append(copy.deepcopy(records[0]))
    elif change=='accepted_path':records[0]['accepted_file']='../other.drawio'
    elif change=='unverified':records[0]['accepted_metrics']['verified']=False
    elif change=='direction_record':records[0]['accepted_direction']['mirrored']=False
    elif change=='missing_artifact':row.pop('selected_artifact')
    elif change=='bool_index':row['selected_idx']=False
    elif change=='missing_accepted_file':(tmp_path/'cand_000.accepted.drawio').unlink()
    (tmp_path/'candidates.json').write_text(json.dumps(records))
    with pytest.raises((ValueError,OSError)):
        read_selected(tmp_path,row,source)


def test_consistently_rehashed_but_wrong_direction_still_fails_geometry(case,tmp_path):
    source,row,records=persisted(case,tmp_path,mirrored=False)
    row['dir_mirrored']=True;row['selected_artifact']['direction_mirrored']=True
    direction=records[0]['accepted_direction']
    direction.update(requested=True,mirrored=True,applied=True,norm_ok=True,after_sha256=row['selection_artifact_sha256'])
    (tmp_path/'candidates.json').write_text(json.dumps(records))
    with pytest.raises(ValueError,match='normalization snapshot differs'):
        read_selected(tmp_path,row,source)


def test_rehashed_final_geometry_change_is_not_an_authorized_body_transform(case,tmp_path):
    source,row,records=persisted(case,tmp_path,mirrored=False)
    path=tmp_path/'selected.drawio';sch=read_drawio(path.read_text())
    next(i for i in sch.insts.values() if i.role=='device').x+=10
    path.write_text(to_drawio(sch,cfg=profile('r3')))
    newhash=hashlib.sha256(path.read_bytes()).hexdigest()
    row['final_artifact_sha256']=newhash;row['selected_artifact']['final_sha256']=newhash
    with pytest.raises(ValueError,match='does not match'):
        read_selected(tmp_path,row,source)
