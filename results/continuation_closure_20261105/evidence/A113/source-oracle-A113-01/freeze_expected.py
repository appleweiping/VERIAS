from pathlib import Path
import sys,json,hashlib,datetime
ROOT=Path('/workspace/Netlist2Schematic');OUT=Path(__file__).parent
sys.path.insert(0,str(ROOT/'tests/round7'))
from source_oracle.literal import literal_source,limited_json,xschem_declared_pins
from source_oracle.asc import asy,contact_graph
manifest=Path('/workspace/n2s-cloud/continuation/source-adapter-prep-sol-01/FIXTURE_DEPENDENCY_MANIFEST.json')
inputs=json.loads(manifest.read_text());checked={};golden={};private=OUT/'reviewer_private';private.mkdir(exist_ok=False)
def read(p,expected=None):
    p=Path(p);data=p.read_bytes();sha=hashlib.sha256(data).hexdigest()
    if expected:assert sha==expected,(p,sha,expected)
    checked[str(p)]={'sha256':sha,'bytes':len(data)}
    return data
seal=Path('/workspace/n2s-cloud/continuation/benchmark-curator-resume-01/SEAL.json')
for row in json.loads(read(seal,'edfc4beffe9b160efd090731a0dd8359cf32a3ae434ae7794a567d834350a32f'))['artifacts']:
    read(row['path'],row['sha256'])
libroot=Path('/workspace/n2s-cloud/continuation/ltspice-source-closure-01/extracted')
libraries={name:asy(read(libroot/(name+'.asy')))for name in ('npn','res','voltage')}
sgroot=Path('/workspace/n2s-cloud/continuation/benchmark-curator-DEV-admission-01/resume-01/library/sky130_fd_pr')
schemas={};schema_receipts={}
for name in ('cap_mim_m3_1','nfet_01v8','pfet_01v8','nfet_01v8_hvt','pfet_01v8_hvt','nfet_g5v0d10v5','pfet_g5v0d10v5'):
    p=sgroot/(name+'.sym')
    if not p.exists():continue
    data=read(p);pins=xschem_declared_pins(data)
    import re
    kind=re.search(rb'K \{type=(\w+)',data).group(1).decode()
    master='SKY130_FD_PR__'+name.upper();schemas[master]=(kind,tuple(p['name']for p in pins))
    schema_receipts[master]={'kind':kind,'ordered_pins':pins,'source_path':str(p),'sha256':hashlib.sha256(data).hexdigest()}
expected_counts={'AG_DEV_01':(6,24),'AG_DEV_02':(17,68),'MICK_DEV_01':(22,51),'MICK_DEV_03':(6,13),'SG_DEV_01':(14,50),'SG_DEV_09':(13,46),'CI2N_DEV_01':(5,11),'CI2N_DEV_08':(17,49)}
for item in inputs['fixtures']:
    cid=item['case_id'];source=item['sealed_source_record'];raw=read(source['path'],source['sha256'])
    if cid.startswith('AG'):
        facts=literal_source(raw,dialect='spectre_fragment')
        p=Path(source['path']);ports=p.with_name('Port'+p.stem+'.txt');port_raw=read(ports)
        facts['dataset_port_hint']={'ports':port_raw.decode().split(),'source_path':str(ports),'source_sha256':hashlib.sha256(port_raw).hexdigest(),'declared_formals':False}
    elif cid.startswith('MICK'):
        facts=contact_graph(raw,libraries)
        # Private original-source geometry/line ledger never enters a generator.
        (private/(cid+'_ASC_LEDGER.json')).write_text(json.dumps(facts.pop('physical_lines'),indent=2)+'\n')
        given=item['producer_fixture'];curator=json.loads(read(given['path'],given['sha256']))
        assert facts['components']==curator['components'],cid
        assert facts['source_text']==curator['source_text'],cid
        assert facts['net_count']==(17 if cid.endswith('01')else 5)
        facts['anonymous_identity_rule']='fixed source partition labels: lexical order of sorted original (instance,pin-order) lists; not observed/native renaming'
    elif cid.startswith('SG'):
        facts=literal_source(raw,dialect='spice',schemas=schemas)
        native_root=Path('/workspace/n2s-cloud/continuation/benchmark-curator-DEV-admission-01/upstream/SG')/('01'if cid.endswith('01')else'09')/'xschem'
        names=('ota_5t','pseudo_res_c','bias_gen')if cid.endswith('01')else('dac_drive',)
        facts['source_symbol_interfaces']={name:xschem_declared_pins(read(native_root/(name+'.sym')))for name in names}
    else:
        facts=limited_json(raw)
    devices=facts.get('devices',facts.get('components'))
    assert (len(devices),sum(len(d['terminals'])for d in devices))==expected_counts[cid]
    path=OUT/(cid+'.expected.json')
    with path.open('x')as f:json.dump(facts,f,indent=2);f.write('\n')
    golden[cid]={'path':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'raw_source':source,'producer_fixture':item['producer_fixture']}
with (OUT/'SCHEMAS.json').open('x')as f:json.dump(schema_receipts,f,indent=2);f.write('\n')
record={'frozen_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'independent eight-fixture literal source oracle; no production implementation read/imported before this freeze','raw_fixture_count':8,'golden':golden,'schema_evidence':str(OUT/'SCHEMAS.json'),'schema_evidence_sha256':hashlib.sha256((OUT/'SCHEMAS.json').read_bytes()).hexdigest(),'checked_inputs':checked,'oracle_implementation_sha256':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()for p in (ROOT/'tests/round7/source_oracle').glob('*.py')},'production_modules_imported':[m for m in sys.modules if m=='n2s' or m.startswith('n2s.')],'coordinates_policy':'original ASC geometry lives only under reviewer_private; neither original ASC nor private ledger is provided to production adapter','execution':{'generation':0,'native':0,'simulation':0,'reserve_read':0}}
assert record['production_modules_imported']==[]
with (OUT/'EXPECTED_FREEZE.json').open('x')as f:json.dump(record,f,indent=2);f.write('\n')
print(json.dumps({'frozen':record['frozen_at_utc'],'cases':list(golden),'inputs_checked':len(checked),'production_modules_imported':[]},indent=2))
