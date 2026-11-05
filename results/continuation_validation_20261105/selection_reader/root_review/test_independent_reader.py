"""Independent corruption controls; production only supplies the valid fixture."""
import json
import pytest

from test_actual_direction_score import case
from test_resolved_selection_reader import persisted
from scripts.r4_export_deliverables import read_selected


@pytest.mark.parametrize('container,key', [
    ('row','raw_candidate_sha256'), ('row','selection_artifact_sha256'),
    ('row','DCO_artifact_sha256'), ('row','final_artifact_sha256'),
    ('artifact','normalized_sha256'), ('artifact','DCO_artifact_sha256'),
    ('artifact','final_sha256'), ('candidate','sha256'),
    ('candidate','raw_sha256'), ('candidate','DCO_artifact_sha256'),
])
def test_each_promised_hash_is_independently_required(case,tmp_path,monkeypatch,container,key):
    c,row,records=persisted(case,tmp_path)
    target={'row':row,'artifact':row['selected_artifact'],'candidate':records[0]}[container]
    target.pop(key)
    (tmp_path/'candidates.json').write_text(json.dumps(records))
    monkeypatch.setattr('n2s.pipeline.evaluate',lambda *a,**k: pytest.fail('invalid hash reached evaluation'))
    with pytest.raises(ValueError,match='hash disagrees'):
        read_selected(tmp_path,row,c)


@pytest.mark.parametrize('file', ['cand_000.drawio','cand_000.accepted.drawio',
                                'selected_normalized.drawio','selected.drawio'])
def test_actual_bytes_must_match_the_record(case,tmp_path,monkeypatch,file):
    c,row,_=persisted(case,tmp_path)
    p=tmp_path/file
    p.write_bytes(p.read_bytes()+b'\n')
    monkeypatch.setattr('n2s.pipeline.evaluate',lambda *a,**k: pytest.fail('changed bytes reached evaluation'))
    with pytest.raises(ValueError,match='hash disagrees'):
        read_selected(tmp_path,row,c)


@pytest.mark.parametrize('mode,reason', [
    ('missing_row_frame','provenance'),('wrong_row_frame','provenance'),
    ('normalization_path','path disagrees'),('wrong_dco_frame','accepted-frame'),
    ('integer_norm_ok','accepted direction'),('integer_applied','accepted direction'),
    ('integer_mirrored','accepted direction'),('wrong_parent_hash','hash disagrees'),
    ('wrong_reflection_hash','reflection hash'),('false_request','not requested'),
])
def test_context_and_actual_direction_metadata(case,tmp_path,monkeypatch,mode,reason):
    c,row,records=persisted(case,tmp_path)
    direction=records[0]['accepted_direction']
    if mode=='missing_row_frame':row.pop('direction_frame')
    elif mode=='wrong_row_frame':row['direction_frame']='future_unknown'
    elif mode=='normalization_path':row['selected_artifact']['normalized_file']='../selected_normalized.drawio'
    elif mode=='wrong_dco_frame':records[0]['DCO_frame']='raw'
    elif mode=='integer_norm_ok':direction['norm_ok']=1
    elif mode=='integer_applied':direction['applied']=1
    elif mode=='integer_mirrored':direction['mirrored']=1
    elif mode=='wrong_parent_hash':direction['before_sha256']='0'*64
    elif mode=='wrong_reflection_hash':direction['after_sha256']='0'*64
    elif mode=='false_request':direction['requested']=False
    (tmp_path/'candidates.json').write_text(json.dumps(records))
    monkeypatch.setattr('n2s.pipeline.evaluate',lambda *a,**k: pytest.fail('invalid context reached evaluation'))
    with pytest.raises(ValueError,match=reason):
        read_selected(tmp_path,row,c)
