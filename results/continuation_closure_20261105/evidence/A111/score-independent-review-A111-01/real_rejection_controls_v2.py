"""Small existing saved fixture only. Real reflections, no patched normalizer, no A105."""
from pathlib import Path
from copy import deepcopy
from dataclasses import replace
from types import SimpleNamespace as NS
import hashlib,json
from scripts.run_align_deepseek import load_item
from n2s.search import arrangement_context
from n2s.config import profile
from n2s.drawio import read_drawio,to_drawio
from n2s.pipeline import evaluate
from n2s.intent import rule_intent
from probe.m3.drawing import normalize,measure,centres
from probe.m3.designer_search import DesignerPool
from probe.m3.search import Evaluator
from probe.m3.unique_search import UniqueBudget

out=Path(__file__).resolve().parent/'real_rejection_controls_v2';out.mkdir(exist_ok=False)
fixture=Path('tests/round3/fixtures/readability/linear_equalizer_mirrored.drawio')
ctx=arrangement_context(load_item(fixture.with_name('linear_equalizer.sp')));cfg=replace(ctx.cfg,body_final=False)
results=[]
for kind in ['visibility','electrical']:
 s=read_drawio(fixture.read_text())
 if kind=='visibility':s.insts['dev_MN9'].attrs.update(n2s_label_dx='-4',n2s_label_dy='12')
 else:s.wires.pop(0)
 raw=to_drawio(s,cfg=profile('r3'));before=evaluate(ctx.c,s,via_drawio=False,cfg=profile('r3'))
 cs=centres(s);names=sorted(cs,key=lambda n:cs[n][0]);direction=NS(seeds=[names[-1]],sinks=[names[0]])
 p=DesignerPool(ctx,cfg,Evaluator(),'independent-control',UniqueBudget(target=1),rule_intent(ctx),direction,direction_frame='resolved_actual',execution_config=profile('r3'))
 p.conventions='r4';p.selection='review_wired'
 m=measure(ctx,s,raw,before['verified'],0,[],cfg)
 c=NS(idx=0,source='existing_saved_fixture_mutation',stage='arr',parent=None,labels=frozenset(),m=m,ev=NS(sch=s,text=raw,m=m))
 p.cands=[c];snapshot=deepcopy(s)
 v=p.accepted_view(c)
 expected='visibility_regression' if kind=='visibility' else 'electrical_verification_failed'
 assert not v.decision['applied'] and v.decision['reason']==expected,v.decision
 assert v.text==raw and c.ev.sch==snapshot
 if kind=='visibility':
  print('VIS DEBUG',before['verified'],before['visual_severe'],v.decision.get('electrical_verified'),v.metrics['verified'],v.sch.meta.get('production_verdict'))
 else:print('ELEC DEBUG',before['verified'],v.decision.get('electrical_verified'),v.metrics['verified'])
 assert p.dco(c)==p.cost_actual(v.sch,v.layout,v.metrics,c.source)
 (out/(kind+'.input.drawio')).write_text(raw)
 (out/(kind+'.accepted.drawio')).write_text(v.text)
 results.append({'case':kind,'fixture':str(fixture),'mutation':{'caption':{'device':'dev_MN9','dx':-4,'dy':12}} if kind=='visibility' else {'removed_wire_index':0},'raw_sha256':hashlib.sha256(raw.encode()).hexdigest(),'accepted_sha256':v.sha256,'raw_verified':before['verified'],'raw_severe':before['visual_severe'],'accepted_verified':v.metrics['verified'],'decision':v.decision,'raw_unchanged':s==snapshot,'DCO':v.dco,'key':p.key(c),'stats':p.direction_stats})
(out/'RESULTS.json').write_text(json.dumps({'cases':results,'actual_normalize':True,'actual_mirror_schematic':True,'patched_functions':[],'A105_reads_or_scores':0,'routing_or_search_calls':0},indent=2)+'\n')
print(json.dumps([{'case':r['case'],'reason':r['decision']['reason'],'raw_verified':r['raw_verified'],'accepted_verified':r['accepted_verified'],'before_severe':r['decision']['before']['visual_severe'],'after_severe':r['decision']['after']['visual_severe']} for r in results],indent=2))
