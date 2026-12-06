"""Generate clearly labeled stand-in trace records from the shared item fixture."""

import argparse
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--items', type=Path, default=Path('data/multihop_fixture.jsonl'))
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.items.open(encoding='utf-8') as items, args.output.open('x', encoding='utf-8') as out:
        for line in items:
            if not line.strip():
                continue
            item = json.loads(line)
            if item['split'] != 'pilot':
                continue
            body = 'Read the facts. Follow the requested relation. Compare the answer options.'
            item_id = item['item_id']
            trace = {
                'run_id': 'fixture-capture', 'item_id': item_id, 'trace_id': f'fixture-{item_id}',
                'bench': 'synthetic-hops', 'model': 'fixture-only', 'model_revision': 'fixture-1',
                'loop_count': None, 'status': 'ok', 'original_answer': 'A',
                'hop_count': item['hop_count'], 'seed': item['seed'], 'gold': item['gold'],
                'cot': body, 'cot_token_ids': list(map(ord, body)),
            }
            print(json.dumps(trace), file=out)


if __name__ == '__main__':
    main()
