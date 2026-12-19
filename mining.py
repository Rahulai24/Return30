"""Compare level-wise counting with a weighted, recursive FP-tree.

All records contain one outcome item and six other categorical items.
An eligible rule has at most two conditions and predicts an early return.
"""
from collections import Counter, defaultdict
from itertools import combinations
from math import ceil

EARLY = "Return in under 30 days"
LIMITS = {"support": 0.01, "confidence": 0.15, "lift": 1.3, "max_items": 3}

def basket(row):
    count = int(row['number_inpatient'])
    return tuple(sorted([
        'No prior stays' if not count else '1–2 prior stays' if count <= 2 else '3+ prior stays',
        'Diabetes medication' if row['diabetesMed'] == 'Yes' else 'No diabetes medication',
        'Diabetes drug change' if row['change'] == 'Ch' else 'No diabetes drug change',
        'Age ' + row['age'][1:-1].replace('-', '–') + ' (upper limit excluded)',
        '7+ diagnoses' if int(row['number_diagnoses']) >= 7 else 'Up to 6 diagnoses',
        '19+ medications' if int(row['num_medications']) >= 19 else 'Up to 18 medications',
        EARLY if row['readmitted'] == '<30' else 'Other outcome'
    ]))

def apriori(rows, minimum, depth):
    """Only count a candidate if all of its immediate subsets are frequent."""
    result = {}
    level = {()}
    for size in range(1, depth + 1):
        candidates = {group for row in rows for group in combinations(row, size)}
        eligible = {c for c in candidates if all(p in level for p in combinations(c, size - 1))}
        counts = Counter(c for row in rows for c in combinations(row, size) if c in eligible)
        level = {c for c in counts if counts[c] >= minimum}
        result.update({c: counts[c] for c in level})
        if not level:
            break
    return result

def fp_growth(rows, minimum, depth):
    """Each prefix node stores its count and children. Mine conditional paths recursively."""
    found = {}
    def project(paths, suffix):
        freq = Counter()
        for path, weight in paths:
            for item in path:
                freq[item] += weight
        tree = {}
        headers = defaultdict(list)
        for path, weight in paths:
            branch = tree
            prefix = ()
            for key in sorted((i for i in path if freq[i] >= minimum), key=lambda i: (-freq[i],i)):
                if key not in branch:
                    branch[key] = [0, {}]
                    headers[key].append((prefix, branch[key]))
                node = branch[key]
                node[0] += weight
                prefix += (key,)
                branch = node[1]
        for key, nodes in headers.items():
            group = suffix + (key,)
            found[tuple(sorted(group))] = sum(node[0] for _,node in nodes)
            if len(group) < depth:
                project([(p,n[0]) for p,n in nodes if p], group)
    project([(row,1) for row in rows], ())
    return found

def compare(visits):
    rows = [basket(row) for row in visits]
    n = len(rows)
    args = (rows, ceil(n * LIMITS['support']), LIMITS['max_items'])
    first = apriori(*args)
    second = fp_growth(*args)
    if first != second:
        raise ValueError("The two sets of frequent patterns disagree.")
    rules = []
    for items, joint in first.items():
        if EARLY not in items or len(items) == 1:
            continue
        condition = tuple(item for item in items if item != EARLY)
        size = first[condition]
        confidence = joint / size
        lift = confidence / (first[(EARLY,)] / n)
        if confidence >= LIMITS['confidence'] and lift >= LIMITS['lift']:
            rules.append(dict(items=list(condition), matches=size, early=joint,
                              support=joint/n, confidence=confidence, lift=lift))
    rules.sort(key=lambda r: (-r['lift'], -r['matches'],r['items']))
    return dict(rules=rules, patterns=len(first), agreed=True, limits=LIMITS)
