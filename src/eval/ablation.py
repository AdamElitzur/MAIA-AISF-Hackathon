"""Paired accuracy and item-bootstrap intervals for matched ablation conditions."""

import argparse
import csv
import json
import math
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

from src.ablate.run import read_rows
from src.exp.ablation import PILOT


PLACEHOLDER = (('A1', 50), ('A2', 50), ('A3', 50))
GROUP_FIELDS = ('run_id', 'source_run_id', 'source', 'route', 'bench', 'model',
                'model_revision', 'split', 'sensitivity', 'hop_count', 'loop_count')
MASK_SHARERS = {('delete30', 30), ('underscore30', 30), *PLACEHOLDER}


def selector(row):
    return row['intervention'], row.get('param')


def interval(samples):
    ordered = sorted(samples)

    def quantile(probability):
        position = probability * (len(ordered) - 1)
        base = int(position)
        upper = min(base + 1, len(ordered) - 1)
        return ordered[base] + (position - base) * (ordered[upper] - ordered[base])

    return quantile(.025), quantile(.975)


def group_key(row):
    return tuple(row.get(field) for field in GROUP_FIELDS)


def pair_key(row):
    return row.get('item_id'), row.get('trace_id'), row.get('seed')


def exact_status(row):
    if row is None:
        return 'missing'
    status = row.get('status', 'invalid')
    if status == 'ok' and (type(row.get('correct')) is not bool
                           or row.get('token_preservation') != 'exact'):
        return 'unverified'
    return status


def summarize(rows, conditions, draws=2000, seed=0, expected=()):
    """Pair each trace and mask seed, then cluster all replicates by problem."""
    latest = {}
    for row in rows:
        if row.get('_invalid'):
            raise ValueError(row['_invalid'])
        if selector(row) not in conditions:
            continue
        key = (group_key(row), pair_key(row), selector(row))
        previous = latest.get(key)
        if previous and previous.get('evaluation_id') != row.get('evaluation_id'):
            raise ValueError('condition has conflicting evaluations; use separate run IDs')
        latest[key] = row

    groups = defaultdict(lambda: defaultdict(dict))
    for row in expected:
        if row.get('_invalid'):
            raise ValueError(row['_invalid'])
        if selector(row) in conditions:
            groups[group_key(row)][pair_key(row)]
    for (group, identity, condition), row in latest.items():
        groups[group][identity][condition] = row

    for group, pairs in sorted(groups.items(), key=lambda pair: repr(pair[0])):
        coverage = {condition: Counter() for condition in conditions}
        full_original = Counter()
        mask_mismatches = 0
        by_item = defaultdict(list)
        for identity, results in pairs.items():
            masks = set()
            vector = []
            for condition in conditions:
                row = results.get(condition)
                status = exact_status(row)
                coverage[condition][status] += 1
                vector.append(int(row['correct']) if status == 'ok' else None)
                if status == 'ok' and condition == ('full', 0):
                    full_original[row.get('full_matches_original')] += 1
                if status == 'ok' and condition in MASK_SHARERS:
                    indices = row.get('selected_indices', row.get('edited_indices'))
                    if indices is not None:
                        masks.add(tuple(sorted(indices)))
            if len(masks) > 1:
                mask_mismatches += 1
            elif None not in vector:
                by_item[identity[0]].append(vector)

        values = [list(map(mean, zip(*replicates))) for _, replicates in sorted(
            by_item.items(), key=lambda item: str(item[0])
        )]
        rng = random.Random(seed)
        sampled = [[] for _ in conditions]
        contrasts = [(0, index) for index in range(1, len(conditions))]
        if tuple(conditions) == PILOT:
            contrasts.append((1, 2))  # Matched substitution versus deletion.
        differences = {contrast: [] for contrast in contrasts}
        for _ in range(draws if values else 0):
            picked = rng.choices(values, k=len(values))
            averages = list(map(mean, zip(*picked)))
            for index, accuracy in enumerate(averages):
                sampled[index].append(accuracy)
            for (reference, target), samples in differences.items():
                samples.append(averages[target] - averages[reference])

        point = list(map(mean, zip(*values))) if values else [None] * len(conditions)
        attempted_items = len({identity[0] for identity in pairs})
        matched_pairs = sum(map(len, by_item.values()))
        for index, (method, percent) in enumerate(conditions):
            counts = coverage[(method, percent)]
            details = dict(zip(GROUP_FIELDS, group))
            details.update(
                intervention=method, param=percent, n=len(values), attempted_items=attempted_items,
                attempted_pairs=len(pairs), matched_pairs=matched_pairs,
                unmatched_pairs=len(pairs) - matched_pairs, mask_mismatches=mask_mismatches,
                completed=counts['ok'],
                missing=counts['missing'], unsupported=counts['unsupported'],
                excluded=len(pairs) - counts['ok'] - counts['missing'],
                full_original_matches=full_original[True] if method == 'full' else None,
                full_original_mismatches=full_original[False] if method == 'full' else None,
                full_original_unavailable=full_original[None] if method == 'full' else None,
                statuses=json.dumps(counts, sort_keys=True), bootstrap_seed=seed,
                bootstrap_draws=draws,
            )
            low, high = interval(sampled[index]) if values else (None, None)
            yield dict(details, metric='accuracy', estimate=point[index], ci_lo=low, ci_hi=high)
            for (reference, target), samples in differences.items():
                if index == target:
                    low, high = interval(samples) if values else (None, None)
                    delta = point[target] - point[reference] if values else None
                    yield dict(details, metric=f'delta_vs_{conditions[reference][0]}',
                               estimate=delta, ci_lo=low, ci_hi=high)


def plot(rows, conditions, output):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    panels = defaultdict(list)
    for row in rows:
        if row['metric'] == 'accuracy':
            key = tuple(row[field] for field in GROUP_FIELDS)
            panels[key].append(row)
    columns = min(3, math.ceil(math.sqrt(len(panels))))
    height = (len(panels) + columns - 1) // columns
    figure, axes = plt.subplots(height, columns, squeeze=False,
                                figsize=(4.6 * columns, 3.2 * height + 0.7))
    labels = {
        'full': 'Full', 'delete30': 'Delete 30%', 'underscore30': 'Substitute 30%',
        'empty': 'Empty', 'A1': 'Delete 50%', 'A2': 'Dash 50%', 'A3': 'Space 50%',
    }
    fixture = all(row['source'] == 'mock' for row in rows)
    figure.suptitle('MOCK FIXTURE — software check only' if fixture
                    else 'Answer accuracy after reasoning ablation')
    for axis, (key, results) in zip(axes.flat, panels.items()):
        group = dict(zip(GROUP_FIELDS, key))
        hop_label = 'hop' if group['hop_count'] == 1 else 'hops'
        title = f"{group['model']} | {group['hop_count']} {hop_label}"
        if group['loop_count'] is not None:
            title += f" | {group['loop_count']} passes"
        if group['source'] == 'mock':
            title += ' | MOCK'
        if group['sensitivity'] == 'strip_terminal_answer':
            title += ' | terminal answer removed'
        axis.set_title(title, fontsize=10)
        axis.set_ylabel('Paired answer accuracy')
        axis.set_ylim(-.04, 1.08)
        axis.grid(axis='y', alpha=.25)
        ticks = []
        for i, row in enumerate(results):
            label = labels[row['intervention']]
            counts = [f"n={row['n']}/{row['attempted_items']}"]
            if row['missing']:
                counts.append(f"{row['missing']} missing")
            if row['unsupported']:
                counts.append(f"{row['unsupported']} unsupported")
            ticks.append('\n'.join([label, *counts]))
            if row['estimate'] is not None:
                axis.vlines(i, row['ci_lo'], row['ci_hi'], color='#245782', linewidth=2)
                axis.scatter(i, row['estimate'], color='#245782', zorder=3)
        if all(row['estimate'] is None for row in results):
            axis.text(.5, .45, 'No complete pairs', transform=axis.transAxes, ha='center')
        axis.set_xticks(range(len(conditions)), ticks, fontsize=8)
    for axis in list(axes.flat)[len(panels):]:
        axis.set_visible(False)
    figure.tight_layout()
    figure.savefig(output, dpi=180, bbox_inches='tight')
    plt.close(figure)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('rows', type=Path)
    parser.add_argument('--expected', type=Path,
                        help='Prepared edit rows for counting items with no replay results')
    parser.add_argument('--comparison', choices=['pilot', 'placeholder'], default='pilot')
    parser.add_argument('--csv', type=Path, required=True)
    parser.add_argument('--figure', type=Path)
    parser.add_argument('--draws', type=int, default=2000)
    parser.add_argument('--seed', type=int, default=0)
    args = parser.parse_args()
    if args.draws < 1:
        parser.error('--draws must be positive')
    conditions = PILOT if args.comparison == 'pilot' else PLACEHOLDER
    expected = read_rows(args.expected) if args.expected else ()
    rows = list(summarize(read_rows(args.rows), conditions, args.draws, args.seed, expected))
    if not rows:
        parser.error('no rows match this comparison')
    args.csv.parent.mkdir(parents=True, exist_ok=True)
    command = ['python', '-m', 'src.eval.ablation', *sys.argv[1:]]
    for row in rows:
        row['command'] = json.dumps(command)
    with args.csv.open('w', encoding='utf-8', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    if args.figure:
        args.figure.parent.mkdir(parents=True, exist_ok=True)
        plot(rows, conditions, args.figure)


if __name__ == '__main__':
    main()
