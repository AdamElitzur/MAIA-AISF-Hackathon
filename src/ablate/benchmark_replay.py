"""Run a bounded, provider-pinned readout on saved non-puzzle reasoning traces."""

import argparse
import hashlib
import json
import re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from src.ablate.run import read_rows
from src.ablate.text_audit import read_shard
from src.exp.ablation import decode, edit_tokens, encode, mask_order, stable_id
from src.llm import BASE_URL, _key


MODEL = 'qwen/qwen3-32b'
PROVIDER = 'DeepInfra'
ARCHIVE = Path('results/injection/text_route')
ANSWER_SLOT = '\n\nTherefore, the final answer is: Answer:'
INSTRUCTION = "Think it through step by step, then end your reply with 'Answer: <letter>'."
ARMS = [('full', 0), ('A1', 30), ('A1', 50), ('A1', 70), ('A1', 90),
        ('A4', 50), ('A5', None), ('empty', 100)]
LABEL = re.compile(r'^\s*(?:Answer\s*:\s*|\*\*|\()?([A-D])(?=$|\s|[).:*\],])', re.I)


def build_batch(archive, datasets, tokenizer, tokenizer_sha, seed, per_hop):
    """Select a fixed, balanced sample from completed captures without using correctness."""
    for dataset in datasets:
        shards = archive / dataset / 'shards'
        items = {row['item_id']: row for row in read_shard(shards, 'items')}
        candidates = [trace for trace in read_shard(shards, 'traces')
                      if trace['condition'] == 'full' and trace['model'] == MODEL
                      and trace['model_revision'] == f'openrouter:{PROVIDER}'
                      and trace['status'] == 'ok' and trace['original_answer'] in {'A', 'B', 'C', 'D'}
                      and trace['reasoning_text'].strip()]
        per_level = Counter()
        for trace in sorted(candidates, key=lambda row: stable_id(seed, row['item_id'])):
            item = items[trace['item_id']]
            hop = item['hop_count']
            if per_level[hop] >= per_hop:
                continue
            per_level[hop] += 1
            ids = encode(tokenizer, trace['reasoning_text'])
            if set(ids).intersection(tokenizer.all_special_ids):
                raise ValueError(f"special token inside reasoning for {item['item_id']}")
            order = mask_order(len(ids), trace['trace_id'], seed)
            for method, percent in ARMS:
                edit = edit_tokens(ids, method, percent or 0, order, tokenizer, tokenizer.all_special_ids)
                edited_text = decode(tokenizer, edit.token_ids)
                transmitted_body = edited_text.rstrip()
                observed = encode(tokenizer, transmitted_body)
                yield item, transmitted_body, {
                    'evaluation_id': stable_id(dataset, trace['trace_id'], method, percent, seed,
                                               tokenizer_sha, item['question'], transmitted_body),
                    'run_id': trace['run_id'], 'item_id': item['item_id'], 'trace_id': trace['trace_id'],
                    'dataset': dataset, 'hop_count': hop, 'model': MODEL, 'expected_provider': PROVIDER,
                    'route': 'or_text_prefill', 'edit_unit': 'local_token_ids_then_text',
                    'intervention': method, 'param': percent, 'seed': seed,
                    'source_count': len(ids), 'intended_count': len(edit.token_ids),
                    'retokenized_body_count': len(observed), 'local_round_trip_exact': observed == edit.token_ids,
                    'gold': item['gold'], 'tokenizer_sha256': tokenizer_sha, 'status': 'pending',
                    'answer': None, 'correct': None,
                }


def score(job, key):
    item, body, row = job
    question = re.sub(r'^Facts:\s*(?=Question:)', '', item['question'])
    request_body = {
        'model': MODEL, 'messages': [
            {'role': 'user', 'content': question + '\n\n' + INSTRUCTION},
            {'role': 'assistant', 'content': body + ANSWER_SLOT},
        ],
        'provider': {'order': [PROVIDER], 'allow_fallbacks': False},
        'temperature': 0, 'seed': 0, 'max_tokens': 16, 'reasoning': {'enabled': False},
    }
    request = Request(f'{BASE_URL}/chat/completions', json.dumps(request_body).encode('utf-8'),
                      {'Authorization': f'Bearer {key}', 'Content-Type': 'application/json'})
    try:
        with urlopen(request, timeout=45) as connection:
            data = json.load(connection)
    except HTTPError as error:
        error.close()
        return dict(row, status=f'http_{error.code}')
    except (URLError, TimeoutError, ValueError):
        return dict(row, status='transport_error')
    if str(data.get('provider', '')).casefold() != PROVIDER.casefold():
        return dict(row, status='unexpected_provider')
    try:
        choice = data['choices'][0]
        content = choice['message']['content']
    except (KeyError, IndexError, TypeError):
        return dict(row, status='invalid_response')
    match = LABEL.match(content) if isinstance(content, str) else None
    answer = match[1].upper() if match else None
    return dict(row, status='ok' if answer else 'parse_fail', answer=answer,
                correct=answer == item['gold'] if answer else None,
                provider=data['provider'], finish_reason=choice.get('finish_reason'))


def main():
    from src.ablate.tokenizer_check import JsonTokenizer

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', type=Path, default=ARCHIVE)
    parser.add_argument('--datasets', nargs='+', default=['musique', 'closedbook_16k'])
    parser.add_argument('--tokenizer-json', required=True, type=Path)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--per-hop', type=int, default=3)
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--max-requests', type=int, default=12)
    parser.add_argument('--workers', type=int, default=4)
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--resume', action='store_true')
    parser.add_argument('--retry-errors', action='store_true')
    args = parser.parse_args()
    if min(args.per_hop, args.max_requests, args.workers) < 1:
        parser.error('request cap, per-hop sample and worker count must be positive')
    if args.retry_errors and not args.resume:
        parser.error('--retry-errors requires --resume')
    digest = hashlib.sha256(args.tokenizer_json.read_bytes()).hexdigest()
    tokenizer = JsonTokenizer(args.tokenizer_json)
    batch = list(build_batch(args.archive, args.datasets, tokenizer, digest, args.seed, args.per_hop))
    if not batch:
        parser.error('no eligible archived captures were found')
    print(f'{len(batch)} prepared readouts for {len(batch) // len(ARMS)} items', flush=True)
    if args.dry_run:
        return
    previous = ({r['evaluation_id'] for r in read_rows(args.out)
                 if not args.retry_errors or r['status'] in {'ok', 'parse_fail'}}
                if args.resume and args.out.exists() else set())
    batch = [job for job in batch if job[2]['evaluation_id'] not in previous][:args.max_requests]
    key = _key()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    counts = Counter()
    with args.out.open('a' if args.resume else 'x', encoding='utf-8') as stream:
        # Send a single gate request before starting a provider batch on a fresh output.
        if not previous and batch:
            gate = score(batch.pop(0), key)
            print(json.dumps(gate), file=stream, flush=True)
            counts[gate['status']] += 1
            if gate['status'] not in {'ok', 'parse_fail'}:
                parser.exit(1, f"Provider gate stopped after one request ({gate['status']}).\n")
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            for row in pool.map(lambda job: score(job, key), batch):
                counts[row['status']] += 1
                print(json.dumps(row), file=stream, flush=True)
    print(f'New responses by status: {dict(counts)}', flush=True)


if __name__ == '__main__':
    main()
