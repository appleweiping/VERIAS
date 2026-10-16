"""Save and re-verify a presentation copy with branch dots and sparse node names."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(ROOT))

from n2s.drawio import read_drawio
from n2s.junctions import write_presentation
from n2s.netlist import parse_top


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('netlist', type=Path)
    p.add_argument('drawing', type=Path)
    p.add_argument('output', type=Path)
    p.add_argument('--top')
    p.add_argument('--dots-only', action='store_true')
    p.add_argument('--keep-route', action='store_true', help='Disable conservative common-source bus cleanup')
    a = p.parse_args()
    if a.output.resolve() == a.drawing.resolve() or a.output.exists():
        p.error('Use a new output path; preserve the original drawing and benchmark evidence.')
    c = parse_top(a.netlist.read_text(encoding='utf-8'), a.top or a.netlist.stem, profile='r3',
                  title=False, file=str(a.netlist), base_dir=a.netlist.parent)
    sch = read_drawio(a.drawing.read_text(encoding='utf-8'), scene=True)
    report = write_presentation(c, sch, a.output, straighten=not a.keep_route, names=not a.dots_only)
    after = report['after']
    report.update({'source_sha256': hashlib.sha256(a.netlist.read_bytes()).hexdigest(),
                   'original_sha256': hashlib.sha256(a.drawing.read_bytes()).hexdigest()})
    a.output.with_suffix('.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps({'verified': after['verified'], 'visible_full': after['visible_full'],
                      'dots_added': len(report['annotation']['added_dots']),
                      'names_added': report['annotation']['added_names'],
                      'names_skipped': report['annotation']['skipped_names'],
                      'presentation_ok': report['presentation_ok']}))
    if not report['presentation_ok']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
