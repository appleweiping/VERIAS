import concurrent.futures, hashlib, json, sys, time
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT/'src'),str(ROOT)]
from scripts.run_align_deepseek import DEV4,load_item
from n2s.search import run_arrangement
from n2s.selection_quality import filter_candidates
from probe.m3.unique_search import UniqueBudget
from n2s.render import to_svg
from n2s.drawio import read_drawio

def run(name):
    item=load_item(ROOT/'inputs'/f'{name}.sp')
    stem=ROOT/'margin_out'/name
    t=time.monotonic()
    try:
        row=run_arrangement(item,method='anchor_v3_twinE',artifact_stem=stem,
                            unique_budget=UniqueBudget(target=8,max_attempts=80,max_seconds=400),
                            selection_filter=filter_candidates)
        sch=read_drawio(stem.with_suffix('.display.drawio').read_text())
        stem.with_suffix('.svg').write_text(to_svg(sch))
        from n2s.pipeline import evaluate
        from n2s.config import profile
        cert=evaluate(item['circuit'],sch,via_drawio=False,cfg=profile('r3'))
        row.update(display_certificate=cert,seconds=time.monotonic()-t)
    except Exception as e:
        import traceback
        row={'id':name,'error':str(e),'trace':traceback.format_exc(),'seconds':time.monotonic()-t}
    stem.with_suffix('.json').write_text(json.dumps(row,indent=2,default=repr))
    print(name,{k:row.get(k) for k in ('verified','visible_full','visual_severe','visual_warnings','J','X','Lw','area','WL','B','seconds','error')},flush=True)
    return row

if __name__=='__main__':
    (ROOT/'margin_out').mkdir(exist_ok=True)
    with concurrent.futures.ProcessPoolExecutor(max_workers=2) as ex:
        rows=list(ex.map(run, DEV4))
    (ROOT/'margin_out'/'results.json').write_text(json.dumps(rows,indent=2,default=repr))
