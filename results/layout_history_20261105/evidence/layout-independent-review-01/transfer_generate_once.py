from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import time
import traceback

from n2s.drawio import read_drawio, to_drawio
from n2s.intent import axis_halves
from n2s.junctions import write_presentation
from n2s.netlist import parse_netlist
from n2s.reverify import reverify
from probe.m3.designer_search import DesignerPool, compile_intent, vertical_stage_relations, _conv_wanted
from probe.m3.place import make_state
from probe.m3.search import Evaluator
from probe.m3.unique_search import UniqueBudget, arrangement_input_key
from r4_run_designer import build_arm
from verify_align_ngspice import verify_saved_drawing, required_structural_checks_passed
import cairosvg

OUT = Path(__file__).resolve().parent
RUN = OUT / 'transfer_first_candidate'
RUN.mkdir(exist_ok=False)
freeze = json.loads((OUT / 'TRANSFER_FREEZE.json').read_text())
assert json.loads((OUT / 'TRANSFER_PREFLIGHT_v2.json').read_text())['passed']
source = Path(freeze['source_path'])
assert sha256(source.read_bytes()).hexdigest() == freeze['source_sha256']
guard = json.loads(Path('/workspace/n2s-cloud/continuation/layout-A105-guard-02/FREEZE.json').read_text())
code_hashes = {f: sha256((Path('/workspace/Netlist2Schematic') / f).read_bytes()).hexdigest()
               for f in guard['current_guard_sha256']}
assert code_hashes == guard['current_guard_sha256']
protocol = {'source_sha256': freeze['source_sha256'], 'guard_source_sha256': code_hashes,
            'candidate': 'first_compiled_intent_once', 'seed': 0, 'max_attempts': 1,
            'target_unique': 1, 'max_generation_seconds': 180, 'routing_heuristic': 'bbox',
            'further_candidates_or_source_tuning_authorized': False,
            'same_saved_native_and_display_gates': True,
            'post_selection_body_redraw': False}
(RUN / 'PROTOCOL.json').write_text(json.dumps(protocol, indent=2) + '\n')
c = parse_netlist(source.read_text(), name='independent_transfer', profile='r3', dialect='spice', file=str(source))
ctx, cfg, intent, options = build_arm({'id': 'independent_transfer', 'circuit': c},
                                     infer_undeclared_terminal_stage=True)
cfg = replace(cfg, tree_heuristic='bbox')
comp = compile_intent(ctx, intent)
first = comp['arrangements'][0]
assert first.source == 'intent_stack'
if cfg.branch_cols:
    ctx._r7_vrel = vertical_stage_relations(ctx, intent)
if cfg.keep_halves:
    ctx._r7_halves = axis_halves(intent, ctx.c)
budget = UniqueBudget(target=1, max_attempts=1, max_seconds=180)
pool = DesignerPool(ctx, cfg, Evaluator(), 'independent_transfer', budget, intent, comp['direction'])
pool.selection = 'review_wired'
pool.conventions = 'r5'
ctx._draw_deadline = pool.t0 + 180
started = time.perf_counter()
result = {'protocol': protocol, 'source_context': ctx._r7_terminal_stage_report,
          'intent': json.loads(intent.to_json()), 'compile_report': comp['report'], 'candidate_source': first.source}
try:
    labels = comp['labels']
    conv = _conv_wanted(cfg, ctx, comp)
    candidate = pool.propose(lambda: make_state(ctx, first, comp['pairs'], 0, ctx.cache, cfg,
                                               free=labels, conv=conv),
                             ('arr', arrangement_input_key(first, comp['pairs'], 0), tuple(sorted(labels)), 'single'),
                             labels=labels, source=first.source, stage='arr')
    result['generation_wall_seconds'] = time.perf_counter() - started
    result['actual_attempts'] = pool.attempts
    result['n_unique'] = len(pool.cands)
    result['stop_reason'] = pool.stop_reason
    if candidate is None:
        raise RuntimeError('The one registered candidate produced no saved result; no retry is permitted.')
    result['candidate_metrics'] = candidate.m
    raw = RUN / 'candidate.drawio'
    raw.write_text(to_drawio(candidate.ev.sch))
    result['candidate_sha256'] = sha256(raw.read_bytes()).hexdigest()
    result['candidate_reverified'] = reverify(raw.read_text(), source=c).verified
    delivered = RUN / 'schematic.drawio'
    result['presentation'] = write_presentation(c, read_drawio(raw.read_text(), scene=True), delivered)
    result['final_reverified'] = reverify(delivered.read_text(), source=c).verified
    result['final_sha256'] = sha256(delivered.read_bytes()).hexdigest()
    cairosvg.svg2png(url=str(delivered.with_suffix('.svg')), write_to=str(delivered.with_suffix('.png')),
                    output_width=2200, background_color='white')
    native = verify_saved_drawing(c, delivered, source_deck=source.read_text(), top=c.name,
                                  out_dir=RUN / 'native')
    result['native_required_passed'] = required_structural_checks_passed(native)
    result['native_summary'] = {k: native.get(k, {}).get('status') for k in
                                ['drawing', 'native', 'native_artifact', 'structure', 'name_bound', 'ports',
                                 'pin_fidelity', 'inferred_native_boundary']}
    result['native_pin_fidelity'] = native.get('pin_fidelity')
    result['completed'] = True
except Exception as exc:
    result.update(completed=False, error=f'{type(exc).__name__}: {exc}', traceback=traceback.format_exc())
finally:
    result['actual_attempts'] = pool.attempts
    result['n_unique'] = len(pool.cands)
    result['total_wall_seconds'] = time.perf_counter() - started
    result['source_bytes_unchanged'] = sha256(source.read_bytes()).hexdigest() == freeze['source_sha256']
    result['code_bytes_unchanged'] = all(sha256((Path('/workspace/Netlist2Schematic') / f).read_bytes()).hexdigest() == h
                                         for f, h in code_hashes.items())
    (RUN / 'RESULT.json').write_text(json.dumps(result, indent=2, default=str) + '\n')
print(json.dumps({k: v for k, v in result.items() if k not in ['intent', 'source_context', 'presentation',
                                                            'native_pin_fidelity']}, indent=2, default=str))
