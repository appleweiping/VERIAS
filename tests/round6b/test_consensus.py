"""Round 6b (v2): consensus (minimum-Bayes-risk) choice among independent sample drawings."""
from n2s.designer_fidelity import Layout
from n2s.engineer.consensus import consensus_pick, drawing_similarity


def _lay(pos):
    return Layout(centers=dict(pos), kinds={k: "nmos" for k in pos})


def test_the_sample_the_others_agree_with_wins():
    base = {"m1": (0, 0), "m2": (100, 0), "m3": (0, 100), "m4": (100, 100)}
    near = {"m1": (0, 0), "m2": (110, 0), "m3": (0, 100), "m4": (100, 110)}       # same arrangement, nudged
    odd = {"m1": (0, 100), "m2": (0, 0), "m3": (100, 100), "m4": (100, 0)}        # rows and columns swapped
    lays = {0: _lay(odd), 1: _lay(base), 2: _lay(near)}
    best, util = consensus_pick(lays, {})
    assert best in (1, 2) and util[0] < min(util[1], util[2])


def test_similarity_is_symmetric_and_one_for_identical():
    a = _lay({"m1": (0, 0), "m2": (100, 0), "m3": (50, 100)})
    b = _lay({"m1": (0, 100), "m2": (100, 0), "m3": (50, 50)})
    assert abs(drawing_similarity(a, a, {}) - 1.0) < 1e-9
    assert abs(drawing_similarity(a, b, {}) - drawing_similarity(b, a, {})) < 1e-9


def test_single_sample_and_tiebreak():
    lay = _lay({"m1": (0, 0), "m2": (100, 0)})
    assert consensus_pick({5: lay}, {}) == (5, {5: 1.0})
    best, _ = consensus_pick({1: lay, 2: _lay({"m1": (0, 0), "m2": (100, 0)})}, {}, tiebreak={1: 3.0, 2: 1.0})
    assert best == 2
