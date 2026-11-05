"""Independent literal checks at the v4 termination/scope/control boundaries."""
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import sys
from n2s import native_facts as N

OUT=Path(__file__).parent
ORIGIN=N.NativeFormatOrigin('synthetic_fixture','independent v4 literal')
SCOPE=N.NativeScope('subcircuit','Amp')
NAMES=N.LexicalNameMap((N.NameEntry(N.NameKey('scope',N.DECK,'Amp'),'n2ss_n416d70'),
    N.NameEntry(N.NameKey('instance',SCOPE,'a'),'Rn2si_s416d70_n61','R')))
FORMAT=N.NativeCardFormat(SCOPE,'Rn2si_s416d70_n61','R','R2',
    (N.NativePinSlot('p',1),N.NativePinSlot('n',2)),ORIGIN,value_slot=3,keyed_parameters_start=4)
ACTIVE='.subckt n2ss_n416d70 P N\nRn2si_s416d70_n61 supply N 2k\n.ends n2ss_n416d70\n'
TRAILER='.subckt n2ss_n416d70 X Y\nRn2si_s416d70_n61 X Y 9k\n.global supply\n.ends n2ss_n416d70\n**.subckt Hidden A B\n**.ends Hidden\n'
TEXT=ACTIVE+'.end\r\n'+TRAILER
def decode(text,syntax=None):
    raw=N.scan_native_text(text,syntax=syntax or N.NativeSyntax())
    return N.decode_native_deck(raw,NAMES,formats=(FORMAT,))
facts=decode(TEXT)
rows=[]
def check(name,expected,actual):
    row={'name':name,'expected':expected,'actual':actual,'passed':expected==actual}
    rows.append(row)
    print(json.dumps(row,sort_keys=True))
check('exact full scoped text retained',TEXT,facts.raw.raw_text)
check('scoped physical bytes retained',TEXT.encode().hex(),facts.raw.raw_bytes.hex())
check('only active scoped card and exact role order',[[['p','supply'],['n','N']]],[[[p.role,p.observation.raw_token] for p in c.pins] for c in facts.cards])
check('only active model/value presence',[[None,'2k',[]]],[[c.model_raw,c.value_raw,list(c.parameters)] for c in facts.cards])
check('single actual resolved Amp interface with exact formals', [['Amp',['P','N']]],[[i.scope.identity,[o.raw_token for o in i.formals]] for i in facts.interfaces])
check('inactive global cannot change definition-local node', [['node_local','Amp'],['node_local','Amp']],[[p.observation.native_namespace,p.observation.native_scope.identity] for p in facts.cards[0].pins])
check('inactive duplicate scope is not active collision',False,any(i.code=='native_duplicate_definition' for i in facts.issues))
check('inactive duplicate card is not active collision',False,any(i.code=='native_duplicate_instance' for i in facts.issues))
check('meaningful trailer explicitly unsupported',False,facts.supported)
check('only four meaningful trailer issues',4,sum(i.code=='native_statement_after_end' for i in facts.issues))
check('transport-looking trailer remains comment', ['comment','comment'],[s.kind for s in facts.raw.statements[-2:]])
check('trailer globals and definitions cannot leak', [1,0,0], [len(facts.raw.declarations),len(facts.raw.globals.declarations),len(facts.globals)])
prefix='.control\n.control\n.end\n.global ignored\n.endc\n'
control=decode(prefix+ACTIVE+'.end\n')
check('opaque nested-looking control does not hide active card',True,control.supported)
check('opaque internal end and global do not activate or terminate', [1,0,['control_start','control_data','control_data','control_data','control_end']], [len(control.cards),len(control.globals),[s.kind for s in control.raw.statements[:5]]])
title=decode('.end\n'+ACTIVE+'.end\n',N.NativeSyntax(title_line_policy='first_line'))
check('explicit title policy preserves first-line interpretation',[True,'title',1],[title.supported,title.raw.statements[0].kind,len(title.cards)])
comment=decode('*.end\n;.end\n'+ACTIVE+'.end\n')
check('commented endings do not truncate active definition',[True,1],[comment.supported,len(comment.cards)])
unclosed=decode('.subckt n2ss_n416d70 P N\n.end\n.ends n2ss_n416d70\n')
check('inactive ends does not repair scope',[True,True],[any(i.code=='native_unclosed_subcircuit' for i in unclosed.issues),any(i.code=='native_statement_after_end' for i in unclosed.issues)])
summary={'source_sha256':hashlib.sha256(Path(N.__file__).read_bytes()).hexdigest(),'checks':len(rows),'passed':sum(r['passed'] for r in rows),'failed':sum(not r['passed'] for r in rows),'results':rows}
(OUT/'TERMINATION_SCOPE_RESULTS_v4.json').write_text(json.dumps(summary,indent=2)+'\n')
(OUT/'TERMINATION_SCOPE_OBSERVATION_v4.json').write_text(json.dumps(asdict(facts),indent=2,default=lambda b:{'bytes_hex':b.hex()})+'\n')
print(json.dumps({k:v for k,v in summary.items() if k!='results'}))
sys.exit(bool(summary['failed']))
