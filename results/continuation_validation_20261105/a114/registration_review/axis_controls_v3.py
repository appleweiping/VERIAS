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
helperfile=HERE/'freeze003/native_matrix_once.py'
helpernode=next(n for n in ast.parse(helperfile.read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='intended_axis_detected')
namespace={};exec(compile(ast.Module(body=[helpernode],type_ignores=[]),str(helperfile),'exec'),namespace)
def intended(name,result,cfg,observed):
 return namespace['intended_axis_detected'](name,result,observed,cfg)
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
 for change in ('wrong_ref','wrong_field','wrong_code','unavailable_native','passed_subaxis','missing_issue','passed_aggregate','missing_aggregate'):
  bad=copy.deepcopy(result)
  if change=='wrong_ref':
   for i in bad['pin_fidelity']['issues']:i['ref']='unrelated'
  elif change=='wrong_field':
   for i in bad['pin_fidelity']['issues']:i['field']='params.unrelated'
  elif change=='wrong_code':
   for i in bad['pin_fidelity']['issues']:i['code']='UnrelatedError'
  elif change=='unavailable_native':bad['native']['status']='unavailable'
  elif change=='passed_subaxis':bad['pin_fidelity']['pins_status']='passed';bad['pin_fidelity']['attributes_status']='passed'
  elif change=='passed_aggregate':bad['pin_fidelity']['status']='passed'
  elif change=='missing_aggregate':del bad['pin_fidelity']['status']
  else:bad['pin_fidelity']['issues']=[]
  assert intended(name,bad,cfg,{'status':'passed'}) is False,(name,change,bad)
  negatives[change]='rejected'
 rows.append({'category':name,'concrete_fidelity':pf,'proposed_accepts_target':True,'negative_controls':negatives})
print(json.dumps({'status':'freeze003_targeted_helper_pass_preserving_freeze001_failure','freeze001_script_sha256':hashlib.sha256(frozen.read_bytes()).hexdigest(),'freeze003_script_sha256':hashlib.sha256(helperfile.read_bytes()).hexdigest(),'results':rows},indent=2))
