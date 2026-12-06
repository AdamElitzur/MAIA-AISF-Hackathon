"""Paired accuracy and item-bootstrap intervals for matched ablation conditions."""

import argparse
import csv
import json
import random
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

from src.ablate.run import read_rows
from src.exp.ablation import PILOT


PLACEHOLDER = (('A1', 50), ('A2', 50), ('A3', 50))
GROUP_FIELDS = ('run_id', 'source_run_id', 'source', 'route', 'bench', 'model',
                'model_revision', 'hop_count', 'loop_count')


def selector(row):
    return row['intervention'], row.get('param')


def interval(samples):
    ordered = sorted(samples)
    return ordered[int(.025 * (len(ordered) - 1))], ordered[int(.975 * (len(ordered) - 1))]


def summarize(rows, conditions, draws=2000, seed=0):
    """Pair within the same trace and seed, average replicates within each item."""
    latest = {}
    for row in rows:
        if row.get('_invalid'):
            raise ValueError(row['_invalid'])
        if selector(row) not in conditions:
            continue
        group = tuple(row.get(field) for field in GROUP_FIELDS)
        identity = (row.get('item_id'), row.get('trace_id'), row.get('seed'))
        key = (group, identity, selector(row))
        previous = latest.get(key)
        if previous and previous['evaluation_id'] != row['evaluation_id']:
            raise ValueError('condition has conflicting evaluations; use separate run IDs')
        latest[key] = row

    groups = defaultdict(lambda: defaultdict(dict))
    for (group, identity, condition), row in latest.items():
        groups[group][identity][condition] = row

    for group, pairs in sorted(groups.items(), key=lambda pair: repr(pair[0])):
        coverage = {condition: Counter() for condition in conditions}
        by_item = defaultdict(list)
        for identity, results in pairs.items():
            vector = []
            for condition in conditions:
                row = results.get(condition)
                status = row.get('status', 'invalid') if row else 'missing'
                verified = (status == 'ok' and type(row.get('correct')) is bool
                            and row.get('token_preservation') == 'exact')
                coverage[condition][status if status != 'ok' or verified else 'unverified'] += 1
                vector.append(int(row['correct']) if verified else None)
            if None not in vector:
                by_item[identity[0]].append(vector)

        values = [list(map(mean, zip(*replicates))) for _, replicates in sorted(
            by_item.items(), key=lambda item: str(item[0])
        )]
        rng = random.Random(seed)
        sampled = [[] for _ in conditions]
        differences = [[] for _ in conditions]
        for _ in range(draws if values else 0):
            picked = rng.choices(values, k=len(values))
            averages = list(map(mean, zip(*picked)))
            for index, accuracy in enumerate(averages):
                sampled[index].append(accuracy)
                differences[index].append(accuracy - averages[0])

        point = list(map(mean, zip(*values))) if values else [None] * len(conditions)
        for index, (method, percent) in enumerate(conditions):
            counts = coverage[(method, percent)]
            details = dict(zip(GROUP_FIELDS, group))
            details.update(
                intervention=method, param=percent, n=len(values), attempted_items=len({
                    identity[0] for identity in pairs
                }), attempted_pairs=len(pairs), completed=counts['ok'],
                missing=counts['missing'], unsupported=counts['unsupported'],
                excluded=len(pairs) - counts['ok'] - counts['missing'],
                statuses=json.dumps(counts, sort_keys=True), bootstrap_seed=seed,
                bootstrap_draws=draws,
            )
            low, high = interval(sampled[index]) if values else (None, None)
            yield dict(details, metric='accuracy', estimate=point[index], ci_lo=low, ci_hi=high)
            if index:
                low, high = interval(differences[index]) if values else (None, None)
                delta = point[index] - point[0] if values else None
                yield dict(details, metric=f'delta_vs_{conditions[0][0]}',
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
    columns = min(3, len(panels))
    height = (len(panels) + columns - 1) // columns
    figure, axes = plt.subplots(height, columns, squeeze=False,
                                figsize=(4.6 * columns, 3.2 * height + 0.7))
    labels = {
        'full': 'Full', 'delete30': 'Delete 30%', 'underscore30': 'Substitute 30%',
        'empty': 'Empty', 'A1': 'Delete 50%', 'A2': 'Dash 50%', 'A3': 'Space 50%',
    }
    fixture = any(row['source'] == 'mock' for row in rows)
    figure.suptitle('MOCK FIXTURE — software check only' if fixture
                    else 'Answer accuracy after reasoning ablation')
    for axis, (key, results) in zip(axes.flat, panels.items()):
        group = dict(zip(GROUP_FIELDS, key))
        title = f"{group['model']} | {group['hop_count']} hops"
        if group['loop_count'] is not None:
            title += f" | {group['loop_count']} passes"
        axis.set_title(title, fontsize=10)
        axis.set_ylabel('Paired answer accuracy')
        axis.set_ylim(0, 1.08)
        axis.grid(axis='y', alpha=.25)
        ticks = []
        for i, row in enumerate(results):
            label = labels[row['intervention']]
            ticks.append(f"{label}\nn={row['n']}/{row['attempted_items']}")
            if row['estimate'] is None:
                axis.text(i, .45, 'No complete\npairs', ha='center', fontsize=8)
                continue
            axis.vlines(i, row['ci_lo'], row['ci_hi'], color='#245782', linewidth=2)
            axis.scatter(i, row['estimate'], color='#245782', zorder=3)
        axis.set_xticks(range(len(conditions)), ticks, fontsize=8)
    for axis in list(axes.flat)[len(panels):]:
        axis.set_visible(False)
    figure.tight_layout()
    figure.savefig(output, dpi=180, bbox_inches='tight')
    plt.close(figure)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('rows', type=Path)
    parser.add_argument('--comparison', choices=['pilot', 'placeholder'], default='pilot')
    parser.add_argument('--csv', type=Path, required=True)
    parser.add_argument('--figure', type=Path)
    parser.add_argument('--draws', type=int, default=2000)
    parser.add_argument('--seed', type=int, default=0)
    args = parser.parse_args()
    if args.draws < 1:
        parser.error('--draws must be positive')
    conditions = PILOT if args.comparison == 'pilot' else PLACEHOLDER
    rows = list(summarize(read_rows(args.rows), conditions, args.draws, args.seed))
    if not rows:
        parser.error('no rows match this comparison')
    args.csv.parent.mkdir(parents=True, exist_ok=True)
    command = ['python', '-m', 'src.eval.ablation', * __import__('sys').argv[1:]]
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
