"""Audit published PLAN3 ablations on the OpenRouter text-conditioned route."""

import argparse
import csv
import gzip
import json
import random
import re
from collections import defaultdict
from pathlib import Path
from statistics import mean

from src.eval.ablation import interval


ROUTE = 'or_text_prefill'
ARMS = {
    'full': ('delete', 0), 'delete50': ('delete', .5), 'dash50': ('dash', .5),
    'space50': ('space', .5), 'truncate50': ('truncate', .5), 'empty': ('delete', 1),
}
CONTRASTS = {'dash_minus_delete': ('dash50', 'delete50'),
             'space_minus_delete': ('space50', 'delete50'),
             'truncate_minus_full': ('truncate50', 'full'), 'empty_minus_full': ('empty', 'full')}
DEFAULT_SHARDS = Path('results/injection/text_route/shared_or/shards')


def read_shard(root, name):
    with gzip.open(root / f'{name}.jsonl.gz', 'rt', encoding='utf-8') as stream:
        return [json.loads(line) for line in stream if line.strip()]


def trace_key(row):
    return row['run_id'], row['trace_id'], row['item_id']


def index(rows, key):
    result = {}
    for row in rows:
        identity = key(row)
        if identity in result:
            raise ValueError(f'duplicate row {identity}')
        result[identity] = row
    return result


def verify_edit(trace, edit, arm, arm_specs=ARMS):
    """Rebuild the producer's word-level input and compare it to the archived edit."""
    op, fraction = arm_specs[arm]
    if (edit['op'], edit['param']) != (op, fraction):
        raise ValueError(f'{arm}: incorrect edit parameters')
    pieces = re.findall(r'\S+|\s+', trace)
    words = [i for i, piece in enumerate(pieces) if not piece.isspace()]
    if op == 'reverse':
        sentences = [text for text in re.split(r'(?<=[.!?])\s+|\n+', trace) if text.strip()]
        expected = ' '.join(reversed(sentences))
        metadata = {'n_sentences': len(sentences)}
        mask = None
    elif op == 'truncate':
        n_kept = round((1 - fraction) * len(words))
        expected = ''.join(pieces[:words[n_kept - 1] + 1]) if n_kept else ''
        metadata = {'n_words': len(words), 'kept': n_kept}
        mask = None
    else:
        mask = frozenset(random.Random(edit['seed']).sample(words, round(fraction * len(words))))
        if op == 'delete':
            surviving = ''.join(part for i, part in enumerate(pieces) if i not in mask)
            expected = re.sub(r'[ \t]{2,}', ' ', surviving)
        else:
            filler = '-' if op == 'dash' else ' '
            expected = ''.join(filler * len(part) if i in mask else part
                               for i, part in enumerate(pieces))
        metadata = {'n_words': len(words), 'n_ablated': len(mask)}
    if edit['edit_meta'] != metadata or edit['edited_text'] != expected:
        raise ValueError(f'{trace_key(edit)} {arm}: edit reconstruction disagrees with archive')
    return mask


def assemble(shards, arm_specs=ARMS):
    """Join full captures, word edits, and scored forced readouts on source identities."""
    items = index(read_shard(shards, 'items'), lambda row: row['item_id'])
    traces = index((row for row in read_shard(shards, 'traces') if row['condition'] == 'full'), trace_key)
    edits = index((row for row in read_shard(shards, 'edits')
                   if row['intervention'] in arm_specs and row['family'] == 'ablation'),
                  lambda row: (*trace_key(row), row['intervention']))
    scores = index((row for row in read_shard(shards, 'interventions')
                    if row['intervention'] in arm_specs and row['family'] == 'ablation'),
                   lambda row: (*trace_key(row), row['intervention']))
    if any(key[:3] not in traces for key in (*scores, *edits)):
        raise ValueError('an archived edit or score is missing its full trace')

    for key, trace in sorted(traces.items()):
        if trace['route'] != ROUTE:
            raise ValueError('only the published text-conditioned route is supported')
        item = items[trace['item_id']]
        model = trace['model'], trace['model_revision'], trace['loop_count']
        original = trace['reasoning_text']
        final_entity = (item.get('gold_path') or [item['options'][item['gold']]])[-1]
        entity = re.compile(r'(?<!\w)' + re.escape(final_entity) + r'(?!\w)', re.IGNORECASE)
        masks, outcomes = set(), {}
        for arm in arm_specs:
            edit = edits.get((*key, arm))
            score = scores.get((*key, arm))
            if edit is not None and trace['status'] == 'ok':
                mask = verify_edit(original, edit, arm, arm_specs)
                if arm in {'delete50', 'dash50', 'space50'}:
                    masks.add(mask)
            if not score or not edit or trace['status'] != 'ok':
                continue
            if (score['route'], score['regen'], score['model'], score['hop_count']) != (
                    ROUTE, 'force', model[0], item['hop_count']):
                raise ValueError(f'{key} {arm}: score provenance disagrees with trace or item')
            answer = score['answer']
            if score['status'] == 'ok' and score['eligible']:
                answer = answer if isinstance(answer, str) and answer in item['options'] else None
                correct = answer == item['gold']
                if (correct != (score['outcome'] == 'gold')
                        or (answer is None and score['outcome'] != 'parse_fail')):
                    raise ValueError(f'{key} {arm}: gold outcome mismatch')
                outcomes[arm] = (answer, correct, bool(entity.search(edit['edited_text'])))
        if len(masks) > 1:
            raise ValueError(f'{key}: 50% delete, dash, and space masks differ')
        if len({edits[(*key, arm)]['seed'] for arm in outcomes if arm_specs[arm][0] != 'reverse'}) > 1:
            raise ValueError(f'{key}: mask seed mismatch')
        yield model, item['hop_count'], outcomes


def statistics(cohort, draws, seed):
    """Resample items jointly and audit the effect of excluding malformed answers."""
    for experiment, arms in (
        ('placeholder', ('delete50', 'dash50', 'space50')),
        ('truncation', ('full', 'truncate50', 'empty')),
        ('truncation_pair', ('full', 'truncate50')),
    ):
        available = [row for row in cohort if all(arm in row for arm in arms)]
        parsed = [row for row in available if all(row[arm][0] is not None for arm in arms)]
        for estimand, complete in (('parsed_pairs', parsed), ('parse_fail_as_incorrect', available)):
            metrics = {f'accuracy_{arm}': [int(rows[arm][1]) for rows in complete] for arm in arms}
            metrics.update({name: [int(rows[a][1]) - int(rows[b][1]) for rows in complete]
                            for name, (a, b) in CONTRASTS.items() if a in arms and b in arms})
            if experiment == 'truncation_pair' and estimand == 'parsed_pairs':
                metrics['truncate_answer_change'] = [int(rows['truncate50'][0] != rows['full'][0])
                                                     for rows in complete]
            for arm in arms:
                metrics[f'gold_entity_present_{arm}'] = [int(rows[arm][2]) for rows in complete]
                metrics[f'parse_failure_{arm}'] = [int(rows[arm][0] is None) for rows in available]
            for metric, values in metrics.items():
                rng = random.Random(seed)
                samples = [mean(rng.choices(values, k=len(values))) for _ in range(draws)] if values else []
                lo, hi = interval(samples) if samples else (None, None)
                yield dict(experiment=experiment, estimand=estimand, metric=metric,
                           estimate=mean(values) if values else None, ci_lo=lo, ci_hi=hi,
                           n=len(values), attempted=len(cohort), missing=len(cohort) - len(available),
                           items_with_parse_failure=len(available) - len(parsed),
                           count=sum(values) if '_minus_' not in metric else None)


def report(entries, draws, seed):
    groups = defaultdict(list)
    for model, hop, outcomes in entries:
        groups[model, hop].append(outcomes)
        groups[model, None].append(outcomes)
    for (model, hop), cohort in sorted(groups.items(), key=lambda pair: (pair[0][0][0], pair[0][1] or 0)):
        for row in statistics(cohort, draws, seed):
            yield dict(model=model[0], provider=model[1], loop_count=model[2], hop_count=hop,
                       route=ROUTE, edit_unit='word', bootstrap_draws=draws, seed=seed, **row)


def plot(rows, output):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    models = sorted({row['model'] for row in rows})
    figure, axes = plt.subplots(2, len(models), squeeze=False, sharex='col',
                                figsize=(5.1 * len(models), 6.5), layout='constrained')
    selections = [
        [('accuracy_delete50', 'Delete'), ('accuracy_dash50', 'Dash'), ('accuracy_space50', 'Space')],
        [('accuracy_full', 'Full'), ('accuracy_truncate50', 'Keep first half'), ('accuracy_empty', 'Empty')],
    ]
    figure.suptitle('Word-level reasoning edits · text-conditioned forced answer', fontsize=14)
    for column, model in enumerate(models):
        for i, selection in enumerate(selections):
            ax = axes[i][column]
            ax.set_ylim(-.04, 1.04)
            if i == 0:
                ax.set_title(model.split('/')[-1])
            if column == 0:
                ax.set_ylabel('Answer accuracy')
            for series, (metric, label) in enumerate(selection):
                group = [row for row in rows if row['model'] == model and row['metric'] == metric
                         and row['experiment'] == ('placeholder' if i == 0 else 'truncation')
                         and row['estimand'] == 'parse_fail_as_incorrect'
                         and row['hop_count'] is not None and row['estimate'] is not None]
                x = [row['hop_count'] + (series - 1) * .08 for row in group]
                points = [row['estimate'] for row in group]
                line, = ax.plot(x, points, 'o-', label=label, linewidth=1.4, markersize=4)
                ax.vlines(x, [row['ci_lo'] for row in group], [row['ci_hi'] for row in group],
                          colors=line.get_color(), alpha=.65, linewidth=1)
                ax.set_xticks([row['hop_count'] for row in group],
                              [f"{row['hop_count']}\nn={row['n']}" for row in group])
            ax.grid(axis='y', alpha=.22)
            ax.legend(loc='lower left', fontsize=8)
            if i == 1:
                ax.set_xlabel('Reasoning hops and attempted items with all responses')
    figure.savefig(output, dpi=170)
    plt.close(figure)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--shards', type=Path, default=DEFAULT_SHARDS)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--draws', type=int, default=2000)
    parser.add_argument('--seed', type=int, default=9126)
    parser.add_argument('--figure', action='store_true')
    args = parser.parse_args()
    if args.draws < 1:
        parser.error('--draws must be positive')
    rows = list(report(assemble(args.shards), args.draws, args.seed))
    if not rows:
        parser.error('no full traces in the archived run')
    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out / 'paired.csv').open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    if args.figure:
        plot(rows, args.out / 'paired.png')
    print(f"Wrote {len(rows)} metrics to {args.out}")


if __name__ == '__main__':
    main()
