"""Read-only post-run analysis; never modifies frozen runtime or chooses candidates."""
import argparse
import json
import statistics as st
from collections import Counter
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument('out')
a = ap.parse_args()
root = Path(a.out)
m = json.loads((root / 'manifest.json').read_text())
rows = [json.loads(s) for s in (root / 'results.jsonl').read_text().splitlines()]
by = {(r['id'], r['method'], r['seed_block']): r for r in rows}
plans = {p.stem: json.loads(p.read_text()) for p in (root / 'plans').glob('*.json')}
summary = {'manifest_sha256': m['manifest_sha256'], 'primary': {}, 'dev_repeats': {},
           'proposal_audit': [], 'paired_trace': [], 'execution_budget_counts': [], 'failures': [], 'cost': {}}
for method in m['methods']:
    rs = [r for r in rows if r['method'] == method and r['seed_block'] == 0]
    good = [r for r in rs if r.get('verified')]
    v = {'rows': len(rs), 'planned': 12, 'verified': len(good),
         'visible_full': sum(r.get('visible_full') is True for r in rs)}
    for key in ('X', 'Lw', 'J', 'B', 'WL', 'area', 'wall_total', 'n_eval'):
        population = rs if key in ('wall_total', 'n_eval') else good
        nums = [r[key] for r in population if isinstance(r.get(key), (int, float))]
        if nums:
            v[key] = {'mean': st.mean(nums), 'median': st.median(nums), 'n': len(nums),
                      'population': 'all executed rows' if key in ('wall_total', 'n_eval') else 'verified rows only'}
    summary['primary'][method] = v
for entry in m['items']:
    cid = entry['id']
    row = by.get((cid, 'anchor_v3', 0), {})
    p = root / 'artifacts' / f'{cid}__anchor_v3__s0.candidates.json'
    trace = json.loads(p.read_text()) if p.exists() else []
    seen, unique, sources = set(), [], Counter()
    for c in trace:
        key = (c['placement_hash'], tuple(c['labels']))
        if key not in seen:
            unique.append(c)
            sources[c['source']] += 1
        seen.add(key)
    ancestry = []
    selected = next((c for c in trace if c.get('selected')), None)
    selected_record = selected
    index = {c['index']: c for c in trace}
    while selected is not None:
        ancestry.append(selected['source'])
        selected = index.get(selected['parent'])
    control_keys = set()
    for method in m['methods']:
        if method == 'anchor_v3':
            continue
        cp = root / 'artifacts' / f'{cid}__{method}__s0.candidates.json'
        if cp.exists():
            for c in json.loads(cp.read_text()):
                control_keys.add((c['placement_hash'], tuple(c['labels'])))
    raw = plans.get(cid, {}).get('plan') or {}
    llm_unique = [c for c in unique if c['source'].startswith('llm')]
    summary['proposal_audit'].append({
        'id': cid, 'status': plans.get(cid, {}).get('status'), 'slot_count': row.get('proposal_slots'),
        'raw_arrangement_count': int(bool(raw.get('primary'))) + len(raw.get('alternatives') or []),
        'raw_blocks': len(raw.get('blocks') or []),
        'validated_repairs': plans.get(cid, {}).get('repairs'),
        'requested_pair_edits': row.get('requested_pair_edits'),
        'eval_rows': len(trace), 'unique_placement_label_candidates': len(unique),
        'source_counts_after_dedup': dict(sources), 'selected_ancestry': ancestry,
        'selected_record': selected_record,
        'llm_source_unique_candidates': len(llm_unique),
        'candidates_with_pair_edits': sum(bool(c.get('pair_edits')) for c in trace),
        'llm_candidates_with_pair_edits': sum(bool(c.get('pair_edits')) for c in llm_unique),
        'actual_pair_edit_sets': sorted(set(json.dumps(c.get('pair_edits', []), sort_keys=True) for c in trace)),
        'llm_source_novel_vs_union_four_controls': sum((c['placement_hash'], tuple(c['labels'])) not in control_keys for c in llm_unique),
        'selected_from_llm': any(s.startswith('llm') for s in ancestry),
        'tie_fired': row.get('tie_fired'), 'direction_mirrored': row.get('dir_mirrored'),
        'duplicate_refills': row.get('n_refill_dup'), 'short_refills': row.get('n_refill_short'),
        'duplicate_evaluations': row.get('n_dup_eval'), 'n_computed_engine': row.get('n_computed_engine')})
    for method in m['methods']:
        if method == 'anchor_v3':
            continue
        ctrl = by.get((cid, method, 0), {})
        keys = ('J', 'X', 'Lw', 'B', 'WL', 'area', 'arr_source', 'stage', 'arr_best_J', 'prelabel_best_J',
                'label_moves', 'label_rollbacks', 'tie_fired', 'dir_mirrored', 'n_refill_dup', 'n_refill_short')
        summary['paired_trace'].append({
            'id': cid, 'control': method,
            'delta_J': row['J'] - ctrl['J'] if row.get('verified') and ctrl.get('verified') else None,
            'same_final_placement': bool(row.get('pl_hash')) and row.get('pl_hash') == ctrl.get('pl_hash'),
            'same_final_drawing': bool(row.get('draw_hash')) and row.get('draw_hash') == ctrl.get('draw_hash'),
            'llm': {k: row.get(k) for k in keys}, 'control_row': {k: ctrl.get(k) for k in keys}})
for method in m['methods']:
    if method == 'anchor_v3':
        continue
    pairs = []
    for cid in m['dev_ids']:
        deltas = []
        for seed in (0, 100):
            llm, ctrl = by.get((cid, 'anchor_v3', seed), {}), by.get((cid, method, seed), {})
            if llm.get('verified') and ctrl.get('verified'):
                deltas.append(llm['J'] - ctrl['J'])
        pairs.append({'id': cid, 'delta_J_by_seed': deltas,
                      'both_seeds_verified': len(deltas) == 2,
                      'mean_delta_J': st.mean(deltas) if len(deltas) == 2 else None})
    summary['dev_repeats'][method] = pairs
for entry in m['items']:
    cid = entry['id']
    for seed in [0] + ([100] if cid in m['dev_ids'] else []):
        pools = {}
        for method in m['methods']:
            cp = root / 'artifacts' / f'{cid}__{method}__s{seed}.candidates.json'
            if not cp.exists():
                continue
            unique, seen = [], set()
            for c in json.loads(cp.read_text()):
                key = (c['placement_hash'], tuple(c['labels']))
                if key not in seen:
                    unique.append(c)
                    seen.add(key)
            pools[method] = unique
        if len(pools) != len(m['methods']):
            continue
        counts = {}
        for method, pool in pools.items():
            r = by.get((cid, method, seed), {})
            counts[method] = {'unique_total': len(pool), 'n_eval': r.get('n_eval'),
                              'n_eval_arr': r.get('n_eval_arr'), 'n_eval_move': r.get('n_eval_move'),
                              'n_eval_label': r.get('n_eval_label'), 'n_computed_engine': r.get('n_computed_engine')}
        summary['execution_budget_counts'].append({'id': cid, 'seed_block': seed, 'arms': counts})
for r in rows:
    if r.get('verified'):
        continue
    cp = root / 'artifacts' / f"{r['id']}__{r['method']}__s{r['seed_block']}.candidates.json"
    trace = json.loads(cp.read_text()) if cp.exists() else []
    summary['failures'].append({
        'id': r['id'], 'method': r['method'], 'seed_block': r['seed_block'],
        'final_issues': r.get('issue_details'), 'final_error': r.get('error'),
        'candidate_count': len(trace), 'verified_candidates': sum(c.get('verified') is True for c in trace),
        'candidate_issue_counts': dict(Counter(c.get('issues') for c in trace)),
        'exact_bound': r.get('exact_bound'), 'exact_attr': r.get('exact_attr')})
live = [p for p in plans.values() if p.get('live_calls')]
ni = sum(p.get('usage', {}).get('in', 0) for p in live)
no = sum(p.get('usage', {}).get('out', 0) for p in live)
summary['cost'] = {'new_live_calls': sum(p.get('live_calls', 0) for p in live),
                   'cached_responses': sum(p.get('cached') is True for p in plans.values()),
                   'task_including_invalid_v1': {'actual_calls': 14, 'input_tokens': 17402, 'output_tokens': 5373, 'v1_calls': 12, 'v2_new_calls': 2},
                   'provider_versions_missing': sum(not p.get('response_model') for p in plans.values()),
                   'new_tokens_in': ni, 'new_tokens_out': no,
                   'response_models_new': dict(Counter(p.get('response_model') for p in live)),
                   'current_flash_usd_possible_bounds': [(ni*.003+no*.6)/1e6, (ni*.3+no*1.2)/1e6],
                   'price_source': 'https://api-docs.deepseek.com/quick_start/pricing/',
                   'price_note': 'Current Flash cache-hit/offpeak through cache-miss/peak bounds; not an invoice. Legacy disk-cache records are not new billed usage.'}
summary['comparison_limits'] = [
    'Same representation, input evidence, budgets and eligibility; proposal generators explore different subsets, not an exhaustive identical decision-space search.',
    'The twin mixture is fixed prox+beam+part; c_proxy/c_beam/c_level are separately reported controls, not selected post hoc per case.',
    'Soft symmetry controls condition only on model add/drop counts, never copy its selected pairs; default-rule diagnostic is entirely independent.',
    'A non-LLM selected ancestry does not prove zero model influence: model direction and semantic tie breaking may still affect the chosen drawing.',
    'Novelty relative to the union of four control pools is a diagnostic, not a budget-matched quality comparison.',
    'Ten exact-cache responses have no saved provider version; two fresh responses identify deepseek-flash. Requested alias deepseek-chat is common.',
    'Dev seeds reuse the same per-circuit model response; this tests search-seed stability, not model-sampling stability.'
    , 'Actual evaluation and unique-candidate counts differ under common caps; primary counts are reported without post-hoc re-selection. An independently labelled DEV4 supplement uses retained real pools and original selection at a count-only common prefix.',
    'The frozen Pool.add_arr pre-filter omitted the soft constraint fingerprint. The only plan with valid soft edits (high_speed_comparator) lost these edits through duplicate refill. Validation acceptance did not guarantee constraint consumption. This defect is preserved in the primary results and fixed only in a separate development replay.',
    'Quality means condition on verified rows; runtime/evaluation means include every executed row, including failed SC-filter cases.'
]
(root / 'ANALYSIS.json').write_text(json.dumps(summary, indent=2))
print(json.dumps(summary, indent=2))
