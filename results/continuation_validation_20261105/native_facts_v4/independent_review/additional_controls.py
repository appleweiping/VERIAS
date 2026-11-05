"""Independent pure-text/DTO probes for frozen A115 native_facts v3."""
import ast
from dataclasses import asdict
import hashlib
import inspect
import json
from pathlib import Path
import sys

from n2s import native_facts as N

OUT = Path(__file__).parent
FIX = Path('/workspace/n2s-cloud/continuation/native-facts-independent-review-01')
ORIGIN = N.NativeFormatOrigin('synthetic_fixture', 'independent v3 review literal')
rows = []

def check(name, expected, observe):
    try:
        actual = observe()
        ok = actual == expected
    except Exception as exc:
        actual = {'exception': type(exc).__name__, 'detail': str(exc)}
        ok = False
    row = dict(name=name, expected=expected, actual=actual, passed=ok)
    rows.append(row)
    print(json.dumps(row, ensure_ascii=False, sort_keys=True))

def scan(text):
    return N.scan_native_text(text, syntax=N.NativeSyntax())

def issues(facts):
    return [i.code for i in facts.issues]

def single(text, global_entry=False):
    entries = [N.NameEntry(N.NameKey('instance', N.DECK, 'a'), 'Rn2si_d_n61', 'R')]
    if global_entry:
        entries.append(N.NameEntry(N.NameKey('electrical_label', N.GLOBAL, 'VDD'), 'n2sl_g_n564444'))
    fmt = N.NativeCardFormat(N.DECK, 'Rn2si_d_n61', 'R', 'R2',
        (N.NativePinSlot('p', 1), N.NativePinSlot('n', 2)), ORIGIN, value_slot=3, keyed_parameters_start=4)
    return N.decode_native_deck(scan(text), N.LexicalNameMap(tuple(entries)), formats=(fmt,))

def rejected(call):
    try:
        call()
    except (TypeError, ValueError, KeyError):
        return True
    return False

check('baseline resistor before end supported', True,
      lambda: single('Rn2si_d_n61 a b 1k\n.end\n').supported)
check('post-end resistor is not a supported active observation', False,
      lambda: single('.end\nRn2si_d_n61 a b 1k\n').supported)
check('post-end global is not a supported active declaration', False,
      lambda: single('Rn2si_d_n61 a n2sl_g_n564444 1k\n.end\n.global n2sl_g_n564444\n', True).supported)
check('post-end global must not create active global node namespace', 'node_local',
      lambda: single('Rn2si_d_n61 a n2sl_g_n564444 1k\n.end\n.global n2sl_g_n564444\n', True).cards[0].pins[1].observation.native_namespace)
for token in ('"a b"', '{a+b}', 'a[0]', 'a,b'):
    check('unused malformed global blocked '+token, False,
          lambda token=token: N.decode_native_deck(scan('.global '+token+'\n.end\n'), N.LexicalNameMap(), formats=()).supported)
check('post-end raw ledger remains exact', True,
      lambda: (lambda r: r.raw_bytes == b'.end\r\nRn2si_d_n61 a b 1k\r\n' and
               ''.join(s.raw for s in r.statements) == r.raw_text)(scan(b'.end\r\nRn2si_d_n61 a b 1k\r\n')))

expected = json.loads((FIX/'EXPECTED_CASES_v2.json').read_text())
bindings = expected['positive_decoder_fixture']['instance_entries']
entries = tuple(N.NameEntry(N.NameKey('instance', N.DECK, ident), emitted, inv) for ident, inv, emitted in bindings)
formats = []
for ident, inv, emitted in bindings:
    roles = ('d','g','s','b') if inv in ('M','X') else ('c','b','e') if inv == 'Q' else ('p','n')
    args = dict(scope=N.DECK, emitted_instance=emitted, invocation=inv,
                form={'M':'M4','Q':'Q3','R':'R2','V':'V2','X':'X'}[inv],
                pins=tuple(N.NativePinSlot(role,i+1) for i,role in enumerate(roles)), provenance=ORIGIN)
    if inv in ('M','X'):
        args.update(model_slot=5, keyed_parameters_start=6)
    elif inv == 'Q':
        args.update(model_slot=4, positional_fields=(N.NativeFieldSlot('area',5,True),), keyed_parameters_start=5)
    elif inv == 'V':
        args.update(value_slot=N.NativeTail(3))
    elif ident == 'Rvalue':
        args.update(value_slot=3,keyed_parameters_start=4)
    elif ident == 'Rmodel':
        args.update(model_slot=3,keyed_parameters_start=4)
    else:
        args.update(model_slot=3,value_slot=4,keyed_parameters_start=5)
    formats.append(N.NativeCardFormat(**args))
deck = scan((FIX/'fixtures/presence_encoded.spice').read_bytes())
facts = N.decode_native_deck(deck,N.LexicalNameMap(entries),formats=tuple(formats))
cards = {card.identity.identity.identity:card for card in facts.cards}
check('frozen fixture ordered device identities', [b[0] for b in bindings], lambda: list(cards))
for ident, inv, emitted in bindings:
    e = expected['raw_presence'][ident if ident not in ('Qamb','Qkey','Qboth') else {'Qamb':'Qamb_Q3_descriptor','Qkey':'Qkey_Q3_optional_area','Qboth':'Qboth_Q3_optional_area'}[ident]]
    c = cards[ident]
    if 'nodes_raw' in e:
        check('frozen ordered nodes '+ident,e['nodes_raw'],lambda c=c:list(c.nodes_raw))
    check('physical roles retained '+ident, [p.role for p in formats[[b[0] for b in bindings].index(ident)].pins],lambda c=c:[p.role for p in c.pins])
    if 'model_raw' in e:
        check('frozen raw model '+ident,e['model_raw'],lambda c=c:c.model_raw)
    if 'value_raw' in e and ident != 'Mempty':
        check('frozen raw value '+ident,e['value_raw'],lambda c=c:c.value_raw)
    if 'parameters' in e:
        check('frozen parameter order and presence '+ident,e['parameters'],lambda c=c:[[p.raw_name,p.value_raw] for p in c.parameters])
check('bare MOS no supplied parameters', [], lambda: [asdict(p) for p in cards['Mbare'].parameters])
check('empty value remains present', [['w','']],lambda:[[p.raw_name,p.value_raw] for p in cards['Mempty'].parameters])
check('empty value explicit issue',True,lambda:'native_empty_parameter_value' in issues(facts))
check('positional raw name absent plus duplicate retained', [[None,'area','2','positional'],['area','area','3','keyed']],
      lambda:[[p.raw_name,p.semantic_name,p.value_raw,p.origin_kind] for p in cards['Qboth'].parameters])
check('X remains X physical ordered terminals', ['X',['d','g','s','b'],['Out','In','VSS','0'],'nch_wrap'],
      lambda:[cards['Xphys'].invocation_raw,[p.role for p in cards['Xphys'].pins],list(cards['Xphys'].nodes_raw),cards['Xphys'].model_raw])

check('raw presence source/control/include retained without file IO', ['directive','control_start','control_data','control_data','control_end','directive'],
      lambda:[s.kind for s in scan((FIX/'fixtures/raw_presence.spice').read_bytes()).statements[-6:]])
tree=ast.parse(Path(N.__file__).read_text())
imports=[n.module for n in ast.walk(tree) if isinstance(n,ast.ImportFrom)]+[a.name for n in ast.walk(tree) if isinstance(n,ast.Import) for a in n.names]
check('only stdlib imports', True,lambda:set(imports)<= {'__future__','dataclasses','functools','re','types','typing'})
check('source-free scanner and decoder signatures', True,
      lambda: all(not {'source','circuit','pins','incidence','sidecar','registry'}&set(inspect.signature(f).parameters) for f in (N.scan_native_text,N.decode_native_deck)))

observations = {}
for name,text in {
    'post_end_card':'.end\nRn2si_d_n61 a b 1k\n',
    'post_end_global':'Rn2si_d_n61 a n2sl_g_n564444 1k\n.end\n.global n2sl_g_n564444\n',
    'nested_control_one_end':'.control\n.control\n.endc\n',
    'nested_control_two_ends':'.control\n.control\n.endc\n.endc\n',
}.items():
    f=single(text, name=='post_end_global') if name.startswith('post_end') else N.decode_native_deck(scan(text),N.LexicalNameMap(),formats=())
    observations[name]={'text':text,'facts':asdict(f),'supported':f.supported}
(OUT/'ADDITIONAL_OBSERVATIONS_v3.json').write_text(json.dumps(observations,indent=2,default=lambda value: {'bytes_hex':value.hex()} if isinstance(value,bytes) else str(value))+'\n')
summary={'module':str(N.__file__),'module_sha256':hashlib.sha256(Path(N.__file__).read_bytes()).hexdigest(),
         'checks':len(rows),'passed':sum(r['passed'] for r in rows),'failed':sum(not r['passed'] for r in rows),'results':rows}
(OUT/'ADDITIONAL_RESULTS_v3.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps({k:v for k,v in summary.items() if k!='results'}))
sys.exit(bool(summary['failed']))
