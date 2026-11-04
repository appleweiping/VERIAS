"""Reapply the data-only gate update to the preserved134-page checkpoint."""
from pathlib import Path
import argparse,json,shutil,subprocess,sys,re
ap=argparse.ArgumentParser();ap.add_argument('--repo',type=Path,required=True);ap.add_argument('--package',type=Path,default=Path(__file__).resolve().parents[1]);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();base=a.package.resolve();out=a.out.resolve();assert not out.exists(),'Use a fresh output directory'
def ignore(directory,names):
 return [n for n in names if n=='__pycache__' or n.endswith(('.pyc','.pyo')) or n.startswith('.~lock.') or re.fullmatch(r'ALIGN_55_Review-\d+_\d+\.(png|jpg)',n) or re.fullmatch(r'lu.*\.tmp',n)]
shutil.copytree(base,out,ignore=ignore)
for n in ['ALIGN_55_Review.pptx','SLIDE_MANIFEST.json','CASE_INDEX.json']:shutil.copyfile(base/'evidence/delivery-v1-134'/n,out/n)
case=out/'cases/cdb_pm_gate_driver_dldo';stage=out/'recomposition-inputs';pilot=stage/'pilot';delivery=stage/'delivery';pilot.mkdir(parents=True);(delivery/'positive').mkdir(parents=True)
for ext in ['drawio','svg','png']:shutil.copyfile(case/'generated'/('schematic.'+ext),pilot/('schematic.'+ext))
shutil.copyfile(case/'reports/layout_REPORT.json',pilot/'REPORT.json')
for f in (case/'selection-lineage').iterdir():
 if f.is_file():shutil.copyfile(f,pilot/f.name)
for src,dst in [('DELIVERY.json','DELIVERY.json'),('supplemental_report.json','positive/supplemental_report.json'),('final_tests.xml','tests.xml')]:shutil.copyfile(case/'reports'/src,delivery/dst)
shutil.copytree(case/'native/current-saved-export',delivery/'positive/native')
m=json.loads((case/'reports/accepted_manifest.original.json').read_text());meta=m['pairs'][0];shutil.copyfile(case/'source/normalized.sp',stage/'normalized.sp');shutil.copyfile(case/'source/supplemental_normalization_trace.original.json',stage/'trace.json');shutil.copyfile(out/'inputs/context/gate_driver_official_schema_v1.json',stage/'schema.json');meta['normalized_path']=str(stage/'normalized.sp');meta['trace_path']=str(stage/'trace.json');meta['registry_context']['descriptor_path']=str(stage/'schema.json');(delivery/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
subprocess.run([sys.executable,'-B',str(base/'reproduction/gate_driver_delivery_update.py'),'--package',str(out),'--pilot',str(pilot),'--delivery',str(delivery)],cwd=a.repo,check=True)
print(out/'ALIGN_55_Review.pptx')
