"""Offline scientific controls; no model promotion or application answer rewriting."""
from collections import Counter, defaultdict
import random


def normalize(text):
    return ' '.join(str(text).casefold().split()).strip(' \t\r\n.,!?;:\"\'`“”‘’')


def historical_cdvqa_sample(rows, per_type=50, seed=42):
    """Exact original evaluation notebook selection, independent of input ordering."""
    if len({r['question_id'] for r in rows}) != len(rows):
        raise ValueError('Duplicate question IDs')
    groups = defaultdict(list)
    for row in rows:
        groups[row['question_type']].append(row)
    if len(groups) != 8 or per_type < 1:
        raise ValueError('Expected eight question types and a positive sample count')
    result = []
    for kind in sorted(groups):
        candidates = sorted(groups[kind], key=lambda r: r['question_id'])
        random.Random(f'{seed}:{kind}').shuffle(candidates)
        if len(candidates) < per_type:
            raise ValueError('Insufficient questions in type: ' + kind)
        result.extend(candidates[:per_type])
    random.Random(seed).shuffle(result)
    return result


def opposing_questions(rows):
    """Find exact question texts with contradictory unambiguous binary references.

    Selection is exploratory, never an independent accuracy estimate.
    """
    groups = defaultdict(lambda: defaultdict(list))
    for row in rows:
        refs = {normalize(v) for v in row['references']}
        if len(refs) == 1 and refs <= {'yes', 'no'}:
            groups[normalize(row['question'])][next(iter(refs))].append(row)
    return {q: labels for q, labels in groups.items() if set(labels) == {'yes', 'no'}}


def sensitivity_summary(rows):
    """Score originals only. Controls measure invariance, not invented truth."""
    ids = [(r['case_id'], r['variant']) for r in rows]
    if len(ids) != len(set(ids)):
        raise ValueError('Duplicate case/variant')
    original = {r['case_id']: r for r in rows if r['variant'] == 'original'}
    scored = [r for r in original.values() if r.get('references')]
    controls = defaultdict(list)
    for row in rows:
        if row['variant'] == 'original':
            continue
        if row['case_id'] not in original:
            raise ValueError('Control lacks original')
        controls[row['variant']].append(row)
    return {
        'original_count': len(original), 'scored_count': len(scored),
        'correct': sum(normalize(r['raw_answer']) in {normalize(v) for v in r['references']} for r in scored),
        'controls': {v: {'count': len(group), 'unchanged_answers': sum(
            normalize(r['raw_answer']) == normalize(original[r['case_id']]['raw_answer']) for r in group)}
            for v, group in controls.items()},
        'reference_distribution': dict(Counter(normalize(r['references'][0]) for r in scored)),
        'broad_accuracy_claim': False,
        'limitations': ['Exploratory matched-question selection is not representative sampling.',
                       'Control invariance does not by itself identify a causal mechanism.',
                       'Question-only input is outside the trained image-conditioned distribution.'],
    }
