"""Independent final-source re-open of every planned ALIGN output file.

Does not call a model or search, and never replaces the frozen experiment table.
Missing jobs/files and failed checks remain in the planned denominator.
"""
from __future__ import annotations
import argparse,hashlib,json,sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT)]
from scripts.run_align_deepseek import load_item
from n2s.config import profile
from n2s.drawio import read_drawio
from n2s.junctions import junction_report
from n2s.pipeline import evaluate

sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--run',type=Path,required=True)
    ap.add_argument('--out',type=Path,required=True)
    a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    m=json.loads((a.run/'manifest.json').read_text())
    source_changes=[path for path,digest in m['runtime_sources'].items()
                    if not (ROOT/path).is_file() or sha(ROOT/path)!=digest]
    if source_changes:
        raise ValueError('Frozen engine changed: '+repr(source_changes))
    records=[]
    for e in m['items']:
        source=a.run/'inputs'/e['file']
        if sha(source)!=e['sha256']:raise ValueError('Input hash mismatch: '+e['id'])
        item=load_item(source)
        jobs=[('primary',method,seed) for method in m['methods'] for seed in m['seeds']]
        jobs += [('default','rule_default',0)]
        for group,method,seed in jobs:
            stem=f"{e['id']}__{method}__s{seed}"
            base=a.run/group/'artifacts'
            for display in (False,True):
                path=base/(stem+('.display.drawio' if display else '.drawio'))
                result={'id':e['id'],'method':method,'seed':seed,'group':group,
                        'file':str(path.relative_to(a.run)),'display':display,'exists':path.exists(),
                        'input_sha256':e['sha256'],'verified':False}
                if path.exists():
                    try:
                        xml=path.read_text();sch=read_drawio(xml,name=item['circuit'].name,scene=True)
                        cert=evaluate(item['circuit'],sch,via_drawio=False,cfg=profile('r3'))
                        result.update(sha256=sha(path),verified=cert['verified'],certificate=cert)
                        if display:
                            result['junctions']=junction_report(sch)
                            result['verified']=bool(result['verified'] and result['junctions']['all_branches_marked'])
                        report_path=a.out/(stem+('.display' if display else '.raw')+'.certificate.json')
                        report_path.write_text(json.dumps(result,indent=2),encoding='utf-8')
                    except Exception as exc:
                        result.update(error=repr(exc))
                records.append(result)
    summary={'manifest_sha256':sha(a.run/'manifest.json'),'auditor_sha256':sha(Path(__file__)),
             'engine_source_matches_freeze':True,'planned_files':len(records),
             'present':sum(r['exists'] for r in records),'verified':sum(r['verified'] for r in records),
             'visible_full':sum(r.get('certificate',{}).get('visible_full') is True for r in records),
             'severe_free':sum(r.get('certificate',{}).get('visual_severe')==0 for r in records),
             'failed':[r for r in records if not r['verified']],
             'records':[{k:v for k,v in r.items() if k not in ('certificate','junctions')} for r in records]}
    (a.out/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in summary.items() if k not in ('records','failed')}))
    if summary['verified']!=summary['planned_files']:raise SystemExit(1)


if __name__=='__main__':main()
