"""Replay the saved DEV counterexample and compatibility files, without search/API calls."""
import argparse
import hashlib
import json
from pathlib import Path

from n2s.config import profile
from n2s.display import scene_from_drawio, text_box
from n2s.drawio import read_drawio, to_drawio
from n2s.pipeline import evaluate
from n2s.render import to_svg, to_png
from n2s.search import arrangement_context
from probe.m3.drawing import mirror_schematic, normalize
from scripts.run_align_deepseek import load_item


def dump(path, value):
    path.write_text(json.dumps(value, indent=2, default=str) + '\n')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--compatibility-base',type=Path)
    args=parser.parse_args()
    out=args.out;out.mkdir(parents=True,exist_ok=True)
    fixture=Path('tests/round3/fixtures/readability')
    ctx=arrangement_context(load_item(fixture/'linear_equalizer.sp'),seed_block=100)
    old=(fixture/'linear_equalizer_mirrored.drawio').read_text()
    pre=mirror_schematic(read_drawio(old,scene=True))
    fixed,xml,mirrored,ok=normalize(ctx,pre,ctx.z.direction,ctx.cfg)
    assert mirrored and ok
    reports={}
    for name,text in [('old_failed',old),('selected_before_direction',to_drawio(pre)),('fixed',xml)]:
        (out/(name+'.drawio')).write_text(text)
        sch=read_drawio(text,scene=True)
        reports[name]=evaluate(ctx.c,sch,via_drawio=False,cfg=profile('r3'))
        dump(out/(name+'.cert.json'),reports[name])
        if name!='old_failed':
            (out/(name+'.svg')).write_text(to_svg(sch))
            (out/(name+'.png')).write_bytes(to_png(sch))
    dump(out/'direction_normalization.json',fixed.meta['direction_normalization_report'])
    boxes={}
    for name,text in [('old_failed',old),('fixed',xml)]:
        boxes[name]={t.id:text_box(t) for t in scene_from_drawio(text).texts
                     if t.id in ('dev_C4','dev_R3')}
    prior=read_drawio(old);current=read_drawio(xml)
    report={'search_runs':0,'api_calls':0,
            'certificates':{name:{k:r.get(k) for k in ('verified','visible_full','visual_severe',
                'visual_warnings','attr_preserved','attr_total','crossings','wirelength','bends')}
                for name,r in reports.items()},
            'wire_geometry_unchanged':[w.pts for w in prior.wires]==[w.pts for w in current.wires],
            'dots_unchanged':prior.dots==current.dots,
            'device_geometry_unchanged':{k:(i.bbox(),i.flipH,i.flipV) for k,i in prior.insts.items()}==
                {k:(i.bbox(),i.flipH,i.flipV) for k,i in current.insts.items()},'text_boxes':boxes}
    assert reports['old_failed']['verified'] and reports['old_failed']['visual_severe']==3
    assert reports['fixed']['verified'] and reports['fixed']['visible_full']
    assert report['wire_geometry_unchanged'] and report['dots_unchanged'] and report['device_geometry_unchanged']
    if args.compatibility_base:
        from n2s.design_hierarchy import parse_design
        from n2s.hierarchy_render import verify_hierarchy_drawio
        from n2s.eda.hierarchy_xschem import verify_native_hierarchy
        from n2s.reverify import reverify
        base=args.compatibility_base
        vco=base/'vco_flat_buses'
        design=parse_design((vco/'source.sp').read_text(),'vco_dtype_12_hierarchical')
        vr=verify_hierarchy_drawio(design,(vco/'hierarchy.drawio').read_text())
        dump(out/'vco_compatibility.json',vr)
        report['vco']={k:vr[k] for k in ('verified','composed_output_verified','visible_full')}
        report['vco']['pages']=len(vr['pages'])
        assert vr['verified'] and vr['visible_full'] and len(vr['pages'])==27
        native=base/'native_text_refine'
        design=parse_design((native/'source.sp').read_text(),'top',top='top',dialect='spice')
        nr={}
        for key in ('native','negative_resistor','negative_remove_port'):
            _,actual,nr[key]=verify_native_hierarchy(native/key/'top.sch',design)
            (out/(key+'_actual.sp')).write_text(actual)
            assert nr[key]['verified']==(key=='native')
        dump(out/'native_hierarchy_compatibility.json',nr)
        flat=base/'native_flat_final'
        fr=reverify(flat/'bundle'/'native_smoke.sch',source=flat/'source.sp')
        report['native_hierarchy']={k:v['verified'] for k,v in nr.items()}
        report['native_flat']={'verified':fr.verified,'issues':[i.code for i in fr.issues]}
        assert fr.verified
    sources={str(p).replace('\\','/'):hashlib.sha256(p.read_bytes()).hexdigest()
             for folder in ('src','probe') for p in sorted(Path(folder).rglob('*.py'))}
    dump(out/'source_manifest.json',sources)
    report['source_manifest_sha256']=hashlib.sha256((out/'source_manifest.json').read_bytes()).hexdigest()
    dump(out/'report.json',report)
    print(json.dumps(report,indent=2))


if __name__=='__main__':
    main()
