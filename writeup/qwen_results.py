"""Validate and summarize a shared Qwen pilot, with paired item bootstrap intervals."""
import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import random

ARMS = ('full', 'delete30', 'underscore30', 'empty')
PERCENT = dict(zip(ARMS, (0, 30, 30, 100)))
KEYS = ('run_id', 'item_id', 'trace_id')


def read_jsonl(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def export_scores(run, out, result):
    """Publish only answer readouts, selected positions and run metadata."""
    rows = read_jsonl(run / 'interventions.jsonl')
    fields = (*KEYS, 'intervention', 'status', 'answer', 'gold', 'hop_count', 'split',
              'selected_indices', 'source_count', 'retained_count')
    with (out / 'interventions.sanitized.jsonl').open('w', encoding='utf-8') as file:
        for row in rows:
            record = {key: row[key] for key in fields}
            valid = row['status'] == 'ok'
            record.update(
                model=result['model'], model_revision=result['model_revision'],
                route='exact', source='model', bench='synthetic-hops',
                param=PERCENT[row['intervention']],
                correct=(row['answer'] == row['gold']) if valid else None,
                token_preservation='exact' if valid else None,
                full_matches_original=True if valid and row['intervention'] == 'full' else None,
            )
            file.write(json.dumps(record) + '\n')


def analyze(run):
    manifest = json.loads((run / 'answer_manifest.json').read_text())
    traces = read_jsonl(run / 'traces.jsonl')
    edits = read_jsonl(run / 'interventions.jsonl')
    trace_map = {}
    for t in traces:
        key = tuple(t[x] for x in KEYS)
        require(key not in trace_map, f'duplicate trace {key}')
        require(t['run_id'] == manifest['run_id'], f'run mismatch {key}')
        trace_map[key] = t
    require(len({t['item_id'] for t in traces}) == len(traces), 'duplicate item ID')
    require(manifest['item_count'] == len(traces), 'manifest count mismatch')
    groups = defaultdict(dict)
    for e in edits:
        key = tuple(e[x] for x in KEYS)
        arm = e['intervention']
        require(key in trace_map and arm in ARMS and arm not in groups[key], f'bad join or duplicate {key} {arm}')
        t = trace_map[key]
        require(all(e[x] == t[x] for x in ('gold', 'hop_count', 'split', 'status')), f'row metadata mismatch {key} {arm}')
        groups[key][arm] = e
    require(set(groups) == set(trace_map), 'trace/intervention key mismatch')
    complete = []
    for key, t in trace_map.items():
        g = groups[key]
        require(set(g) == set(ARMS), f'missing arm {key}')
        n = len(t['reasoning_ids'])
        indices = g['full']['selected_indices']
        require(indices == sorted(set(indices)) and all(0 <= i < n for i in indices), f'bad indices {key}')
        require(len(indices) == round(n * .3), f'bad mask size {key}')
        for arm, e in g.items():
            expected = n - len(indices) if arm == 'delete30' else (0 if arm == 'empty' else n)
            require(e['selected_indices'] == indices and e['source_count'] == n and e['retained_count'] == expected, f'mask mismatch {key} {arm}')
            if e.get('candidate_probs') is not None:
                p = e['candidate_probs']
                require(len(p) == 4 and all(math.isfinite(x) and 0 <= x <= 1 for x in p) and abs(sum(p)-1) < 1e-4, f'bad probabilities {key} {arm}')
                require(e['answer'] == 'ABCD'[max(range(4), key=p.__getitem__)], f'answer/prob mismatch {key} {arm}')
            if t['status'] == 'ok':
                require(e['answer'] in ('A', 'B', 'C', 'D'), f'missing answer {key} {arm}')
        if t['status'] == 'ok':
            require(g['full']['answer'] == t['original_answer'], f'full identity mismatch {key}')
            complete.append((t, g))
    require(bool(complete), 'no complete cases')
    rng = random.Random(9126)
    resamples = [[rng.randrange(len(complete)) for _ in complete] for _ in range(10000)]
    overall = {}
    for arm in ARMS:
        vals = [int(g[arm]['answer'] == t['gold']) for t,g in complete]
        base = [int(g['full']['answer'] == t['gold']) for t,g in complete]
        diffs = sorted(sum(vals[i]-base[i] for i in sample)/len(sample) for sample in resamples)
        overall[arm] = {'gold_count':sum(vals), 'n':len(vals), 'accuracy':sum(vals)/len(vals),
                        'delta_vs_full':sum(v-b for v,b in zip(vals,base))/len(vals),
                        'delta_ci95':[diffs[249], diffs[9749]]}
    by_hop = {}
    for hop in sorted({t['hop_count'] for t in traces}):
        subset = [(t,g) for t,g in complete if t['hop_count'] == hop]
        by_hop[str(hop)] = {'attempted':sum(t['hop_count']==hop for t in traces), 'complete':len(subset),
            'gold_counts':{a:sum(g[a]['answer']==t['gold'] for t,g in subset) for a in ARMS}}
    return {'run_id':manifest['run_id'], 'model':manifest['model'], 'model_revision':manifest['model_revision'],
            'split':manifest['split'], 'attempted':len(traces), 'complete':len(complete),
            'censored':len(traces)-len(complete), 'status_counts':dict(Counter(t['status'] for t in traces)),
            'scope':'Complete cases have status ok and all four valid readouts. Censored traces are excluded from all accuracy estimates.',
            'bootstrap':'10000 paired item resamples, seed 9126, percentile 95% interval for accuracy difference versus full',
            'overall':overall, 'by_hop':by_hop}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    result = analyze(args.run)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / 'summary.json').write_text(json.dumps(result, indent=2)+'\n')
    export_scores(args.run, args.out, result)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    hops = list(result['by_hop'])
    fig, ax = plt.subplots(figsize=(8, 4.5))
    labels = ('Full trace', 'Delete 30%', 'Substitute 30%', 'Empty trace')
    for arm, label in zip(ARMS, labels):
        y = [result['by_hop'][h]['gold_counts'][arm] / result['by_hop'][h]['complete'] if result['by_hop'][h]['complete'] else float('nan') for h in hops]
        ax.plot(range(len(hops)), y, marker='o', label=label)
    tick_labels = [f"{h}\n{result['by_hop'][h]['complete']}/{result['by_hop'][h]['attempted']}" for h in hops]
    ax.set(xticks=range(len(hops)), xticklabels=tick_labels,
           xlabel='Reasoning hops and complete/attempted items',
           ylabel='Accuracy on complete items', ylim=(-.05, 1.05),
           title=f"{result['model']} · {result['split']} · {result['complete']}/{result['attempted']} complete")
    ax.legend()
    ax.grid(alpha=.25)
    fig.tight_layout()
    for suffix in ('png', 'pdf'):
        fig.savefig(args.out / f'accuracy_by_hop.{suffix}', dpi=180)
    plt.close(fig)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
