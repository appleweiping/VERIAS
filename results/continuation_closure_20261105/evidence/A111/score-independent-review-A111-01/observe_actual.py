"""Literal geometry observer: no normalization, scorer, evaluator, router or generator."""
from pathlib import Path
import json,hashlib,math
from n2s.drawio import read_drawio
from n2s.align_inputs import load_prepared

base=Path('/workspace/n2s-cloud/continuation');root=base/'score-A111-actual-01';archive=base/'layout-A105-pilot-01/output/cdb_lfa_comparator_not_clocked';out=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
results=json.loads((root/'RESULTS.json').read_text());prior=json.loads((archive/'search.json').read_text());intent=prior['intent']
meta=json.loads((archive/'record.json').read_text())['source_preparation'];source=load_prepared(meta)
source_nets={}
for d in source.devices:
 for net in d.pins.values():source_nets.setdefault(net.lower(),set()).add(d.name.lower())
def close(a,b):return len(a)==len(b) and all(abs(x-y)<1e-6 for x,y in zip(a,b))
observed=[]
for r in results['results']:
 idx=r['idx'];rawpath=archive/f'cand_{idx:03d}.drawio';path=root/f'{idx:03d}.accepted.drawio';raw=read_drawio(rawpath.read_text(),scene=True);s=read_drawio(path.read_text(),scene=True)
 assert sha(rawpath)==r['archived_raw_sha256']==r['serialized_raw_sha256']
 assert sha(path)==r['accepted_sha256']
 assert set(raw.insts)==set(s.insts)
 names={i.dev.lower():i for i in s.insts.values() if i.role=='device'}
 centers={n:(i.x+i.sym.w/2,i.y+i.sym.h/2) for n,i in names.items()}
 pp=list(centers.values());nn=sorted(min(math.dist(p,q) for j,q in enumerate(pp) if i!=j) or 1 for i,p in enumerate(pp));pitch=nn[len(nn)//2]
 tol=max(5,.15*pitch);eps=.1*pitch
 groups={g['id']:[centers[n.lower()] for n in g['devices']] for g in intent['groups']}
 means={g:(sum(p[0] for p in pts)/len(pts),sum(p[1] for p in pts)/len(pts)) for g,pts in groups.items()}
 misses=[]
 for a,rel,b in intent['relations']:
  A,B=means[a],means[b]
  okay={'left_of':A[0]<B[0]-tol,'right_of':A[0]>B[0]+tol,'above':A[1]<B[1]-tol,'below':A[1]>B[1]+tol}[rel]
  if not okay:misses.append([a,rel,b])
 ports={}
 for i in s.insts.values():
  if i.role=='port':ports.setdefault(i.net or i.label,[]).append(i.pin_xy('t'))
 sides={};margins={}
 for net,anchors in ports.items():
  ds=[centers[d] for d in source_nets.get(net.lower(),set()) if d in centers];tags=[]
  for x,y in anchors:
   if x<min(p[0] for p in ds)-eps:tag='left'
   elif x>max(p[0] for p in ds)+eps:tag='right'
   elif y<min(p[1] for p in ds)-eps:tag='top'
   elif y>max(p[1] for p in ds)+eps:tag='bottom'
   else:tag='interior'
   tags.append(tag)
  sides[net]=sorted(set(tags));margins[net]={'anchors':anchors,'incident_device_x':[p[0] for p in ds]}
 violations=[{'net':n,'want':side,'drawn':sides[n]} for n,side in intent['port_sides'].items() if n in sides and side not in sides[n]]
 assert misses==r['accepted_DCO']['details']['relation_violations'],(idx,misses)
 assert violations==r['accepted_DCO']['details']['side_violations'],(idx,violations)
 assert len(misses)==r['accepted_DCO']['rel_miss'] and len(violations)==r['accepted_DCO']['side_miss']
 changes=[]
 if r['normalization']['applied']:
  xs=[x for i in raw.insts.values() for x in [i.x,i.x+i.sym.w]]+[p[0] for w in raw.wires for p in w.pts]+[p[0] for p in raw.dots.values()]
  axis=min(xs)+max(xs);axis-=axis%10
  for iid,i in raw.insts.items():
   j=s.insts[iid]
   assert close((j.x,j.y,j.sym.w,j.sym.h),(axis-i.x-i.sym.w,i.y,i.sym.w,i.sym.h)),(idx,iid,'body')
   assert i.label==j.label and i.attrs==j.attrs,(idx,iid,'attrs')
   for pin in i.sym.pins:
    x,y=i.pin_xy(pin);assert close(j.pin_xy(pin),(axis-x,y)),(idx,iid,pin)
  assert len(raw.wires)==len(s.wires)
  for w,v in zip(raw.wires,s.wires):
   assert w.net==v.net and all(close(q,(axis-p[0],p[1])) for p,q in zip(w.pts,v.pts))
 else:assert path.read_bytes()==rawpath.read_bytes()
 observed.append({'idx':idx,'raw_sha256':sha(rawpath),'accepted_sha256':sha(path),'accepted_is_real_global_mirror':r['normalization']['applied'],'unchanged_if_rejected':not r['normalization']['applied'],'stage_centroids':means,'relation_violations':misses,'port_sides':sides,'port_geometries':margins,'side_violations':violations,'tolerance':tol,'port_epsilon':eps})
before=json.loads((base/'score-A111-actual-execution-01/BEFORE.json').read_text());after=json.loads((base/'score-A111-actual-execution-01/AFTER.json').read_text());assert before==after
for rec in after['files']:
 assert rec['matches'] and sha(Path(rec['path']))==rec['sha256']==rec['actual_sha256']
assert results['direction_stats']['resolved']==4 and results['direction_stats']['errors']==0
assert (results['generation'],results['routing'],results['native'])==(0,0,0)
(out/'ACTUAL_GEOMETRY_OBSERVER.json').write_text(json.dumps({'observations':observed,'raw_and_accepted_hashes_match':True,'source_and_inputs_unchanged':True,'source_count':before['bound_common_count'],'input_count':before['registered_input_count'],'no_duplicate_scorer_or_normalizer':True,'direction_stats':results['direction_stats']},indent=2)+'\n')
print(json.dumps([{'idx':r['idx'],'relations':r['relation_violations'],'sides':r['side_violations']} for r in observed],indent=2))
