"""Independent post-freeze symmetry development replay; saved plans, no API."""
import concurrent.futures
import hashlib
import json
import sys
import time
from pathlib import Path


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def pair_geometry(sch, pair):
    a, b = [sch.insts['dev_' + n] for n in pair]
    axis2 = a.x + a.sym.w / 2 + b.x + b.sym.w / 2
    pa = {a.pin_map.get(r, r): a.pin_xy(r) for r in a.sym.pins}
    pb = {b.pin_map.get(r, r): b.pin_xy(r) for r in b.sym.pins}
    violations = []
    if a.y != b.y:
        violations.append('different_row')
    if a.flipH == b.flipH or a.flipV != b.flipV:
        violations.append('orientation_not_mirrored')
    if pa.keys() != pb.keys():
        violations.append('different_drawn_pin_roles')
    for r in pa.keys() & pb.keys():
        if pa[r][0] + pb[r][0] != axis2 or pa[r][1] != pb[r][1]:
            violations.append('pin_not_reflected:' + r)
    return {'pair': pair, 'axis2': axis2, 'boxes': [a.bbox(), b.bbox()],
            'flipH': [a.flipH, b.flipH], 'pins': [pa, pb], 'violations': violations}


def symmetry_geometry(ctx, actual):
    pairs = [pair_geometry(actual, p) for p in ctx.pc.hard]
    bypair = {tuple(p['pair']): p for p in pairs}
    axis_errors = []
    # Supporting seed trees may overlap, but the recognizer intentionally keeps
    # different stage axes separate. Audit the actual assigned axis groups.
    for gi, group in enumerate(ctx.groups):
        stages = {}
        for pair in group:
            key = tuple(sorted(pair))
            if key in bypair:
                stage = ctx.h.stage_of[key[0]]
                stages.setdefault(stage, []).append(bypair[key])
        for stage, members in stages.items():
            if len({p['axis2'] for p in members}) > 1:
                axis_errors.append({'axis_group': gi, 'stage': stage,
                                    'pairs': [p['pair'] for p in members], 'reason': 'different_axis_within_stage'})
    return {'pairs': pairs, 'axis_groups': ctx.groups, 'axis_violations': axis_errors,
            'verified': not axis_errors and all(not p['violations'] for p in pairs)}


def job(args):
    source, out, name, method = args
    from scripts.run_align_deepseek import load_item
    from n2s.search import arrangement_context, run_arrangement
    from n2s.drawio import read_drawio
    from n2s.pipeline import evaluate
    from n2s.config import profile
    from n2s.render import to_svg, to_png
    from probe.m3.agent import validate_plan
    from probe.m3.context import build_ctx
    from probe.m3.config import ProbeConfig
    source, out = Path(source), Path(out)
    item = load_item(source / 'inputs' / (name + '.sp'))
    cid = item['id']
    ctx = arrangement_context(item)
    oldctx = build_ctx(item, ProbeConfig(production=False), craw=True)
    planpath = source / 'plans' / (cid + '.json')
    record = json.loads(planpath.read_text())
    validated = validate_plan(record['plan'], ctx)
    stem = out / 'artifacts' / f'{cid}__{method}__s0'
    stem.parent.mkdir(parents=True, exist_ok=True)
    before = {'stages': {s: list(oldctx.h.units[s].devices) for s in oldctx.h.stage_ids},
              'hard': oldctx.pc.hard, 'soft': oldctx.pc.soft}
    after = {'stages': {s: list(ctx.h.units[s].devices) for s in ctx.h.stage_ids},
             'hard': ctx.pc.hard, 'soft': ctx.pc.soft, 'protected': ctx.pc.protected,
             'evidence': ctx.pc.evidence, 'plan_status': validated.status, 'repairs': validated.repairs,
             'plan_arrangements': len(validated.arrangements)}
    (stem.with_suffix('.constraints.json')).write_text(json.dumps({'before': before, 'after': after}, indent=2))
    start = time.monotonic()
    row = run_arrangement(item, method=method, seed_block=0, plan_record=record,
                          artifact_stem=stem, context=ctx)
    actual = read_drawio(stem.with_suffix('.drawio').read_text())
    certificate = evaluate(item['circuit'], actual, cfg=profile('r3'))
    symmetry = symmetry_geometry(ctx, actual)
    stem.with_suffix('.symmetry.json').write_text(json.dumps(symmetry, indent=2))
    stem.with_suffix('.certificate.json').write_text(json.dumps(certificate, indent=2, default=str))
    stem.with_suffix('.svg').write_text(to_svg(actual))
    stem.with_suffix('.png').write_bytes(to_png(actual, scale=1))
    trace = json.loads(stem.with_suffix('.candidates.json').read_text())
    row.update(id=cid, method=method, elapsed=time.monotonic() - start,
               actual_api_calls=0, original_plan_sha256=sha(planpath),
               original_input_sha256=sha(source / 'inputs' / (name + '.sp')),
               plan_validation=after, selected_sources=[r['source'] for r in trace if r['selected']],
               symmetry_verified=symmetry['verified'], saved_file_verified=certificate['verified'],
               purpose='Post-freeze symmetry mechanism replay; not primary benchmark or held-out evidence')
    stem.with_suffix('.json').write_text(json.dumps(row, indent=2, default=str))
    return row


if __name__ == '__main__':
    source, out = map(Path, sys.argv[1:3])
    out.mkdir(parents=True, exist_ok=True)
    root = Path.cwd()
    files = [p for d in ('src', 'probe') for p in (root / d).rglob('*.py')]
    (out / 'runtime_hashes.json').write_text(json.dumps({str(p.relative_to(root)): sha(p) for p in sorted(files)}, indent=2))
    jobs = [(source, out, n, m) for n in ('telescopic_ota', 'high_speed_comparator')
            for m in ('anchor_v3', 'anchor_v3_twinE')]
    with concurrent.futures.ProcessPoolExecutor(max_workers=2) as executor:
        for row in executor.map(job, jobs):
            with (out / 'results.jsonl').open('a') as stream:
                stream.write(json.dumps(row, default=str) + '\n')
            print(row['id'], row['method'], row['verified'], row['symmetry_verified'], row['J'], flush=True)
