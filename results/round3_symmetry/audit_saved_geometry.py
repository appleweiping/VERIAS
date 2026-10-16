import json
import sys
from pathlib import Path

from n2s.drawio import read_drawio
from n2s.search import arrangement_context
from scripts.run_align_deepseek import load_item


def geometry(sch, a, b):
    ia, ib = (sch.insts['dev_' + x] for x in (a, b))
    axis2 = ia.x + ia.sym.w / 2 + ib.x + ib.sym.w / 2
    pinsa = {ia.pin_map.get(r, r): ia.pin_xy(r) for r in ia.sym.pins}
    pinsb = {ib.pin_map.get(r, r): ib.pin_xy(r) for r in ib.sym.pins}
    errors = {r: [pinsa[r][0] + pinsb[r][0] - axis2, pinsa[r][1] - pinsb[r][1]]
              for r in pinsa.keys() & pinsb.keys()}
    return {'pair': [a, b], 'boxes': [ia.bbox(), ib.bbox()], 'axis2': axis2,
            'flipH': [ia.flipH, ib.flipH], 'flipV': [ia.flipV, ib.flipV],
            'symbols': [ia.sym.name, ib.sym.name], 'pins': [pinsa, pinsb],
            'pin_reflection_errors': errors,
            'mirrored': ia.y == ib.y and ia.flipH != ib.flipH and
                        all(e == [0, 0] for e in errors.values())}


if __name__ == '__main__':
    base, out = map(Path, sys.argv[1:3])
    records = []
    for entry in json.loads((base / 'manifest.json').read_text())['items']:
        item = load_item(base / 'inputs' / entry['file'])
        ctx = arrangement_context(item)
        by = ctx.by
        paths = sorted((base / 'artifacts').glob(entry['id'] + '__*__s0.drawio'))
        for path in paths:
            sch = read_drawio(path.read_text())
            pairs = []
            for tier, ps in [('hard', ctx.pc.hard), ('soft', ctx.pc.soft)]:
                for a, b in ps:
                    g = geometry(sch, a, b)
                    g.update(tier=tier, models=[str(by[a].model), str(by[b].model)],
                             params=[by[a].params_raw, by[b].params_raw],
                             matching_attributes=(str(by[a].model) == str(by[b].model)
                                                  and by[a].params_raw == by[b].params_raw))
                    pairs.append(g)
            records.append({'id': entry['id'], 'file': str(path), 'pairs': pairs,
                            'axis_groups': ctx.groups})
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(records, indent=2, default=str))
    for r in records:
        if any(not p['mirrored'] for p in r['pairs']) or r['id'] == 'al_five_transistor_ota':
            print(Path(r['file']).name, [(p['pair'], p['tier'], p['mirrored'], p['matching_attributes'],
                                         p['boxes'], p['flipH']) for p in r['pairs']])
