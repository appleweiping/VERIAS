"""Read-only independent review of already completed A114 artifacts; never native/search/score."""
import argparse,base64,hashlib,json,re,urllib.parse,zlib
from pathlib import Path
from fractions import Fraction as Q
import xml.etree.ElementTree as ET
P=Path(__file__).resolve().parent
OR=Path('/workspace/n2s-cloud/continuation/source-oracle-A114-expectations-01')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def norm(s):return str(s).strip().strip("'\"{}").lower()
def native(path):
 lines=Path(path).read_text().splitlines();joined=[]
 for line in lines:
  if line.lstrip().startswith('+'):joined[-1]+=' '+line.lstrip()[1:]
  else:joined.append(line)
 ds={};formals=None
 for line in joined:
  t=line.split()
  if not t or t[0].startswith('*'):continue
  if t[0].lower()=='.subckt':formals=t[2:];continue
  if t[0].startswith('.'):continue
  name=t[0];letter=name[0].lower();n=4 if letter=='m' else 2 if letter in 'rc' else None
  if n is None:raise AssertionError(('unexpected native device',t))
  assert name.lower() not in ds
  roles=('d','g','s','b') if letter=='m' else ('p','n')
  params={k.lower():norm(v) for k,v in (s.split('=',1) for s in t[n+2:] if '=' in s)}
  ds[name.lower()]={'pins':dict(zip(roles,map(norm,t[1:n+1]))),'model':norm(t[n+1]) if letter=='m' else None,'params':params,'value':norm(t[3]) if letter!='m' else None}
 return {'formals':list(map(norm,formals or [])),'devices':ds,'role_count':sum(len(d['pins']) for d in ds.values())}

def original(facts):
 result={}
 for d in facts['source']['devices']:
  params={k.lower():norm(v) for k,v in (s.split('=',1) for s in d['raw_attribute_tokens'] if '=' in s)}
  result[d['identity'].lower()]={'pins':{p['role']:norm(p['net']) for p in d['ordered_terminals']},'model':norm(d['model']) if d['model'] else None,'params':params,'value':norm(d['raw_attribute_tokens'][0]) if not d['model'] else None}
 return {'formals':list(map(norm,facts['source']['ordered_formals'])),'devices':result,'role_count':sum(len(d['pins']) for d in result.values())}

def difference(want,got):
 differences=[]
 if want['formals']!=got['formals']:differences.append({'field':'formals','expected':want['formals'],'actual':got['formals']})
 for name in sorted(set(want['devices'])|set(got['devices'])):
  if name not in want['devices'] or name not in got['devices']:differences.append({'device':name,'field':'identity'});continue
  a,b=want['devices'][name],got['devices'][name]
  for key in ('model','params','value'):
   if a[key]!=b[key]:differences.append({'device':name,'field':key,'expected':a[key],'actual':b[key]})
 def partition(c):
  groups={}
  for d,v in c['devices'].items():
   for role,net in v['pins'].items():groups.setdefault(net,[]).append((d,role))
  return {tuple(sorted(pins)):net if net in c['formals'] else None for net,pins in groups.items()}
 if partition(want)!=partition(got):differences.append({'field':'fixed_identity_ordered_role_partition','expected':str(partition(want)),'actual':str(partition(got))})
 return differences

def geometry(path,facts):
 tree=ET.fromstring(Path(path).read_text());index={e.get('id'):e for e in tree.iter() if e.get('id') is not None};devices={}
 def cell(w):return w if w.tag=='mxCell' else w.find('mxCell')
 def origin(c,seen=()):
  pid=c.get('parent')
  if not pid:return Q(0),Q(0)
  assert pid not in seen;w=index[pid];pc=cell(w)
  for node in (w,pc):assert node.get('visible')!='0' and node.get('collapsed')!='1'
  sty=dict(s.split('=',1) for s in pc.get('style','').split(';') if '=' in s)
  assert not any(k in sty for k in ('rotation','scale','skew','flipH','flipV'))
  x,y=origin(pc,(*seen,pid));g=pc.find('mxGeometry')
  if g is None:return x,y
  assert g.get('relative')!='1';return x+Q(g.get('x','0')),y+Q(g.get('y','0'))
 for w in tree.iter('object'):
  if w.get('n2s_role')!='device':continue
  name=w.get('n2s_name');assert name and name not in devices;c=cell(w);style=dict(s.split('=',1) for s in c.get('style','').split(';') if '=' in s)
  m=re.search(r'shape=stencil\(([^)]*)\)',c.get('style',''));assert m
  stencil=ET.fromstring(urllib.parse.unquote(zlib.decompress(base64.b64decode(m[1]),-15).decode()))
  g=c.find('mxGeometry');assert g is not None and g.get('relative')!='1';ox,oy=origin(c);x=ox+Q(g.get('x','0'));y=oy+Q(g.get('y','0'));width=Q(g.get('width'));height=Q(g.get('height'))
  assert width==Q(stencil.get('w')) and height==Q(stencil.get('h'))
  pins={}
  for pin in stencil.findall('connections/constraint'):
   px=Q(pin.get('x'))*width;py=Q(pin.get('y'))*height
   pins[pin.get('name')]=(x+(width-px if style.get('flipH')=='1' else px),y+(height-py if style.get('flipV')=='1' else py))
  devices[name]={'symbol':stencil.get('name'),'pins':pins,'body':(x,y,x+width,y+height),'attrs':dict(w.attrib),'stencil_sha256':hashlib.sha256(ET.tostring(stencil)).hexdigest()}
 expected={d['identity'] for d in facts['source']['devices']};assert set(devices)==expected
 e=facts['expected'];r=devices[e['reference']];targets=set(e['outputs'])|{d for h in e['host_active_sets'] for d in h}
 gaps={d:devices[d]['body'][0]-r['body'][2] for d in targets};assert min(gaps.values())>=10
 assert all(devices[d]['pins']['g'][1]==r['pins']['g'][1] for d in e['outputs'])
 assert r['pins']['g'][0]>r['pins']['d'][0]==r['pins']['s'][0]
 distance={d:abs(devices[d]['pins']['g'][0]-r['pins']['g'][0]) for d in e['outputs']};near=[d for d,v in distance.items() if v==min(distance.values())]
 assert all(devices[d]['pins']['g'][0]<devices[d]['pins']['d'][0]==devices[d]['pins']['s'][0] for d in near)
 # Literal expected source attributes are independent of native/producer metrics.
 for d in facts['source']['devices']:
  attrs=devices[d['identity']]['attrs'];assert norm(attrs.get('n2s_model'))==norm(d['model']) if d['model'] else True
  for token in d['raw_attribute_tokens']:
   if '=' in token:
    k,v=token.split('=',1);assert norm(attrs.get('n2s_p_'+k.lower()))==norm(v),(d['identity'],k,v,attrs)
  if 'b' in {p['role'] for p in d['ordered_terminals']}:
   b=next(p['net'] for p in d['ordered_terminals'] if p['role']=='b');assert norm(attrs.get('n2s_bulk'))==norm(b)
 return {'path':str(path),'sha256':sha(path),'status':'passed','min_body_clearance':str(min(gaps.values())),'reference':e['reference'],'reference_body':list(map(str,r['body'])),'common_gate_y':str(r['pins']['g'][1]),'nearest_outputs':near,'devices':{n:{'symbol':v['symbol'],'pins':{k:list(map(str,p)) for k,p in v['pins'].items()},'body':list(map(str,v['body'])),'stencil_sha256':v['stencil_sha256']} for n,v in devices.items()}}

ap=argparse.ArgumentParser();ap.add_argument('kind',choices=('ota','dual'));args=ap.parse_args();kind=args.kind
run=Path('/workspace/n2s-cloud/continuation/layout-A114-'+kind+'-pilot-01');assert (run/'PROCESS_RESULT.json').exists(),'case still running'
facts=json.loads((OR/('real_ota.json' if kind=='ota' else 'exposed_dual.json')).read_text());assert sha(facts['source']['path'])==facts['source']['sha256'];want=original(facts)
case=run/'output'/('cdb_tb_single_ended_ota_testbench_2s_ota' if kind=='ota' else 'a108_exposed_dual')
row=json.loads((case/'row.json').read_text());record=json.loads((case/'record.json').read_text());candidates=json.loads((case/'candidates.json').read_text());summary=json.loads((run/'native_matrix/SUMMARY.json').read_text());result={'case':kind,'independent_native':[],'geometry':[],'mutants':[],'findings':[]}
assert len(candidates)==row['n_unique'] and [c['idx'] for c in candidates]==list(range(len(candidates)))
for c in candidates:
 path=case/c['accepted_file'];assert sha(path)==c['DCO_artifact_sha256'];result['geometry'].append(geometry(path,facts))
 nr=run/'native_matrix'/f"candidate_{c['idx']:03d}"/'positive/xschem_actual.sp';parsed=native(nr);diff=difference(want,parsed);assert not diff,(nr,diff)
 result['independent_native'].append({'path':str(nr),'sha256':sha(nr),'devices':len(parsed['devices']),'roles':parsed['role_count'],'formals':parsed['formals'],'source_differences':diff})
 for category in ('whole_scene_reflection','gate_disconnect','bulk_disconnect','changed_model','changed_width','missing_formal'):
  branch=nr.parent.parent/category;actualnative=branch/'native/xschem_actual.sp';got=native(actualnative);report=json.loads((branch/'native/report.json').read_text());assert report['native']['status']=='passed'
  delta=difference(want,got);e=facts['expected'];ref=e['reference'].lower();out=e['outputs'][0].lower()
  if category=='whole_scene_reflection':assert not delta
  elif category=='gate_disconnect':assert got['devices'][out]['pins']['g']!=want['devices'][out]['pins']['g']
  elif category=='bulk_disconnect':assert got['devices'][ref]['pins']['b']!=want['devices'][ref]['pins']['b']
  elif category=='changed_model':assert got['devices'][ref]['model']=='a114_wrong_model'
  elif category=='changed_width':assert got['devices'][ref]['params']['w']!=want['devices'][ref]['params']['w']
  else:assert got['formals']==[p for p in want['formals'] if p!='vout']
  result['mutants'].append({'candidate':c['idx'],'category':category,'native_path':str(actualnative),'native_sha256':sha(actualnative),'independent_difference':delta,'tool_status':report['native']['status'],'reported_axes':{k:report.get(k) for k in ('pin_fidelity','ports')}})
for filename in ('selected.drawio','schematic.drawio'):result['geometry'].append(geometry(case/filename,facts))
finalnative=case/'native/xschem_actual.sp';g=native(finalnative);assert not difference(want,g);result['independent_native'].append({'path':str(finalnative),'sha256':sha(finalnative),'devices':len(g['devices']),'roles':g['role_count'],'formals':g['formals'],'source_differences':[]})
markers=list((run/'native_matrix').glob('*.STARTED.json'));results=list((run/'native_matrix').glob('*.RESULT.json'))
assert len(markers)==len(results)==7*len(candidates);assert summary['charged_native_requests_including_final']==1+len(markers)
result['accounting']={'attempts':row['n_attempts'],'routed_requests':row['n_routed_requests'],'unique':row['n_unique'],'stop_reason':row['budget_status'],'native_charged':summary['charged_native_requests_including_final'],'native_ceiling':summary['ceiling'],'native_start_markers':len(markers),'native_result_markers':len(results),'outer':json.loads((run/'PROCESS_RESULT.json').read_text())}
result['observed_outcome']={'pipeline':record['pipeline_status'],'generation':record['generation']['status'],'selection_binding':record.get('selection_binding'),'selected_idx':row['selected_idx'],'candidate_crossings':[c['X'] for c in candidates],'selected_crossings':row['X'],'final_crossings':row['final_artifact_metrics']['X'],'saved_structure':record['saved_structure']['status'],'presentation':record['presentation']['status'],'simulation':record['simulation']}
if record['pipeline_status']!='passed':result['findings'].append({'scope':'pipeline','status':'failed','reason':record.get('selection_binding')})
if kind=='ota' and row['final_artifact_metrics']['X']!=0:result['findings'].append({'scope':'frozen_OTA_X0','status':'failed','actual':row['final_artifact_metrics']['X']})
result['reviewer_activity']={'actual_native_calls':0,'generation':0,'search':0,'rescore':0,'source_edits':0};result['artifact_hashes']={str(p.relative_to(run)):sha(p) for p in run.rglob('*') if p.is_file()}
(P/(kind.upper()+'_REVIEW.json')).write_text(json.dumps(result,indent=2,sort_keys=True));print(json.dumps({'case':kind,'geometry_files':len(result['geometry']),'native_positives':len(result['independent_native']),'mutant_native_checks':len(result['mutants']),'outcome':result['observed_outcome'],'accounting':result['accounting'],'findings':result['findings']},indent=2))
