"""Independently authored literal text controls for frozen A115 native_facts v2."""
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import sys

from n2s import native_facts as N

STAGE = Path('/workspace/n2s-cloud/continuation/native-facts-A115-staging-01')
OUT = Path(__file__).parent
ORIGIN = N.NativeFormatOrigin('synthetic_fixture', 'independent reviewer literal')
RNAME = 'Rn2si_d_n61'
QNAME = 'Qn2si_d_n61'
results = []

def scan(text):
    return N.scan_native_text(text, syntax=N.NativeSyntax())

def setup(inv='R', scope=N.DECK):
    emitted = RNAME if inv == 'R' else QNAME
    key = N.NameKey('instance', scope, 'a')
    names = N.LexicalNameMap((N.NameEntry(key, emitted, inv),))
    if inv == 'R':
        fmt = N.NativeCardFormat(scope, emitted, 'R', 'R2',
            (N.NativePinSlot('p', 1), N.NativePinSlot('n', 2)), ORIGIN,
            value_slot=3, keyed_parameters_start=4)
    else:
        fmt = N.NativeCardFormat(scope, emitted, 'Q', 'Q3',
            (N.NativePinSlot('c', 1), N.NativePinSlot('b', 2), N.NativePinSlot('e', 3)), ORIGIN,
            model_slot=4, positional_fields=(N.NativeFieldSlot('area', 5, True),),
            keyed_parameters_start=5)
    return names, fmt

def decode(text, inv='R'):
    names, fmt = setup(inv)
    return N.decode_native_deck(scan(text), names, formats=(fmt,))

def codes(value):
    return [i.code for i in value.issues]

def check(name, expected, observe):
    try:
        actual = observe()
        ok = actual == expected
    except Exception as exc:
        actual = {'exception': type(exc).__name__, 'detail': str(exc)}
        ok = False
    row = {'name': name, 'expected': expected, 'actual': actual, 'pass': ok}
    results.append(row)
    print(json.dumps(row, ensure_ascii=False, sort_keys=True))

def rejects(action):
    try:
        action()
    except (TypeError, ValueError, KeyError):
        return True
    return False

check('exact invalid UTF8 preservation', [True, None, ['native_invalid_utf8']],
    lambda: (lambda r: [r.raw_bytes == b'R1 a \xff\r\n', r.raw_text, codes(r)])(scan(b'R1 a \xff\r\n')))
check('exact CRLF raw ledger', True,
    lambda: (lambda r: r.raw_bytes == b''.join(s.raw.encode() for s in r.statements))(scan(b'R1 a b 1k\r\n\r\n')))
check('semicolon continuation parameter and span', [['m', '2', 2, 2, 2, 5]],
    lambda: [[p.raw_name, p.value_raw, p.token_span.start_line, p.token_span.start_column,
              p.token_span.end_line, p.token_span.end_column]
             for p in decode(RNAME+' a b 1k ; discarded comment\n+ m=2\n').cards[0].parameters])
check('balanced quoted braced semicolon preservation', ['{a;b}', "'c;d'"],
    lambda: [p.value_raw for p in decode(RNAME+" a b 1k x={a;b} y='c;d'\n").cards[0].parameters])
check('unterminated expression explicit unsupported', True,
    lambda: 'native_unterminated_token' in codes(decode(RNAME+' a b {broken\n')))
check('unclaimed nonkeyed tail explicit unsupported', True,
    lambda: 'native_unclaimed_positional_token' in codes(decode(RNAME+' a b 1k UNUSED\n')))
check('model valued resistor not guessed', ['poly', None],
    lambda: (lambda f: [N.decode_native_deck(scan(RNAME+' a b poly\n'),setup()[0],formats=(f,)).cards[0].model_raw,
                       N.decode_native_deck(scan(RNAME+' a b poly\n'),setup()[0],formats=(f,)).cards[0].value_raw])(
        N.NativeCardFormat(N.DECK,RNAME,'R','R2',(N.NativePinSlot('p',1),N.NativePinSlot('n',2)),ORIGIN,model_slot=3,keyed_parameters_start=4)))
check('optional area absent preserves first keyed field', [['m', 'm', '2', 'keyed']],
    lambda: [[p.raw_name,p.semantic_name,p.value_raw,p.origin_kind]
             for p in decode(QNAME+' c b e pnp m=2\n','Q').cards[0].parameters])
check('positional area retains raw absence and duplicate', [[None,'area','2','positional'],['AREA','area','3','keyed']],
    lambda: [[p.raw_name,p.semantic_name,p.value_raw,p.origin_kind]
             for p in decode(QNAME+' c b e pnp 2 AREA=3\n','Q').cards[0].parameters])
check('positional/keyed area duplicate named issue', True,
    lambda: 'native_duplicate_parameter' in codes(decode(QNAME+' c b e pnp 2 AREA=3\n','Q')))
check('missing descriptor never fabricates card', [0,True],
    lambda: (lambda f: [len(f.cards),'native_format_unavailable' in codes(f)])(
        N.decode_native_deck(scan(RNAME+' a b 1k\n'),setup()[0],formats=())))
check('descriptor rejects expected incidence field', True,
    lambda: rejects(lambda: N.NativeCardFormat(N.DECK,RNAME,'R','R2',(),ORIGIN,expected_nodes=('a','b'))))
check('unknown encoded payload never acquires identity', None,
    lambda: N.LexicalNameMap().decode_node('n2sl_d_n46616b65',scope=N.DECK,
        observed_globals=N.ObservedNativeGlobals(),ground_semantics=()).identity)
check('actual global survives missing lexical provenance', ['node_global', None],
    lambda: (lambda f: [f.globals[0].native_namespace,f.globals[0].identity])(
        N.decode_native_deck(scan('.global supply\n'),N.LexicalNameMap(),formats=())))
check('comment/control global text never declares', [],
    lambda: [g.token_raw for g in scan('*.global supply\n.control\necho .global supply\n.endc\n').globals.declarations])
check('stale global map cannot supply observed union', ['node_local',None],
    lambda: (lambda nm: (lambda o:[o.native_namespace,o.identity])(nm.decode_node('n2sl_g_n564444',scope=N.DECK,
        observed_globals=N.ObservedNativeGlobals(),ground_semantics=())))(N.LexicalNameMap((
            N.NameEntry(N.NameKey('electrical_label',N.GLOBAL,'VDD'),'n2sl_g_n564444'),))))
check('zero unconditional intrinsic ground across scopes', ['0','0','intrinsic_ground','intrinsic_ground'],
    lambda: (lambda a,b:[a.native_key,b.native_key,a.native_namespace,b.native_namespace])(
        N.LexicalNameMap().decode_node('0',scope=N.DECK,observed_globals=N.ObservedNativeGlobals(),ground_semantics=()),
        N.LexicalNameMap().decode_node('0',scope=N.NativeScope('subcircuit','Amp'),observed_globals=N.ObservedNativeGlobals(),ground_semantics=())))
check('zero origin remains separately unexplained', ['unexplained_native_ground'],
    lambda: codes(N.LexicalNameMap().decode_node('0',scope=N.DECK,
        observed_globals=N.ObservedNativeGlobals(),ground_semantics=())))
check('unknown real scope cannot fall back to deck descriptor', [0,True],
    lambda: (lambda f:[len(f.cards),'native_scope_unmapped' in codes(f)])(
        N.decode_native_deck(scan('.subckt unknown p n\n'+RNAME+' p n 1k\n.ends unknown\n'),setup()[0],formats=(setup()[1],))))
check('transport comments do not create active scope', [None,'xschem_transport'],
    lambda: (lambda r:[r.statements[1].scope,r.declarations[0].kind])(
        scan('**.subckt Wrapper p n\n'+RNAME+' p n 1k\n**.ends Wrapper\n')))
check('actual case folded duplicate instance rejected', True,
    lambda: 'native_duplicate_instance' in codes(scan('R1 a b 1k\nr1 c d 2k\n')))
check('map duplicate original retained for rejection', True,
    lambda: rejects(lambda:N.LexicalNameMap.from_dict({'entries':[setup()[0].entries[0].to_dict()]*2})))

# The expected rejections below follow the frozen explicit strict/scalar/immutable contract.
check('quoted whitespace node must be unsupported', False,
    lambda: decode(RNAME+' "a b" b 1k\n').supported)
check('expression node must be unsupported', False,
    lambda: decode(RNAME+' {a+b} b 1k\n').supported)
def nested_unknown():
    row=setup()[0].entries[0].to_dict()
    row['key']['expected_incidence']=['a','b']
    return rejects(lambda:N.LexicalNameMap.from_dict({'entries':[row]}))
check('map rejects unknown nested identity field', True,nested_unknown)
def unknown_ground():
    evidence=N.GroundFormatEvidence(ORIGIN,'ground_glyph')
    row=N.GroundEntry(evidence).to_dict()
    row['expected_incidence']=['a','b']
    return rejects(lambda:N.LexicalNameMap.from_dict({'entries':[],'ground':row}))
check('map rejects unknown ground record field', True,unknown_ground)
@dataclass
class MutableLocator:
    text: str
def mutable_record():
    loc=MutableLocator('before')
    if rejects(lambda:N.NativeFormatOrigin('synthetic_fixture',loc)):
        return True
    origin=N.NativeFormatOrigin('synthetic_fixture',loc)
    loc.text='after'
    return origin.locator.text != 'after'
check('provenance cannot retain mutable dataclass',True,mutable_record)
check('ground evidence requires typed provenance',True,
    lambda: rejects(lambda:N.GroundFormatEvidence('untyped provenance','ground_glyph')))

source=STAGE/'src/n2s/native_facts.py'
summary={'module_path':str(source),'module_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
    'checks':len(results),'passed':sum(r['pass'] for r in results),'failed':sum(not r['pass'] for r in results),
    'results':results}
(OUT/'CONTROL_RESULTS_v2.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps({k:v for k,v in summary.items() if k!='results'},sort_keys=True))
sys.exit(1 if summary['failed'] else 0)
