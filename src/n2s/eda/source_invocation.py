"""Invocation-category fidelity for explicitly adopted original-source profiles.

Callers opt in only after validating their finite source/schema authority. This
is separate from shared typed graph fidelity and intentional PDK adaptations.
It reads normally parsed Device.letter fields; instance spelling never supplies
a missing category, and name-map restoration cannot authorize another category.
"""
from collections import Counter, defaultdict
from ..spice.grammar import TYPED_LETTERS
from ..spice.numbers import CASE_SENSITIVE


def compare_source_invocations(source, actual):
    fold = str if source.dialect in CASE_SENSITIVE else str.lower
    expected, observed = defaultdict(list), defaultdict(list)
    for d in source.devices:expected[fold(d.name)].append(d)
    for d in actual.devices:observed[fold(d.name)].append(d)
    issues, unsupported, count = [], False, 0
    source_counts, actual_counts = Counter(), Counter()
    for key in sorted(set(expected) | set(observed)):
        left, right = expected[key], observed[key]
        if len(left) != 1 or len(right) != 1:
            issues.append({'device': key, 'source_count': len(left), 'actual_count': len(right)})
            continue
        want, got = left[0], right[0]
        a = str(getattr(want, 'letter', '') or '').upper()
        b = str(getattr(got, 'letter', '') or '').upper()
        count += 1
        source_counts[a or 'unknown'] += 1;actual_counts[b or 'unknown'] += 1
        if a not in TYPED_LETTERS:
            unsupported = True
            issues.append({'device': want.name, 'source_letter': a or None, 'actual_letter': b or None,
                           'code': 'SourceInvocationUnavailable'})
        elif b != a:
            issues.append({'device': want.name, 'source_letter': a, 'actual_letter': b or None})
    return {'schema': 'n2s.source-invocations.v1',
            'status': 'unsupported' if unsupported else 'failed' if issues else 'passed',
            'devices_compared': count, 'source_categories': dict(source_counts),
            'actual_categories': dict(actual_counts), 'issues': issues,
            'meaning': 'Normalized source/actual Device.letter; no category inferred from the instance name or copied into actual data.'}
