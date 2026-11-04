"""Finish only the new validation package after the post05 review exists."""
from pathlib import Path
import argparse
import hashlib
import json
import shutil
import subprocess
import sys

BASE=Path('/workspace/n2s-cloud/continuation')
REPO=Path('/workspace/Netlist2Schematic')


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage',type=Path,required=True)
    parser.add_argument('--dest',type=Path,required=True)
    a=parser.parse_args();stage=a.stage
    if a.dest.exists():raise RuntimeError('Destination already exists; no historical delivery overwritten')
    review=REPO/'refine-logs/continuation-20261104/POST05_CAPTION_INDEPENDENT_REVIEW.json'
    if not review.is_file():raise RuntimeError('Post05 independent receipt not yet available')
    shutil.copyfile(BASE/'validation_package_replay.py',stage/'replay_commands.py')
    shutil.copyfile(BASE/'validation_package_verify.py',stage/'verify_package.py')
    shutil.copyfile(__file__,stage/'finalize_evidence.py')
    archives=json.loads((stage/'ARCHIVES.json').read_text())['archives']
    members=json.loads((stage/'MEMBERS.json').read_text())['files']
    final=json.loads((stage/'continuation/final-regression-05/FINAL.json').read_text())
    assert final['status']=='passed' and final['source_changes_during_run']=={}
    boundary=json.loads((stage/'POST05_SOURCE_BOUNDARY.json').read_text())
    delta=REPO/'src/n2s/realize.py'
    assert sha(delta)=='0b868a30ae175e06fa399f2f61bba3aa65574afd16e708d0c31d9fc60e4e319b'
    index={
        'schema':'n2s.continuation-validation.v1',
        'scope':'Selected current-contract validation plus preserved historical failures and bounded actual-file witnesses',
        'whole_historical_suite_green_claim':False,
        'final05':{'raw':'continuation/final-regression-05/FINAL.json',
                   'start_snapshot':'continuation/final-regression-05/START_SNAPSHOT.json',
                   'commands':'continuation/final-regression-05/STAGES.json',
                   'source_changes_during_run':{},'same_recorded_python_snapshot':True,
                   'core':{'passed':999,'skipped':7,'xpassed':1,'returncode':0},
                   'extended':{'passed':1569,'skipped':30,'returncode':0},
                   'note':'Stages overlap in scope; do not add them as a unique-test total. Snapshot covers Python files in src/probe/scripts/tests.'},
        'historical':{
            'unified02':{'path':'continuation/unified-regression-02','passed':2199,'failed':142,'errors':2,'skipped':69,'xpassed':1,'status':'failed'},
            'final03':{'path':'continuation/final-regression-03/INTERRUPTED.json','status':'intentionally_interrupted_not_acceptance'},
            'final04':{'path':'continuation/final-regression-04/FINAL.json','status':'review_required',
                       'core':{'passed':998,'failed':1,'skipped':7,'xpassed':1},
                       'extended':{'passed':1560,'failed':6,'skipped':30},
                       'recorded_python_snapshot_changed':True,
                       'original_disposition':'dispositions/REGRESSION04_DISPOSITION.json',
                       'later_alias_closure':'bounded_native_source_evidence.tar.gz: continuation/native-authorized-alias-delivery-01/RECEIPT.json',
                       'note':'The raw04 disposition still says alias repair pending at that time; final05 and the later alias receipts close it without rewriting raw04.'}},
        'post05':{'source_boundary':'POST05_SOURCE_BOUNDARY.json','source_changes_since05':boundary['changes_since05'],
                  'scope':'Separate caption-only producer/derived-artifact validation; broad05 is not relabeled as run on this later code',
                  'targeted_passed':64,'targeted_skipped':0,'actual_pages':14,'actual_native_devices':76,'actual_ordered_roles':254,
                  'independent_targeted_passed':8,'independent_targeted_skipped':0,
                  'pins_wires_body_attributes_unchanged':True,'rerouting':False,'numeric_campaign_added':False,
                  'archive':'post05_caption_followup.tar.gz','independent_review_sha256':sha(review),
                  'review_scope':'Independent agent / same-family provisional; see the preserved actual receipt'},
        'startup':'continuation/startup-final-check-02.log',
        'original_preservation':'dispositions/FINAL_SOURCE_PRESERVATION.json',
        'archives':archives,
        'selected_payload':{'files':len(members),'uncompressed_bytes':sum(r['bytes'] for r in members),
                            'archive_members':sum(a['files'] for a in archives)},
        'integrity':{'member_manifest':'MEMBERS.json','explicit_selection_and_exclusions':'SOURCE_SELECTION.json',
                     'delivery_hashes':'SHA256SUMS.json','secret_review':'SECRET_SCAN.json','archive_limit_bytes':100_000_000,
                     'symlinks_dereferenced':False,'raw_selected_capture_bytes_modified':False},
        'limits':['Whole final49, PDK/model and NSX artifact packages are linked by their own repository receipts, not duplicated here.',
                  'Absolute capture paths remain provenance; MEMBERS maps the selected original paths to portable payload members.',
                  'Some referenced external files and omitted raster views are intentionally not copied; exact omissions/selection are listed.',
                  'This is evidence packaging, not a new test/model/layout campaign or a new original-PDK readiness claim.'],
    }
    (stage/'INDEX.json').write_text(json.dumps(index,indent=2)+'\n')
    archive_rows='\n'.join(f"| `{r['path']}` | {r['files']} | {r['uncompressed_bytes']:,} | {r['bytes']:,} |" for r in archives)
    (stage/'README.md').write_text(f'''# Continuation validation — 2026-11-04

This package preserves selected validation evidence and the earlier failures that led to it. It does **not** claim that the entire historical repository test suite is green. No tests, simulations, source repairs or model bindings were performed by this packager.

| Recorded run | Result | Source boundary |
| --- | --- | --- |
| Final05 core | **999 passed, 7 skipped, 1 XPASS** | Return 0; recorded Python snapshot unchanged |
| Final05 extended | **1569 passed, 30 skipped** | Return 0; same recorded snapshot |
| Unified02 whole-repository audit | 2199 passed, **142 failed, 2 errors**, 69 skipped, 1 XPASS | Historical raw audit; retained unchanged |
| Final03 | **Intentionally interrupted** | No acceptance result inferred from its partial log |
| Final04 core / extended | **1 / 6 failures** | Raw result and one source change during the run remain recorded |
| Post05 caption followup | **64 targeted passed, 0 skipped**; actual 14-page saved/native check, 76 devices / 254 ordered roles | Separate later source and artifact receipt |

The core and extended scopes overlap; these are not a combined unique-test total. Final05's `FINAL.json` records `source_changes_during_run={{}}`. Its original snapshot covers Python files under `src`, `probe`, `scripts` and `tests`, not every file on the machine. `POST05_SOURCE_BOUNDARY.json` separately proves the later change to `src/n2s/realize.py` plus the new caption test file; all other recorded Python files match. Broad Final05 was **not** rerun or relabeled after that display-only change.

The caption derivative moves only the existing `vbiasn` text anchor from x=278.6 to x=244.4. Its saved pins, wires, body geometry and electrical attributes match across all 14 pages, with no routing/search or numerical campaign. The exact before-parent subset, changed saved document, actual native bundle, source/diff, 64-case JUnit and independent provisional review with 8 checks are in the separate post05 archive. Two explicitly selected raster witnesses (the 26,400-byte detail crop and 79,305-byte independent before-view) total 105,705 bytes; other raster/presentation copies are omitted.

## Files and archives

Start with [INDEX.json](INDEX.json), the unchanged [Final05 raw result](continuation/final-regression-05/FINAL.json), and [exact original commands](continuation/final-regression-05/STAGES.json). Core and extended logs/XML, all available run snapshots, raw04 dispositions, interrupted03 and Unified02 failure inventory/log/XML are directly browsable. The historical raw04 disposition is a time-specific receipt: its pending alias item is closed by the later actual-file alias evidence and Final05, rather than edited away.

| Archive | Files | Uncompressed bytes | Compressed bytes |
| --- | ---: | ---: | ---: |
{archive_rows}

Every archive is below 100,000,000 bytes. [MEMBERS.json](MEMBERS.json) records each original path, portable member, byte count, SHA256 and selection reason. [SOURCE_SELECTION.json](SOURCE_SELECTION.json) lists the explicit roots/files and exclusions. Only regular files are archived; symlinks are excluded rather than followed. Caches, compiled binaries, existing archives and redundant raster/presentation files are omitted. Selected raw bytes are unchanged. Full final49, authentic PDK/model and NSX packages are deliberately not copied here.

`bounded_native_source_evidence.tar.gz` contains actual saved code-body/comment-only-format/ground/alias/K witnesses, independent replays, selected original language-context counterexamples and the latest alias closure. `hierarchy_controls_and_contracts.tar.gz` retains the original hierarchy counterexample, actual SC bench controls, geometry repair, and documented I5/I6/I8 migrations. These receipts keep their actual scope and source hashes; independent agent reviews are same-family/provisional where marked.

The latest owner alias receipt and precise ASAP7 note are also durable at `../../refine-logs/continuation-20261104/NATIVE_AUTHORIZED_ALIAS_FINAL_RECEIPT.json` and `ASAP7_AVAILABILITY_NOTE.json`. The public same-name ASAP7 r1p7 candidate exists, but the original r1p3 include bytes remain unbound; this package makes no model-substitution or original-PDK simulation claim. M1's independently packaged current positive remains at `../open_pdk_review_20261104/CURRENT_SOURCE_NATIVE_CLOSURE.json`.

## Integrity and reproduction

From this directory, verify all delivery files and all archive members without executing their contents:

```bash
python verify_package.py
```

`SECRET_SCAN.json` records zero unresolved sensitive-field findings. Two fixed-hash matches were manually reviewed as nonsecrets: parent-authorization prose and an archived source-code `Bearer ` prefix plus a variable, without any key value. No environment dump, credential file or response cache is included. This is a bounded content review of the selected payload, not a claim about excluded external directories.

For a fresh run of the captured command scopes, initialize the project's documented cloud/tool environment from the checkout and print the plan first:

```bash
source scripts/cloud/env.sh
source scripts/cloud/eda-env.sh
source scripts/cloud/pdk-env.sh
.venv/bin/python results/continuation_validation_20261104/replay_commands.py --repo "$PWD" --out /tmp/n2s-validation-fresh
```

Add `--execute` to run into that new, nonexisting output directory. `--require-recorded-source` additionally refuses to execute if the supplied checkout differs from the recorded05 Python snapshot. The helper preserves the recorded test selection, maps only the original checkout/output prefixes and interpreter, and records actual arguments, source differences and results. It does not reconstruct an older checkout or promise the old totals on newer code. The unchanged original driver and core script are preserved as evidence. Tool/PDK-symbol prerequisites and any new skips must be evaluated from the new run; package verification itself needs no EDA tools or network.
''')
    # Verification plans only: this must not rerun the expensive acceptance suite.
    plan=subprocess.run([sys.executable,str(stage/'replay_commands.py'),'--repo',str(REPO),
                         '--out','/tmp/n2s-validation-plan-only'],capture_output=True,text=True,check=True)
    (stage/'REPLAY_PLAN.json').write_text(plan.stdout)
    manifest={'scope':'Every delivered regular file except this checksum manifest itself',
              'files':[{'path':str(p.relative_to(stage)),'bytes':p.stat().st_size,'sha256':sha(p)}
                       for p in sorted(stage.rglob('*')) if p.is_file() and p.name!='SHA256SUMS.json']}
    (stage/'SHA256SUMS.json').write_text(json.dumps(manifest,indent=2)+'\n')
    verified=subprocess.run([sys.executable,str(stage/'verify_package.py')],capture_output=True,text=True,check=True)
    print(verified.stdout)
    shutil.copytree(stage,a.dest)
    print(json.dumps({'destination':str(a.dest),'files':len(manifest['files'])+1,
                      'total_bytes':sum(p.stat().st_size for p in a.dest.rglob('*') if p.is_file()),
                      'archives':archives,'post05_boundary':boundary['changes_since05']},indent=2))


if __name__=='__main__':main()
