"""Normalize Alan's shared exact-token scorer output into compact analysis rows."""

import argparse
import json
from pathlib import Path

from src.ablate.run import read_rows, token_ids
from src.exp.ablation import PILOT, stable_id


PARAMETERS = dict(PILOT)
READOUT = 'constrained_next_token_after_closure'


def normalize(rows, manifest, items):
    """Validate the shared scorer schema and keep only the per-item readout fields."""
    run_id, model, revision = (manifest[key] for key in ('run_id', 'model', 'model_revision'))
    if not all(isinstance(value, str) and value for value in (run_id, model, revision)):
        raise ValueError('manifest must pin the source run, model and revision')
    if not token_ids(manifest['closure_ids']) or not token_ids(manifest['answer_slot_ids']):
        raise ValueError('manifest does not identify a closure and answer slot')
    label_ids = manifest['label_token_ids']
    if set(label_ids) != set('ABCD') or len(set(token_ids(list(label_ids.values())))) != 4:
        raise ValueError('manifest must pin four distinct answer labels')

    seen = set()
    for row in rows:
        if row.get('_invalid'):
            raise ValueError(row['_invalid'])
        method = row['intervention']
        item_id = row['item_id']
        trace_id = row['trace_id']
        status = row['status']
        item = items[item_id]
        if (row['run_id'] != run_id or method not in PARAMETERS
                or row['hop_count'] != item['hop_count'] or row['split'] != item['split']
                or row['gold'] != item['gold'] or row['readout'] != READOUT):
            raise ValueError(f'row disagrees with the exact replay contract for {item_id}/{method}')
        if (item_id, method) in seen:
            raise ValueError(f'duplicate producer condition {item_id}/{method}')
        seen.add((item_id, method))

        source_count, retained_count = row['source_count'], row['retained_count']
        if any(type(count) is not int or count < 0 for count in (source_count, retained_count)):
            raise ValueError(f'invalid token length for {item_id}/{method}')
        mask = token_ids(row['selected_indices'])
        if (len(set(mask)) != len(mask) or any(index >= source_count for index in mask)
                or len(mask) != round(.30 * source_count)):
            raise ValueError(f'invalid producer mask for {item_id}/{method}')
        expected_length = {
            'full': source_count, 'delete30': source_count - len(mask),
            'underscore30': source_count, 'empty': 0,
        }
        if retained_count != expected_length[method]:
            raise ValueError(f'edited token length mismatch for {item_id}/{method}')
        indices = mask if method in {'delete30', 'underscore30'} else []

        answer = row['answer']
        if status == 'ok' and answer not in set('ABCD'):
            status = 'invalid_answer'
        verified = status == 'ok'
        yield {
            'evaluation_id': stable_id(run_id, trace_id, method),
            'run_id': run_id, 'source_run_id': run_id, 'source': 'model',
            'route': 'alan_exact_token', 'bench': 'synthetic-hops', 'model': model,
            'model_revision': revision, 'loop_count': None, 'hop_count': item['hop_count'],
            'split': item['split'], 'trace_id': trace_id, 'item_id': item_id, 'seed': item['seed'],
            'intervention': method, 'param': PARAMETERS[method], 'status': status,
            'answer': answer, 'correct': answer == item['gold'] if verified else None,
            'selected_indices': indices, 'source_count': source_count,
            'retained_count': retained_count, 'token_preservation': 'exact' if verified else None,
            'full_matches_original': row.get('full_matches_original'),
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rows', required=True, type=Path)
    parser.add_argument('--manifest', required=True, type=Path)
    parser.add_argument('--items', type=Path, default=Path('data/items.jsonl'))
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    try:
        manifest = json.loads(args.manifest.read_text(encoding='utf-8-sig'))
        items = {item['item_id']: item for item in read_rows(args.items)}
        normalized = list(normalize(read_rows(args.rows), manifest, items))
        if not normalized:
            raise ValueError('no shared scorer rows')
        if 'item_count' in manifest and (
                len({row['item_id'] for row in normalized}) != manifest['item_count']
                or len(normalized) != len(PILOT) * manifest['item_count']):
            raise ValueError('producer row count differs from the capture manifest')
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open('x', encoding='utf-8') as output:
            for row in normalized:
                print(json.dumps(row), file=output)
    except (KeyError, OSError, TypeError, ValueError) as error:
        parser.exit(2, f'{error}\n')
    print(f'Wrote {len(normalized)} sanitized rows to {args.out}')


if __name__ == '__main__':
    main()
