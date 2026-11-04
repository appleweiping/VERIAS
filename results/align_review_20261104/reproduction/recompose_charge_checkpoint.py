"""Recompose CP143 from the committed136 checkpoint plus copied actual5-page data."""
from pathlib import Path
import argparse,json,shutil,subprocess,sys,re
ap=argparse.ArgumentParser();ap.add_argument('--repo',type=Path,required=True);ap.add_argument('--package',type=Path,default=Path(__file__).resolve().parents[1]);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();base=a.package.resolve();out=a.out.resolve();assert not out.exists(),'Use a fresh output directory'
def ignore(directory,names):return [n for n in names if n=='__pycache__' or n.endswith(('.pyc','.pyo')) or n.startswith('.~lock.') or re.fullmatch(r'lu.*\.tmp',n)]
shutil.copytree(base,out,ignore=ignore)
checkpoint=out/'evidence/delivery-v2-136'
for n in ['SLIDE_MANIFEST.json','CASE_INDEX.json']:shutil.copyfile(checkpoint/n,out/n)
# The exact precedingPPT is available from the recordedGitcommit, not regenerated.
with (out/'ALIGN_55_Review.pptx').open('wb') as handle:subprocess.run(['git','show','fa43af93a6ae6cdb596cc42c25cc10ae8db9911c:results/align_review_20261104/ALIGN_55_Review.pptx'],cwd=a.repo,stdout=handle,check=True)
case=out/'cases/cdb_pm_charge_pump';pilot=out/'recomposition-inputs-charge';pilot.mkdir()
shutil.copytree(case/'generated/pages',pilot/'pages');shutil.copytree(case/'native/delivered-hierarchy',pilot/'native');shutil.copytree(case/'reports/original-presentation-viewports',pilot/'presentation-viewports-02')
for name in ['REPORT.json','PIXEL_REVIEW.json','ACTUAL_ROOT_ANNOTATION_DELTA.json','ASTRA_SEMANTIC_REVIEW.json','ASTRA_SEMANTIC_REVIEW.md','ROOT_VISUAL_REVIEW.json']:
 if (case/'reports'/name).is_file():shutil.copyfile(case/'reports'/name,pilot/name)
r=json.loads((pilot/'REPORT.json').read_text());m=r['source_preparation'];shutil.copyfile(case/'source/normalized.sp',pilot/'normalized.sp');shutil.copyfile(case/'source/supplemental_normalization_trace.original.json',pilot/'trace.json');shutil.copyfile(out/'inputs/context/charge_pump_official_schema_v1.json',pilot/'schema.json');m.update(normalized_path=str(pilot/'normalized.sp'),trace_path=str(pilot/'trace.json'));m['registry_context'].update(descriptor_path=str(pilot/'schema.json'),authority_root=str(out/'inputs'));(pilot/'REPORT.json').write_text(json.dumps(r,indent=2)+'\n')
subprocess.run([sys.executable,'-B',str(base/'reproduction/charge_pump_delivery_update.py'),'--repo',str(a.repo.resolve()),'--package',str(out),'--pilot',str(pilot)],check=True)
print(out/'ALIGN_55_Review.pptx')
