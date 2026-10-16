"""Read the one-job replay evidence; never calls a model or searches."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import xml.etree.ElementTree as ET

sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--original',type=Path,required=True)
    parser.add_argument('--replay-root',type=Path,required=True)
    args=parser.parse_args()
    original=args.original
    root=args.replay_root
    replay=root/'replay'
    out=root/'evidence'
    out.mkdir(exist_ok=True)
    read=lambda p:json.loads(p.read_text())
    manifest=read(replay/'manifest.json')
    requests={r['id']:r for r in read(replay/'requests.json')}
    accounting=read(replay/'api_accounting.json')
    plans=[]
    for entry in manifest['items']:
        path=replay/'plans'/(entry['id']+'.json')
        plan=read(path)
        plans.append({'id':entry['id'],'status':plan['status'],'request_sha256':plan['prompt_sha256'],
                      'request_matches_frozen':plan['prompt_sha256']==requests[entry['id']]['request_sha256'],
                      'reused_from':plan.get('reused_from'),
                      'fresh_attempts':plan.get('fresh_http_attempts_this_phase'),
                      'fresh_successes':plan.get('fresh_successes_this_phase')})
    stem='al_five_transistor_ota__anchor_v3__s0'
    artifacts=replay/'primary'/'artifacts'
    row=read(artifacts/(stem+'.row.json'))
    files={}
    for kind,suffix,cert_suffix in [('raw','.drawio','.raw.cert.json'),
                                  ('display','.display.drawio','.display.cert.json')]:
        path=artifacts/(stem+suffix)
        old=original/'primary'/'artifacts'/(stem+suffix)
        wrapper=read(artifacts/(stem+cert_suffix))
        cert=wrapper['certificate']
        files[kind]={'sha256':sha(path),'original_sha256':sha(old),'same_bytes_as_original':sha(path)==sha(old),
                     'certificate_matches_saved_sha':wrapper['sha256']==sha(path),
                     'verified':cert['verified'],'visible_full':cert['visible_full'],
                     'visual_severe':cert['visual_severe'],'visual_warnings':cert['visual_warnings']}
        old_xml,new_xml=ET.fromstring(old.read_text()),ET.fromstring(path.read_text())
        old_nodes,new_nodes=list(old_xml.iter()),list(new_xml.iter())
        changes=[]
        for left,right in zip(old_nodes,new_nodes):
            if left.tag!=right.tag:
                changes.append({'old_tag':left.tag,'new_tag':right.tag})
                continue
            for key in sorted(set(left.attrib)|set(right.attrib)):
                if left.get(key)!=right.get(key):
                    changes.append({'tag':left.tag,'id':left.get('id'),'attribute':key,
                                    'before':left.get(key),'after':right.get(key)})
            if (left.text or '').strip()!=(right.text or '').strip():
                changes.append({'tag':left.tag,'id':left.get('id'),'text_changed':True})
        geometry=lambda tree:[ET.tostring(e,encoding='unicode') for e in tree.iter('mxGeometry')]
        visible=lambda tree:[(e.tag,e.get('id'),e.get('label'),e.get('value'),e.get('style'))
                             for e in tree.iter() if e.tag in ('object','mxCell')]
        files[kind].update(xml_element_counts=[len(old_nodes),len(new_nodes)],
                           geometry_elements_equal=geometry(old_xml)==geometry(new_xml),
                           visible_labels_and_styles_equal=visible(old_xml)==visible(new_xml),
                           only_source_provenance_changed=len(old_nodes)==len(new_nodes) and all(
                               change.get('attribute')=='n2s_src' for change in changes),
                           xml_changes=changes)
        for candidate in (path,artifacts/(stem+cert_suffix)):
            shutil.copyfile(candidate,out/candidate.name)
    for suffix in ('.row.json','.candidates.json','.attempts.jsonl','.display.json','.display.svg'):
        path=artifacts/(stem+suffix)
        if path.exists():shutil.copyfile(path,out/path.name)
    for name in ('plans.log','job.log','exit_code.txt'):
        shutil.copyfile(root/name,out/name)
    changed=[path for path,digest in manifest['runtime_sources'].items()
             if sha(root/'runtime'/path)!=digest]
    ledgers={name:len((replay/name).read_text().splitlines()) if (replay/name).exists() else 0
             for name in ('api_attempts.jsonl','llm_ledger.jsonl')}
    summary={'scope':'Single saved-plan entry-point smoke; excluded from the formal comparison.',
             'frozen_implementation_commit':'825cbc25dd5df3b630c17757b33f57cf19bdf862',
             'runtime_archive_sha256':sha(original/'frozen_runtime.tar.gz'),
             'runtime_matches_manifest':not changed,'changed_runtime_files':changed,
             'manifest_sha256':sha(replay/'manifest.json'),
             'requests_sha256':sha(replay/'requests.json'),
             'plan_count':len(plans),'all_requests_match_frozen':all(p['request_matches_frozen'] for p in plans),
             'fresh_attempts':sum(r['fresh_attempts'] for r in accounting),
             'fresh_successes':sum(r['fresh_successes'] for r in accounting),'ledger_rows':ledgers,
             'credential_environment':'DEEPSEEK_API_KEY and OPENAI_API_KEY explicitly empty; no shell secret source.',
             'layout_workers':1,'cpsat_workers':2,
             'job':{k:row.get(k) for k in ('id','method','seed_block','group','expected_unique','n_unique',
                 'n_unique_drawings','budget_complete','budget_status','n_attempts','api_calls_during_search',
                 'wall','J','X','Lw','B','WL','area')},'actual_files':files}
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    (out/'plan_reuse_accounting.json').write_text(json.dumps(plans,indent=2)+'\n')
    (out/'runtime_source_manifest.json').write_text(json.dumps(manifest['runtime_sources'],indent=2)+'\n')
    (out/'evidence_sha256.json').write_text(json.dumps({p.name:sha(p) for p in sorted(out.iterdir())
                                                     if p.is_file() and p.name!='evidence_sha256.json'},indent=2)+'\n')
    print(json.dumps(summary,indent=2))
    assert len(plans)==12 and summary['all_requests_match_frozen'] and not changed
    assert summary['fresh_attempts']==summary['fresh_successes']==0 and not any(ledgers.values())
    assert all(p['fresh_attempts']==p['fresh_successes']==0 and p['reused_from'] for p in plans)
    assert row['n_unique']==row['n_unique_drawings']==row['expected_unique']==24 and row['budget_complete']
    assert row['api_calls_during_search']==0
    assert all(f['certificate_matches_saved_sha'] and f['verified'] and f['visible_full']
               and f['visual_severe']==0 and f['visual_warnings']==0 for f in files.values())


if __name__=='__main__':main()
