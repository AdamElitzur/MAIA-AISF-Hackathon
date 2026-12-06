"""Audit ablation fillers and text round trips using a local tokenizer.json."""

import argparse
import hashlib
import json
from pathlib import Path

from src.exp.ablation import (
    PLACEHOLDERS, UnsupportedEdit, edit_tokens, encode, filler_id, mask_order,
    round_trips,
)


EXAMPLES = (
    'Amy lives in Paris. Paris is in France. Therefore the answer is B.',
    '1. Locate the starting point.\n2. Follow two links.\n3. Choose the letter.',
    'The total is 12.5 - 2.5 = 10. Check the second option.',
)


class JsonTokenizer:
    """Expose the subset of the tokenizer interface used by ablation edits."""

    def __init__(self, path: Path):
        from tokenizers import Tokenizer

        self.tokenizer = Tokenizer.from_file(str(path))
        self.all_special_ids = {
            token_id for token_id, token in self.tokenizer.get_added_tokens_decoder().items()
            if token.special
        }

    def encode(self, text, *, add_special_tokens=False):
        return self.tokenizer.encode(text, add_special_tokens=add_special_tokens).ids

    def decode(self, ids, *, skip_special_tokens=False, clean_up_tokenization_spaces=False):
        return self.tokenizer.decode(ids, skip_special_tokens=skip_special_tokens)


def trace_bodies(path):
    with path.open(encoding='utf-8-sig') as stream:
        for number, line in enumerate(stream, 1):
            if not line.strip():
                continue
            record = json.loads(line)
            if record.get('mode') == 'no_cot' or record.get('status', 'ok') != 'ok':
                continue
            ids = record.get('reasoning_ids', record.get('cot_token_ids'))
            if not isinstance(ids, list) or any(type(token) is not int or token < 0 for token in ids):
                raise ValueError(f'{path}:{number}: expected a list of reasoning-body token IDs')
            yield str(record.get('trace_id', record.get('item_id', number))), ids


def audit(tokenizer, bodies, seed):
    conditions = {'A2': 50, 'A3': 50, 'underscore30': 30}
    summaries = {}
    for method, percent in conditions.items():
        summary = {'filler': PLACEHOLDERS[method], 'percent': percent, 'checks': []}
        summaries[method] = summary
        try:
            summary['filler_id'] = filler_id(tokenizer, summary['filler'])
        except UnsupportedEdit as error:
            summary['unsupported'] = str(error)
            continue
        for trace_id, ids in bodies:
            order = mask_order(len(ids), trace_id, seed)
            edit = edit_tokens(ids, method, percent, order, tokenizer, tokenizer.all_special_ids)
            summary['checks'].append({
                'trace_id': trace_id,
                'selected_count': len(edit.indices),
                'source_length': len(ids),
                'edited_length': len(edit.token_ids),
                'original_text_round_trip': round_trips(tokenizer, ids),
                'edited_text_round_trip': round_trips(tokenizer, edit.token_ids),
            })
    return summaries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tokenizer-json', required=True, type=Path)
    parser.add_argument('--traces', type=Path, help='Saved JSONL bodies; uses sample text when omitted')
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--require-text-round-trip', action='store_true')
    args = parser.parse_args()
    try:
        tokenizer = JsonTokenizer(args.tokenizer_json)
        bodies = list(trace_bodies(args.traces)) if args.traces else [
            (f'example-{i}', encode(tokenizer, example)) for i, example in enumerate(EXAMPLES, 1)
        ]
        if not bodies:
            parser.error('no successful reasoning traces to check')
        summaries = audit(tokenizer, bodies, args.seed)
        digest = hashlib.sha256(args.tokenizer_json.read_bytes()).hexdigest()
    except ImportError:
        parser.error('install the optional tokenizers package to read tokenizer.json')
    except (ValueError, OSError) as error:
        parser.error(str(error))
    print(json.dumps({
        'tokenizer_sha256': digest, 'scope': 'reasoning_body_only', 'seed': args.seed,
        'input': str(args.traces) if args.traces else 'three example strings',
        'interventions': summaries,
    }, indent=2))
    return int(any('unsupported' in summary or any(
        check['source_length'] != check['edited_length']
        or args.require_text_round_trip and not check['edited_text_round_trip']
        for check in summary['checks']
    ) for summary in summaries.values()))


if __name__ == '__main__':
    raise SystemExit(main())
