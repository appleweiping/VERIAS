from pathlib import Path
import hashlib,json,subprocess,difflib
ROOT=Path('/workspace/Netlist2Schematic'); OUT=Path(__file__).parent
files=['src/n2s/intent.py','scripts/r4_run_designer.py','scripts/run_align_review.py','tests/round7/test_undeclared_terminal_stage.py']
added='''    terminal_nets = {net for d in far for net in ctx.by[d].pins.values()} - rails
    # Compensation passives can live in hierarchy relations rather than a stage.
    # Their real incidences must not disappear through a stage_of lookup.
    if any(d.name not in h.stage_of for net in terminal_nets for d, _ in on[net]):
        return decline("unclassified_terminal_stage_incidence")
'''
newhash={}; oldhash={};increment=[]
for file in files:
    current=(ROOT/file).read_text(); original=current
    if file.endswith('intent.py'):
        assert current.count(added)==1; original=current.replace(added,'')
    if file.startswith('tests/'):
        original=current.replace('"extra_link", "extra_passive_link", "broken_latch"','"extra_link", "broken_latch"').replace('''    elif change == "extra_passive_link":
        c.devices.append(Device("extra", "cap", {"p": "net13", "n": "net5"}))
''','')
    for folder,text in [('current_source',current),('reconstructed_pilot_source',original)]:
        p=OUT/folder/file;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text)
    newhash[file]=hashlib.sha256(current.encode()).hexdigest();oldhash[file]=hashlib.sha256(original.encode()).hexdigest()
    increment.extend(difflib.unified_diff(original.splitlines(True),current.splitlines(True),fromfile='pilot/'+file,tofile='guard02/'+file))
(OUT/'INCREMENTAL.diff').write_text(''.join(increment))
(OUT/'FREEZE.json').write_text(json.dumps({'current_guard_sha256':newhash,'reconstructed_pilot_sha256':oldhash,'reconstructed_pilot_note':'Exact source bytes reconstructed by removing only the recorded5line guard and its additional negative-test parameter/branch; original pilot files and results are unchanged. Original preflight report path was overwritten by current guard preflight; this record does not claim an original capture.','focused_check':'90 passed in 7.31s','new_search':False},indent=2)+'\n')
print(json.dumps(newhash,indent=2))
