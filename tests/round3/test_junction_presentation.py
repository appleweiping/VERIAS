from n2s.drawio import read_drawio, to_drawio
from n2s.junctions import annotate_junctions, junction_report
from n2s.netlist import parse_netlist
from n2s.schematic import Inst, Schematic, Wire
from n2s.symbols import Symbol


def test_bare_crossing_is_never_joined_even_if_metadata_names_match():
    c = parse_netlist('R1 n a 1k\nR2 n b 1k\nR3 n c 1k\n.end', profile='r3', title=False)
    sch = Schematic('cross', wires=[Wire('n', [(-60, 0), (60, 0)]), Wire('n', [(0, -60), (0, 60)])])
    out, report = annotate_junctions(c, sch)
    assert not out.dots and not report['added_names']
    assert out.wires == sch.wires


def test_real_t_has_dot_and_one_original_name_without_replacing_wires():
    c = parse_netlist('R1 node a 1k\nR2 node b 1k\nR3 node c 1k\n.end', profile='r3', title=False)
    sch = Schematic('t', wires=[Wire('node', [(-80, 0), (80, 0)]), Wire('node', [(0, 0), (0, 80)])])
    out, report = annotate_junctions(c, sch)
    assert len(report['added_dots']) == len(report['added_names']) == 1
    assert out.wires == sch.wires and not sch.dots
    reread = read_drawio(to_drawio(out, writer='object'))
    assert junction_report(reread)['all_branches_marked']
    assert [i.label for i in reread.insts.values() if i.role == 'netlabel'] == ['node']
    again, second = annotate_junctions(c, reread)
    assert not second['added_names'] and not second['added_dots']


def test_conflicting_wire_names_are_reported_not_silently_repaired():
    c = parse_netlist('R1 a b 1k\n.end', profile='r3', title=False)
    sch = Schematic('bad', wires=[Wire('a', [(-80, 0), (80, 0)]), Wire('b', [(0, 0), (0, 80)])])
    out, report = annotate_junctions(c, sch)
    assert not out.dots and not report['after']['all_branches_marked']


def test_pin_at_interior_crossing_is_a_real_connection_and_needs_dot():
    c = parse_netlist('R1 n a 1k\nR2 n b 1k\nR3 n c 1k\n.end', profile='r3', title=False)
    sch = Schematic('cross', wires=[Wire('n', [(-60, 0), (60, 0)]), Wire('n', [(0, -60), (0, 60)])])
    sch.add(Inst('label', Symbol('netlabel_20', 20, 10, {'t': (0, 10)}), 0, -10,
                 role='netlabel', label='n', net='n'))
    out, report = annotate_junctions(c, sch)
    assert len(report['added_dots']) == 1 and not report['added_names']
    assert junction_report(out)['all_branches_marked']
