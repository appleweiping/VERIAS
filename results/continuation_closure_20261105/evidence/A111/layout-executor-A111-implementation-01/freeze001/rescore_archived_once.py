"""A111's sole four-candidate accepted-view pass. Requires a later root GO.

No run_designer_method, routing, placement proposal, body redraw, native tool or
benchmark runner is called. Existing input files remain read-only.
"""
from pathlib import Path
import argparse
import copy
import hashlib
import json
import sys
import time
import xml.etree.ElementTree as ET
from types import SimpleNamespace as NS

ROOT = Path('/workspace/Netlist2Schematic')
ARCHIVE = Path('/workspace/n2s-cloud/continuation/layout-A105-pilot-01')
CANDIDATES = ARCHIVE / 'output/cdb_lfa_comparator_not_clocked'
HERE = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def dump(path, value):
    with Path(path).open('x') as f:
        json.dump(value, f, indent=2, default=repr)
        f.write('\n')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--authorization', required=True, type=Path)
    ap.add_argument('--out', required=True, type=Path)
    args = ap.parse_args()
    auth = json.loads(args.authorization.read_text())
    if auth.get('decision') != 'GO_A111_ONCE_ONLY_RESCORE':
        ap.error('This pass requires root GO_A111_ONCE_ONLY_RESCORE')
    if auth.get('preflight_sha256') != sha(HERE / 'PREFLIGHT.json'):
        ap.error('Root authorization must bind this preflight')
    for rec in json.loads((HERE / 'PREFLIGHT.json').read_text())['owned_files']:
        if sha(rec['path']) != rec['sha256']:
            ap.error('A111 source changed after preflight: ' + rec['path'])
    # Root supplies the eventual common freeze, including concurrent owners.
    if not auth.get('common_source_files'):
        ap.error('Root authorization must include common_source_files path/sha256 records')
    for rec in auth['common_source_files']:
        if sha(rec['path']) != rec['sha256']:
            ap.error('Common source freeze changed: ' + rec['path'])
    originals = json.loads((CANDIDATES / 'candidates.json').read_text())
    if [r['idx'] for r in originals] != [0, 1, 2, 3]:
        ap.error('The authorized four-candidate inventory changed')
    for r in originals:
        if sha(CANDIDATES / f"cand_{r['idx']:03d}.drawio") != r['sha256']:
            ap.error('An archived candidate changed')
    # A single global marker survives even if output selection changes. If an
    # interrupted invocation exists, it is evidence to adjudicate, not a retry.
    dump(HERE / 'ARCHIVE_PASS_STARTED.json', {'authorization': str(args.authorization),
         'authorization_sha256': sha(args.authorization), 'started_unix': time.time(), 'out': str(args.out)})
    args.out.mkdir(parents=True, exist_ok=False)
    sys.path[:0] = [str(ROOT), str(ROOT / 'src'), str(ROOT / 'scripts')]
    from n2s.align_inputs import load_prepared
    from n2s.config import profile
    from n2s.drawio import read_drawio
    from n2s.intent import Intent
    from probe.m3.designer_search import DesignerPool, compile_intent
    from probe.m3.search import Evaluator
    from probe.m3.unique_search import UniqueBudget
    from scripts.r4_run_designer import build_arm
    prior = json.loads((CANDIDATES / 'search.json').read_text())
    meta, = json.loads((ARCHIVE / 'INPUTS.json').read_text())['pairs']
    source = load_prepared(meta)
    ctx, cfg, _, _ = build_arm({'id': meta['id'], 'circuit': source}, 'rules+r5+r7', 0,
                               infer_undeclared_terminal_stage=True)
    intent = Intent(**prior['intent'])
    pool = DesignerPool(ctx, cfg, Evaluator(), 'A111-archive-only', UniqueBudget(target=4),
                        intent, compile_intent(ctx, intent)['direction'],
                        direction_frame='resolved_actual', execution_config=profile('r3'))
    pool.selection, pool.conventions = prior['selection_profile'], 'r5'
    cands = []
    for r in originals:
        text = (CANDIDATES / f"cand_{r['idx']:03d}.drawio").read_text()
        metrics = {k: copy.deepcopy(v) for k, v in r.items()
                   if k not in ('idx', 'source', 'stage', 'parent', 'labels', 'sha256', 'DCO')}
        cands.append(NS(idx=r['idx'], source=r['source'], labels=frozenset(r['labels']),
                        m=metrics, ev=NS(sch=read_drawio(text, ET.fromstring(text).find('diagram').get('name', 'read')),
                                       text=text, m=metrics)))
    pool.cands = cands
    results = []
    for r, c in zip(originals, cands):
        dump(args.out / f'{c.idx:03d}.STARTED.json', {'idx': c.idx, 'raw_sha256': r['sha256']})
        started = time.perf_counter()
        try:
            view = pool.accepted_view(c)  # exactly one new resolution per candidate
            rec = {'idx': c.idx, 'status': 'FAILED' if view.error else 'SUCCESS', 'error': view.error,
                   'archived_raw_sha256': r['sha256'], 'serialized_raw_sha256': view.raw_sha256,
                   'accepted_sha256': view.sha256, 'normalization': view.decision,
                   'old_DCO': r['DCO'], 'accepted_metrics': view.metrics, 'accepted_DCO': view.dco}
            if not view.error:
                with (args.out / f'{c.idx:03d}.accepted.drawio').open('x') as f:
                    f.write(view.text)
        except Exception as exc:
            rec = {'idx': c.idx, 'status': 'FAILED', 'error': f'{type(exc).__name__}: {exc}'}
        rec['seconds'] = time.perf_counter() - started
        dump(args.out / f'{c.idx:03d}.RESULT.json', rec)
        results.append(rec)
    # Ranking consumes the already cached views; it cannot create more trials.
    for c, rec in zip(cands, results):
        if rec['status'] == 'SUCCESS':
            rec['accepted_key'] = pool.key(c)
    chosen = pool.select_designer().idx if all(r['status'] == 'SUCCESS' for r in results) else None
    dump(args.out / 'RESULTS.json', {'results': results, 'diagnostic_selected_idx': chosen,
         'historical_selected_idx': prior['selected_idx'], 'selection_not_adopted': True,
         'direction_stats': pool.direction_stats, 'generation': 0, 'routing': 0, 'native': 0,
         'budget_scope': 'one saved accepted view per each of four existing archived candidates; no retry'})
    for r in originals:
        assert sha(CANDIDATES / f"cand_{r['idx']:03d}.drawio") == r['sha256']


if __name__ == '__main__':
    main()
