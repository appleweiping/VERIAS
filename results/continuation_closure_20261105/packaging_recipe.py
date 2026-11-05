"""Archive completed evidence only. Never invokes project code, EDA or a scorer."""
from pathlib import Path
import datetime,hashlib,json,shutil

ROOT=Path('/workspace/Netlist2Schematic');EXT=Path('/workspace/n2s-cloud/continuation')
OUT=Path(__file__).parent;PACKAGE=OUT/'package_v4'
DIRECTORIES={
 'A110': ['caption-resume-prep-01','caption-independent-review-A110-01','caption-A110-actual-01',
          'caption-A110-actual-control-01','source-oracle-A110-actual-review-01','astra-A110-actual-review-01',
          'root-A110-actual-approval-01','root-A110-acceptance-01'],
 'A111': ['layout-executor-A111-preparation-01','layout-executor-A111-implementation-01',
          'score-A111-actual-execution-01','score-A111-actual-01','score-independent-review-A111-01',
          'root-A111-replay-registration-01','root-A111-actual-approval-01','root-A111-acceptance-release-01'],
 'A113': ['source-adapter-A113-approval-01','source-adapter-A113-preflight-01','source-adapter-A113-preflight-02',
          'source-adapter-prep-sol-01','source-oracle-A113-01','root-A113-source-acceptance-01']}
COMMON_FILES=['FREEZE.json','COMMON_SOURCE_FILES.json','A110_PREFLIGHT.json']
ATTRIBUTION=['ADMISSION.md','ADMISSION_RECEIPT.json','CASE_LEDGER.json','REFERENCE_MAPPING.json',
             'FUTURE_DEV_INPUT_SCOPES.json','LICENSE_SCOPES.json','SOURCE_SUPPORT_MATRIX.json',
             'INTEGRITY_CHECK.json','COUNT_CORRECTION.json','FINAL_SOURCE_INVENTORY.json','SEAL.json']
SOURCE_FILES=['src/n2s/font_ink.py','src/n2s/realize.py','probe/m3/designer_search.py','probe/m3/drawing.py',
              'scripts/r4_run_designer.py','scripts/run_align_review.py','src/n2s/source_contract.py','src/n2s/source_adapters.py',
              'tests/round7/test_line_gap_device_text.py','tests/round7/test_actual_direction_score.py',
              'tests/round7/test_source_contract_a113.py','tests/round7/test_source_adapters_a113.py',
              'tests/round7/source_oracle/__init__.py','tests/round7/source_oracle/asc.py',
              'tests/round7/source_oracle/literal.py','tests/round7/source_oracle/test_a113_source_oracle.py']
DESIGNS=['LINE_CLEARANCE_CAPTION_DESIGN.md','ACTUAL_ORIENTATION_SCORE_DESIGN.md','SOURCE_ADAPTER_CONTRACT_DESIGN.md']

def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def excluded(path):
    if any(p in ('__pycache__','reviewer_private','.git','.venv','extracted')for p in path.parts):return 'cache/private/original asset directory'
    if path.suffix.lower()in ('.pyc','.pyo','.asy','.exe','.dll','.so','.dylib','.msi','.zip','.tar','.gz','.7z','.whl','.pem','.key','.pfx'):
        return 'restricted asset/binary/archive/cache type'
    if path.name.lower()in ('.env','credentials','credentials.json','secrets.json','id_rsa','id_ed25519'):
        return 'private credential filename'
    return None

PACKAGE.mkdir(exist_ok=False)
history_path=ROOT/'results/layout_history_20261105/COPY_MANIFEST.json'
history=json.loads(history_path.read_text());history_by_sha={}
for row in history['files']:
    history_by_sha.setdefault(row['sha256'],row)
selected=[];exclusions=[]
def add(source,target,category,expected_sha=None):
    source=Path(source);reason=excluded(source)
    if reason:exclusions.append({'source_path':str(source),'reason':reason});return
    if not source.is_file():raise FileNotFoundError(source)
    h=digest(source)
    if expected_sha and expected_sha!=h:raise ValueError('bound source changed: '+str(source))
    selected.append({'source_path':str(source),'proposed_path':str(target),'sha256':h,
                     'bytes':source.stat().st_size,'category':category})
for stage,dirs in DIRECTORIES.items():
    for name in dirs:
        for source in sorted((EXT/name).rglob('*')):
            if source.is_file():add(source,Path('evidence')/stage/name/source.relative_to(EXT/name),stage)
common=EXT/'root-common-freeze-A110-A111-01'
for name in COMMON_FILES:add(common/name,Path('evidence/common_freeze')/name,'common_freeze')
for name in ATTRIBUTION:add(EXT/'benchmark-curator-resume-01'/name,Path('evidence/A113/source_admission')/name,'source_attribution')
for name in ['RECEIPT.json','rank1.connectivity.json','rank3.connectivity.json']:
    add(EXT/'ltspice-coordinate-free-03'/name,Path('evidence/A113/coordinate_free_inputs')/name,'coordinate_free_source_facts')
add(EXT/'benchmark-design-astra-01/PROTOCOL_FROZEN_v1.md',Path('evidence/A113/source_admission/PROTOCOL_FROZEN_v1.md'),'source_protocol')
add(EXT/'ltspice-source-closure-01/analysis/OFFICIAL_IV_STATIC_EXTRACTION_02.json',
    Path('evidence/A113/source_admission/OFFICIAL_IV_STATIC_EXTRACTION_02.json'),'restricted_asset_provenance_only')
frozen={str(Path(row['path']).relative_to(ROOT)):row for row in json.loads((common/'COMMON_SOURCE_FILES.json').read_text())
        if Path(row['path']).is_relative_to(ROOT)}
for name in SOURCE_FILES:
    row=frozen[name];add(row['snapshot'],Path('frozen_source')/name,'accepted_source_snapshot',row['sha256'])
for name in DESIGNS:add(ROOT/'refine-logs/continuation-20261104'/name,Path('designs')/name,'approved_design')
promotion=json.loads((EXT/'score-independent-review-A111-01/PORTABLE_TEST_PROMOTION.json').read_text())
add(promotion['path'],Path('frozen_source/tests/round7')/Path(promotion['path']).name,'portable_negative_tests',promotion['sha256'])
add(ROOT/'tests/round7/source_oracle/README.md',Path('frozen_source/tests/round7/source_oracle/README.md'),'oracle_instructions')

copied=[];references=[];local_by_sha={}
for row in selected:
    h=row['sha256']
    if h in history_by_sha:
        old=history_by_sha[h];target=ROOT/'results/layout_history_20261105'/old['path']
        assert target.is_file()and digest(target)==h
        references.append({**row,'reference_kind':'existing_repository_history','reference_path':str(target.relative_to(ROOT))})
    elif h in local_by_sha:
        references.append({**row,'reference_kind':'package_content_alias','reference_path':local_by_sha[h]})
    else:
        dest=PACKAGE/row['proposed_path'];dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(row['source_path'],dest);assert digest(dest)==h
        copied.append({**row,'path':row['proposed_path']});local_by_sha[h]=row['proposed_path']

ledger=json.loads((EXT/'benchmark-curator-resume-01/CASE_LEDGER.json').read_text())
ids={'AG_DEV_01','AG_DEV_02','MICK_DEV_01','MICK_DEV_03','SG_DEV_01','SG_DEV_09','CI2N_DEV_01','CI2N_DEV_08'}
restore={'status':'original external fixtures are intentionally not copied; no relocated execution was tested',
         'cases':[{k:c[k]for k in ('case_id','release_repo','release_commit','source_identity','source')}
                  for c in ledger['cases']if c['case_id']in ids],
         'official_ltspice_assets':{'receipt':'evidence/A113/source_admission/OFFICIAL_IV_STATIC_EXTRACTION_02.json',
            'copied_assets':False,'reason':'Official whole-software terms do not establish isolated ASY/library/executable redistribution rights.'},
         'oracle_restoration':'Restore all hash-bound inputs in EXPECTED_FREEZE.json or prepare a separately reviewed path relocation; N2S_SOURCE_ORACLE_DIR changes only the evidence directory, not historical absolute input paths.'}
(PACKAGE/'RESTORATION_INPUTS.json').write_text(json.dumps(restore,indent=2)+'\n')
(PACKAGE/'README.md').write_text('''# A110/A111/A113 completed evidence archive

This is an external, byte-verified archival package prepared for root review.
It is not a validation rerun or a fully portable/replayable release. No repository
file, scorer, normalizer, generator or native process was changed or executed by
packaging. Copying into the proposed repository directory remains a later step.

| Work | Recorded acceptance and limits |
| --- | --- |
| A110 | One caption-only derivative; exact allowed XML changes, source/native22/88 and five observed boundary terminals pass. Source remains NOT_DECLARED. Actual pixel review and root acceptance are included; original22 crossings/layout limits remain. |
| A111 | One four-view archived scoring pass, accepted against the actual retained orientation. Earlier reports and corrected bound-count wording are retained. This does not adopt historical selections or clear their caption failures. |
| A113 | Six full sources78/252 and two limited sources22/60 pass bounded source-fact checks. Independent41-test oracle and123 executor/frontend tests retain separate scopes. No producer/native/simulation result is claimed. |

COPY_MANIFEST.json lists every original selected path, byte count and SHA256.
Its references resolve duplicate content through the existing
results/layout_history_20261105 archive or a canonical payload within this package.
Those history directories are not copied again. SHA256SUMS covers the copied
payload; metadata files are separately listed in COPY_MANIFEST.json.

Frozen source snapshots and tests are archival evidence. Historical command and
artifact files retain their original absolute paths. They have not been rewritten
to pretend that a relocated command works. A113's small literal tests can run
offline, but its eight-case oracle requires all external fixtures and licensed
dependencies to be restored and hash-checked. A missing-fixture skip is not a
passing eight-case audit. RESTORATION_INPUTS.json identifies the exact source
repositories, commits, paths and hashes; RESTORATION.md explains the limits.

Original source/reference assets remain subject to their recorded rights.
LICENSE_SCOPES.json and source provenance remain authoritative: AG/Mick source
redistribution is unresolved; CI2N graphic rights/original publications are
unresolved; SG's release and selected upstream source record Apache2 attribution.
Derived oracle facts can contain literal source excerpts and remain local review
evidence. This archive does not authorize public publication of those excerpts.
No original reference images, private ASC coordinate ledgers, extracted ADI ASYs,
ADI model libraries/installers/executables, credentials or environment secrets
are included. The official IV extraction JSON is provenance metadata only.
''')
(PACKAGE/'RESTORATION.md').write_text('''# Source restoration and relocation limits

No network retrieval, native execution or relocated replay was performed for this
package. Use RESTORATION_INPUTS.json and the preserved CASE_LEDGER/FUTURE_DEV_INPUT_SCOPES
records to identify each exact repository commit and source-relative path.
Retrieve only the eight admitted records; this is not authorization to inspect
reserve/TEST material or select replacements. Preserve bytes and compare SHA256
against the recorded source hash before using any restored file.

For a licensed local checkout, the conceptual source operation is:

```text
git -C <licensed-checkout> show <recorded-commit>:<recorded-source-path>
```

Save into a new restoration directory and compare the recorded checksum; do not
overwrite the historical source evidence. Obtain required AG port lists, SG
source symbols and the original Mick ASC from the same pinned provenance. Their
complete required path/hash list is in the unchanged oracle EXPECTED_FREEZE.json.
The included coordinate-free Mick manifests and source goldens are not proof that
an original native application was executed.

The Mick audit also requires three original ASY files. Its official IV4.23l
package source URL, package hash, exact embedded asset names and asset hashes are
preserved in OFFICIAL_IV_STATIC_EXTRACTION_02.json. The package was originally
statically inspected without running the installer. Whole-software terms do not
establish permission to redistribute isolated assets, so the ASY files, model
library, executable and installer are excluded. Restore privately under applicable
terms, or leave that original-source dependency explicitly unavailable. Do not
replace it with present-day symbols/models and claim an unchanged source audit.

N2S_SOURCE_ORACLE_DIR selects the directory containing the unchanged frozen oracle
manifest. That manifest intentionally retains absolute historical source paths.
Using a new filesystem therefore needs either restoration of those paths or a
separately reviewed relocation layer that preserves all content hashes. No such
relocation layer was implemented or tested here. Existing source-only unit tests
and completed historical receipts keep their own narrower evidence scopes.
''')
shutil.copyfile(__file__,PACKAGE/'packaging_recipe.py')
metadata={name:{'bytes':(PACKAGE/name).stat().st_size,'sha256':digest(PACKAGE/name)}
          for name in ('README.md','RESTORATION.md','RESTORATION_INPUTS.json','packaging_recipe.py')}
manifest={'created_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'scope':'completed A110/A111/A113 evidence, exact byte-preserving external archive; not validation rerun',
 'proposed_repository_directory':'results/continuation_closure_20261105',
 'previous_history_manifest':str(history_path.relative_to(ROOT)),
 'previous_history_manifest_sha256':digest(history_path),
 'previous_history_payload_count':len(history['files']),
 'directories_selected':DIRECTORIES,'selected_logical_file_count':len(selected),
 'copied_payload_count':len(copied),'copied_payload_bytes':sum(r['bytes']for r in copied),
 'reference_count':len(references),'excluded_count':len(exclusions),
 'files':copied,'references':references,'excluded':exclusions,'metadata_files':metadata,
 'not_copied':['original DEV .cir/.asc/JSON/SG raw files outside selected evidence; exact paths/hashes in source_admission and oracle freeze',
               'original ASC coordinates in source-oracle-A113-01/reviewer_private',
               'all extracted ADI ASY/model/library/installer assets and native executables',
               'original official reference images and any credentials or environment files',
               'all previously copied layout_history_20261105 directories; duplicate payloads reference that archive'],
 'A111_acceptance':'included root-A111-acceptance-release-01/ACCEPTANCE.json with FINAL_ACTUAL_REVIEW_v2 and BOUND_RECORD_COUNT_CORRECTION',
 'relocation_status':'Not tested as a relocated replay. Historical absolute paths retained; external original fixtures and licensed dependencies require restoration.',
 'execution':{'repository_writes':0,'scoring':0,'normalization':0,'generation':0,'native_invocations':0}}
(PACKAGE/'COPY_MANIFEST.json').write_text(json.dumps(manifest,indent=2)+'\n')
(PACKAGE/'SHA256SUMS').write_text(''.join(r['sha256']+'  '+r['path']+'\n'for r in copied))
(OUT/'PACKAGE_PLAN.json').write_text(json.dumps(manifest,indent=2)+'\n')
print(json.dumps({k:manifest[k]for k in ('selected_logical_file_count','copied_payload_count','copied_payload_bytes','reference_count','excluded_count','proposed_repository_directory')},indent=2))
