"""Compare heavier reasoning edits and matched controls across benchmark families."""

import argparse
import csv
import random
from collections import defaultdict
from pathlib import Path
from statistics import mean

from src.ablate.run import read_rows
from src.ablate.text_audit import assemble, index, read_shard
from src.eval.ablation import interval


ARCHIVE = Path('results/injection/text_route')
DOSES = (('full', 'full', 0), *[(f'delete{p}', 'random_deletion', p) for p in (30, 50, 70, 90)],
         *[(f'truncate{p}', 'truncate_tail', p) for p in (50, 70, 90)],
         ('reverse', 'reverse_sentences', None), ('empty', 'empty', 100))
ARM_SPECS = {key: ('delete' if method in {'full', 'random_deletion', 'empty'}
                  else 'truncate' if method == 'truncate_tail' else 'reverse',
                   dose / 100 if dose is not None else None) for key, method, dose in DOSES}


def measure(values, draws, seed):
    if not values:
        return None, None, None
    rng = random.Random(seed)
    low, high = interval([mean(rng.choices(values, k=len(values))) for _ in range(draws)])
    return mean(values), low, high


def compare(rows, arm, full, *, invalid_as_wrong, draws, seed):
    pairs = [(arms[arm], arms[full]) for arms in rows if arm in arms and full in arms]
    parsed = [(a, b) for a, b in pairs if a[0] is not None and b[0] is not None]
    counted = pairs if invalid_as_wrong else parsed
    estimates = {
        'accuracy': [int(a[1]) for a, _ in counted],
        'full_accuracy': [int(b[1]) for _, b in counted],
        'accuracy_delta': [int(a[1]) - int(b[1]) for a, b in counted],
        'changed_label': [int(a[0] != b[0]) for a, b in parsed],
    }
    if counted and all(len(arm_score) >= 3 for arm_score, _ in counted):
        estimates['gold_entity_present'] = [int(a[2]) for a, _ in counted]
    for metric, values in estimates.items():
        estimate, low, high = measure(values, draws, seed)
        yield dict(metric=metric, estimate=estimate, ci_lo=low, ci_hi=high, n=len(values),
                   attempted=len(rows), response_pairs=len(pairs), parsed_pairs=len(parsed),
                   total=sum(values) if values else None)


def emit(dataset, route, rows, comparisons, invalid_as_wrong, draws, seed):
    groups = defaultdict(list)
    for model, hop, arms in rows:
        groups[model, 'all'].append(arms)
        groups[model, str(hop)].append(arms)
    for (model, hop), cohort in sorted(groups.items()):
        for arm, control, method, percent in comparisons:
            for row in compare(cohort, arm, control, invalid_as_wrong=invalid_as_wrong,
                               draws=draws, seed=seed):
                yield dict(dataset=dataset, route=route, model=model[0], provider=model[1],
                           hop_count=hop, method=method, percent_removed=percent,
                           scoring='malformed_incorrect' if invalid_as_wrong else 'parsed_pairs', **row)


def baseline(archive, dataset):
    shards = archive / dataset / 'shards'
    items = index(read_shard(shards, 'items'), lambda row: row['item_id'])
    traces = index(read_shard(shards, 'traces'), lambda row: (row['model'], row['item_id'], row['condition']))
    models = sorted({row['model'] for row in traces.values()})
    for model in models:
        for item_id, item in items.items():
            arms = {}
            provider = None
            for condition in ('full', 'immediate'):
                row = traces.get((model, item_id, condition))
                if row and row['status'] == 'ok':
                    provider = row['model_revision']
                    answer = row['original_answer']
                    valid = isinstance(answer, str) and answer in item['options']
                    arms[condition] = (answer if valid else None, answer == item['gold'] if valid else False)
            yield (model, provider or 'missing'), item['hop_count'], arms


def fresh(rows):
    groups = defaultdict(dict)
    for row in rows:
        key = row['dataset'], row['model'], row['expected_provider'], row['hop_count'], row['item_id']
        if row['status'] in {'ok', 'parse_fail'}:
            groups[key][row['intervention'], row['param']] = (row['answer'], bool(row['correct']))
        else:
            groups[key]
    for (dataset, model, provider, hop, _), arms in groups.items():
        yield dataset, (model, provider), hop, arms


def run(archive, scored, draws, seed):
    comparisons = [(arm, 'full', method, dose) for arm, method, dose in DOSES]
    yield from emit('shared_or', 'or_text_prefill_word', assemble(archive / 'shared_or' / 'shards', ARM_SPECS),
                    comparisons, True, draws, seed)
    for dataset in ('musique', 'closedbook_16k'):
        yield from emit(dataset, 'or_capture', baseline(archive, dataset),
                        [('immediate', 'full', 'immediate', None)], False, draws, seed)
    if scored:
        cohorts = defaultdict(list)
        for dataset, model, hop, arms in fresh(read_rows(scored)):
            cohorts[dataset].append((model, hop, arms))
        from src.ablate.benchmark_replay import ARMS

        labels = {'full': 'full', 'empty': 'empty', 'A1': 'random_deletion',
                  'A4': 'truncate_tail', 'A5': 'reverse_sentences'}
        comparisons = [((arm, p), ('full', 0), labels[arm], p) for arm, p in ARMS]
        for dataset, rows in sorted(cohorts.items()):
            yield from emit(dataset, 'or_text_prefill_local_token_edit', rows, comparisons, True, draws, seed)


def plot(rows, output):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    measured = [row for row in rows if row['metric'] == 'accuracy' and row['estimate'] is not None]
    panels = [
        ('shared_or', 'qwen/qwen3-32b', '5', 'Synthetic five-hop · Qwen3-32B'),
        ('shared_or', 'thinkingmachines/inkling-2-mini', '5', 'Synthetic five-hop · Inkling 2 Mini'),
        ('musique', 'qwen/qwen3-32b', 'all', 'MuSiQue · Qwen3-32B'),
        ('closedbook_16k', 'qwen/qwen3-32b', 'all', 'Closed-book TwoHopFact · Qwen3-32B'),
    ]
    figure, axes = plt.subplots(2, 2, figsize=(11, 6.7), sharex=True, sharey=True,
                                layout='constrained')
    figure.suptitle('Reasoning ablation across benchmarks · OpenRouter text prefill')
    for axis, (dataset, model, hop, title) in zip(axes.flat, panels):
        subset = [row for row in measured if row['dataset'] == dataset and row['model'] == model
                  and row['hop_count'] == hop and row['percent_removed'] is not None]
        if not subset:
            axis.axis('off')
            continue
        units = 'word edits' if dataset == 'shared_or' else 'local token edits, then text replay'
        sizes = {row['n'] for row in subset}
        count = f'n={sizes.pop()}' if len(sizes) == 1 else f'n={min(sizes)}–{max(sizes)}'
        axis.set_title(f'{title}\n{units}, {count}', fontsize=10)
        axis.set_ylim(-.03, 1.04)
        axis.grid(axis='y', alpha=.22)
        for method, label, linestyle in [('random_deletion', 'Random deletion', '-'),
                                          ('truncate_tail', 'Tail truncation', '--')]:
            curve = sorted((row for row in subset if row['method'] in ('full', method, 'empty')),
                           key=lambda row: row['percent_removed'])
            x = [row['percent_removed'] for row in curve]
            line, = axis.plot(x, [row['estimate'] for row in curve], marker='o',
                              linestyle=linestyle, label=label)
            axis.vlines(x, [row['ci_lo'] for row in curve], [row['ci_hi'] for row in curve],
                        colors=line.get_color(), alpha=.55)
        axis.legend(loc='lower left', fontsize=8)
    figure.supxlabel('Percentage of reasoning removed')
    figure.supylabel('Answer accuracy')
    figure.savefig(output, dpi=170)
    plt.close(figure)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', type=Path, default=ARCHIVE)
    parser.add_argument('--scored', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--figure', type=Path)
    parser.add_argument('--draws', type=int, default=2000)
    parser.add_argument('--seed', type=int, default=9126)
    args = parser.parse_args()
    if args.draws < 1:
        parser.error('--draws must be positive')
    rows = list(run(args.archive, args.scored, args.draws, args.seed))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    if args.figure:
        args.figure.parent.mkdir(parents=True, exist_ok=True)
        plot(rows, args.figure)
    print(f'Wrote {len(rows)} metrics to {args.out}')


if __name__ == '__main__':
    main()
