"""Pure report-predicate and typed fidelity controls; no native tool/generation."""
import ast,copy,hashlib,json
from pathlib import Path
from n2s.netlist import parse_top
from n2s.semantics import Canon
from decimal import Decimal
from verify_align_ngspice import compare_pin_fidelity
HERE=Path(__file__).resolve().parent
frozen=HERE/'freeze001/native_matrix_once.py'
a=ast.parse(frozen.read_text());nodes=[n for n in ast.walk(a) if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='expected']
expr=compile(ast.Expression(nodes[0].value),str(frozen),'eval');conj=compile(ast.Expression(nodes[1].value),str(frozen),'eval')
def current(name,result,layout='passed'):
 env={'name':name,'observed':{'status':layout},'result':result,'native_ran':result.get('native',{}).get('status')=='passed'}
 env['expected']=eval(expr,env);return eval(conj,env)
def intended(name,result,cfg,observed):
 if result.get('native',{}).get('status')!='passed':return False
 if name=='whole_scene_reflection':return observed.get('status')=='failed'
 if name=='missing_formal':return result.get('ports',{}).get('status')=='failed'
 target={'gate_disconnect':('OrderedPinMismatch',cfg['outputs'][0],'pins.g','pins_status'),
         'bulk_disconnect':('OrderedPinMismatch',cfg['reference'],'pins.b','pins_status'),
         'changed_model':('AttributeMismatch',cfg['reference'],'model','attributes_status'),
         'changed_width':('AttributeMismatch',cfg['reference'],'params.w','attributes_status')}
 if name not in target:return False
 code,ref,field,subaxis=target[name];pf=result.get('pin_fidelity',{})
 return (pf.get('status')=='failed' and pf.get(subaxis)=='failed' and any(
  i.get('code')==code and str(i.get('ref','')).lower()==ref.lower() and str(i.get('field','')).lower()==field
  for i in pf.get('issues',[])))
rows=[]
for name in ('gate_disconnect','bulk_disconnect','changed_model','changed_width'):
 result={'native':{'status':'passed'},'native_artifact':{'status':'failed'},'structure':{'status':'failed'},
         'name_bound':{'status':'passed'},'pin_fidelity':{'status':'passed','pins_status':'passed','attributes_status':'passed','issues':[]}}
 assert current(name,result) is True
 assert intended(name,result,{'reference':'M406','outputs':['M403']},{'status':'passed'}) is False
 rows.append({'category':name,'current_credits_unrelated_artifact_failure':True,'proposed_credits_it':False})
p=Path('/workspace/Netlist2Schematic/tests/round7/fixtures/a108_exposed_dual.cir');text=p.read_text()
assert hashlib.sha256(text.encode()).hexdigest()=='21d476393e714ea96ed8cdfde82c2977aadfd053809e8399ccc7293d5b0af4d0'
source=parse_top(text,name='pure_fidelity',top='independent_dual',profile='r3');cfg={'reference':'M406','outputs':['M403']}
for name in ('gate_disconnect','bulk_disconnect','changed_model','changed_width'):
 actual=copy.deepcopy(source);by={d.name:d for d in actual.devices}
 if name=='gate_disconnect':by['M403'].pins['g']='synthetic_isolated_gate'
 elif name=='bulk_disconnect':by['M406'].pins['b']='synthetic_isolated_bulk'
 elif name=='changed_model':by['M406'].model=Canon('id','A114_WRONG_MODEL')
 else:by['M406'].params['w']=Canon('num','123.456u',Decimal('0.000123456'))
 pf=compare_pin_fidelity(source,actual);result={'native':{'status':'passed'},'pin_fidelity':pf}
 assert intended(name,result,cfg,{'status':'passed'}) is True,pf
 negatives={}
 for change in ('wrong_ref','wrong_field','wrong_code','unavailable_native','passed_subaxis','missing_issue'):
  bad=copy.deepcopy(result)
  if change=='wrong_ref':
   for i in bad['pin_fidelity']['issues']:i['ref']='unrelated'
  elif change=='wrong_field':
   for i in bad['pin_fidelity']['issues']:i['field']='params.unrelated'
  elif change=='wrong_code':
   for i in bad['pin_fidelity']['issues']:i['code']='UnrelatedError'
  elif change=='unavailable_native':bad['native']['status']='unavailable'
  elif change=='passed_subaxis':bad['pin_fidelity']['pins_status']='passed';bad['pin_fidelity']['attributes_status']='passed'
  else:bad['pin_fidelity']['issues']=[]
  assert intended(name,bad,cfg,{'status':'passed'}) is False,(name,change,bad)
  negatives[change]='rejected'
 rows.append({'category':name,'concrete_fidelity':pf,'proposed_accepts_target':True,'negative_controls':negatives})
print(json.dumps({'status':'confirmed_current_blocker_and_validated_narrow_fix','frozen_script_sha256':hashlib.sha256(frozen.read_bytes()).hexdigest(),'results':rows},indent=2))
