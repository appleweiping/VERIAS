from pathlib import Path
import json
from n2s.align_inputs import load_prepared
m=json.loads(Path('results/align_review_20261104/cases/cdb_lfa_comparator_not_clocked/source/prepared_metadata.original.json').read_text())
c=load_prepared(m)
print(c.meta.keys())
