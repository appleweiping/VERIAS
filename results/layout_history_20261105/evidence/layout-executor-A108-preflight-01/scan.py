from pathlib import Path
from copy import deepcopy
from collections import Counter
import hashlib,json
from n2s.align_inputs import load_prepared,registry_for,source_parse_context
from n2s.design_hierarchy import parse_design
from n2s.hierarchy_render import _page_circuit
from r4_run_designer import build_arm
ROOT=Path('/workspace/Netlist2Schematic/results/align_review_20261104'); OUT=Path(__file__).parent
rows=[]
for pair in json.loads((ROOT/'CASE_INDEX.json').read_text())['pairs']:
    cid=pair['id']; source=ROOT/'cases'/cid/'source'
    row={'id':cid,'strict_input_status':pair['strict_input_status'],'admitted_drawing':bool(pair.get('generated'))}
    if not row['admitted_drawing']:
        row['status']='source_blocked_no_drawing'; rows.append(row); continue
    metapath=source/'supplemental_prepared_metadata.original.json'
    if not metapath.exists():metapath=source/'prepared_metadata.original.json'
    meta=json.loads(metapath.read_text()); meta['normalized_path']=str(source/'normalized.sp')
    row.update(metadata=str(metapath),preparation_profile=meta.get('preparation_profile','strict_original'),scope=meta['scope'],top=meta['top'])
    try:
        if '/pages/' in pair['generated']:
            design=parse_design((source/'normalized.sp').read_text(),cid,top=meta['top'],title=False,
                                registry=registry_for(meta),**source_parse_context(meta))
            views=[(path,_page_circuit(design.view(path,depth=0))) for path in design.instances]
            row['interpretation']='actual_source_hierarchy_pages'
        else:
            views=[((),load_prepared(meta))]; row['interpretation']='flat_saved_source_profile'
        outcomes=[]
        for path,c in views:
            before=deepcopy(c)
            oldctx,oldcfg,old,oldopts=build_arm({'id':cid,'circuit':c},single_ended_gain_stage=True)
            ctx,cfg,it,opts=build_arm({'id':cid,'circuit':c},single_ended_gain_stage=True,preserve_complete_gain_stage=True)
            assert ctx.h==oldctx.h and ctx.z==oldctx.z and it.to_json()==old.to_json() and cfg==oldcfg and opts==oldopts
            assert c==before
            outcomes.append({'path':list(path),'devices':len(c.devices),'interface_source':c.interface.source,
                             'ports':list(c.ports),'applied':ctx._r7_complete_gain_stage_report['applied'],
                             'decline_reason':ctx._r7_complete_gain_stage_report['decline_reason']})
        row.update(status='scanned',outcomes=outcomes,applied=any(x['applied']for x in outcomes),source_unchanged=True)
    except Exception as exc:row.update(status='scan_error',error=f'{type(exc).__name__}: {exc}')
    rows.append(row)
result={'routing_performed':False,'source_profiles_preserved':True,'counts':dict(Counter(x['status']for x in rows)),
        'applied':[x['id']for x in rows if x.get('applied')], 'rows':rows}
(OUT/'SCAN.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({k:v for k,v in result.items() if k!='rows'},indent=2))
print(json.dumps([r for r in rows if r['status']=='scan_error'],indent=2))
