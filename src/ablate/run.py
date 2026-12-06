"""Build and replay PLAN3 interventions using the named lane's token-ID editor."""

import argparse
import hashlib
import importlib
import json
import sys
import time
from pathlib import Path

from src.exp.ablation import (
    PILOT, UnsupportedEdit, decode, edit_tokens, mask_order, round_trips, stable_id,
    strip_terminal_answer, terminal_answer,
)


PERCENTAGES = [0, 10, 25, 50, 75, 90, 100]
METHODS = ['A1', 'A2', 'A3', 'A4', 'A5']
LABELS = 'ABCD'


class FixtureTokenizer:
    """A reversible character codec used exclusively for CPU fixture replay."""

    all_special_ids = ()

    def encode(self, text, **kwargs):
        return list(map(ord, text))

    def decode(self, tokens, **kwargs):
        return ''.join(map(chr, tokens))


class MockBackend:
    def tokenizer(self, trace):
        return FixtureTokenizer()

    def answer_batch(self, requests):
        return [
            {'answer': 'A', 'input_token_ids': req['input_token_ids'], 'n_new_tokens': 1}
            for req in requests
        ]


def read_rows(path):
    with path.open(encoding='utf-8-sig') as stream:
        for number, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
                if not isinstance(row, dict):
                    raise ValueError('JSON object required')
            except ValueError as error:
                yield {'_invalid': f'{path.name}:{number}: {error}'}
            else:
                yield row


def token_ids(values):
    if not isinstance(values, list) or any(type(v) is not int or v < 0 for v in values):
        raise ValueError('expected a list of nonnegative integer token IDs')
    return values


def conditions(args):
    if not args.interventions:
        return PILOT
    return tuple(dict.fromkeys(
        (method, percent)
        for method in args.interventions
        for percent in ([None] if method == 'A5' else args.percentages)
    ))


def load_inputs(args):
    items = {}
    if args.items:
        for item in read_rows(args.items):
            key = item.get('item_id', item.get('id'))
            if not key or key in items:
                raise ValueError(f'missing or duplicate item ID in {args.items}')
            items[key] = item

    traces = []
    for row in read_rows(args.traces):
        if row.get('mode') == 'no_cot':
            continue
        item_id = row.get('item_id', row.get('id'))
        item = items.get(item_id, {})
        trace = dict(row, item_id=item_id, gold=item.get('gold', row.get('gold')),
                     hop_count=item.get('hop_count', row.get('hop_count', row.get('k'))),
                     loop_count=row.get('loop_count', row.get('passes')),
                     split=item.get('split', row.get('split')),
                     bench=row.get('bench') or ('synthetic-hops' if item.get('hop_count') else None))
        if any(values and trace.get(key) not in values for key, values in (
            ('model', args.models), ('loop_count', args.passes), ('hop_count', args.hops),
            ('bench', args.benchmarks), ('split', args.splits),
        )):
            continue
        traces.append(trace)
    return traces[:args.limit]


def manifest_for(trace, manifest, mock):
    expected = trace.get('model_revision')
    if not mock and (not expected or manifest.get('model_revision') != expected):
        raise ValueError('trace and manifest must share a pinned model revision')
    if manifest.get('model', trace.get('model')) != trace.get('model'):
        raise ValueError('trace and manifest model differ')
    if manifest.get('loop_count', trace['loop_count']) != trace['loop_count']:
        raise ValueError('trace and manifest loop counts differ')
    closure = token_ids(manifest.get('closure_ids', [62] if mock else None))
    slot = token_ids(manifest.get('answer_slot_ids', [] if mock else None))
    if not closure:
        raise ValueError('manifest closure_ids must contain the model thinking terminator')
    labels = manifest.get('label_token_ids', {letter: ord(letter) for letter in LABELS} if mock else {})
    if (not isinstance(labels, dict) or set(labels) != set(LABELS)
            or any(type(value) is not int or value < 0 for value in labels.values())
            or len(set(labels.values())) != len(LABELS)):
        raise ValueError('manifest must specify distinct single-token labels A through D')
    return closure, slot, labels


def prepare(trace, row, order, manifest, tokenizer, mode, mock):
    if trace.get('_invalid'):
        raise ValueError(trace['_invalid'])
    if not trace['item_id'] or not trace.get('model'):
        raise ValueError('missing item ID or model')
    if trace.get('status', 'ok') != 'ok' or trace.get('answered_before_think'):
        raise ValueError('source trace failed capture or answered before thinking')
    if trace.get('gold') not in set(LABELS):
        raise ValueError('missing or invalid benchmark gold label')
    ids = token_ids(trace.get('reasoning_ids', trace.get('cot_token_ids')))
    original_count = len(ids)
    closure, slot, labels = manifest_for(trace, manifest, mock)
    prompt_ids = token_ids(trace.get('prompt_ids', [60] if mock else None))
    opener = token_ids(manifest.get('opener_ids', []))
    if not prompt_ids or (opener and prompt_ids[-len(opener):] != opener):
        raise ValueError('missing exact prompt prefix through the thinking opener')
    protected = set(getattr(tokenizer, 'all_special_ids', ()))
    protected.update(token_ids(manifest.get('thinking_delimiter_ids', [])))
    if len(opener) == 1:
        protected.update(opener)
    if len(closure) == 1 and not mock:
        protected.update(closure)
    if protected.intersection(ids):
        raise ValueError('source reasoning contains a protected delimiter or special token')
    original = trace.get('cot')
    if original is None and tokenizer is not None:
        original = decode(tokenizer, ids)
    if row['sensitivity']:
        if tokenizer is None:
            raise UnsupportedEdit('terminal-answer sensitivity requires the source tokenizer')
        ids = strip_terminal_answer(tokenizer, ids)
        order = [index for index in order if index < len(ids)]
    method, percent = row['intervention'], row['param']
    edit = edit_tokens(ids, method, percent or 0, order, tokenizer, protected)
    edited_text = decode(tokenizer, edit.token_ids) if tokenizer is not None else None
    if mode == 'text' and (tokenizer is None or not round_trips(tokenizer, edit.token_ids)):
        raise UnsupportedEdit('edited body does not round-trip through the backend tokenizer')
    row.update(
        selected_indices=edit.indices, edited_indices=edit.indices, cot_edited=edited_text,
        source_count=len(ids), retained_count=len(edit.token_ids),
        stripped_answer_tokens=original_count - len(ids),
        intended_count=edit.requested_count, edited_count=len(edit.token_ids),
        percent_ablated=100 * len(edit.indices) / len(ids)
        if ids and method != 'A5' else None,
        percent_retained=percent if method == 'A4' else None, filler_id=edit.filler_id,
        terminal_answer=terminal_answer(original) if isinstance(original, str) else None,
        terminal_answer_after_edit=terminal_answer(edited_text) if edited_text is not None else None,
    )
    if method == 'A5':
        row['cot_original'] = original
    return {
        'evaluation_id': row['evaluation_id'], 'trace': trace,
        'input_token_ids': prompt_ids + edit.token_ids + closure + slot,
        'reasoning_ids': edit.token_ids, 'cot': edited_text, 'label_token_ids': labels,
        'max_new_tokens': 1, 'seed': row['seed'],
    }


def record_response(row, request, response):
    if not isinstance(response, dict):
        raise ValueError('backend must return a response object')
    if response.get('status', 'ok') != 'ok':
        raise ValueError(str(response.get('error') or response['status']))
    actual = response.get('input_token_ids')
    if actual != request['input_token_ids']:
        raise UnsupportedEdit('backend did not verify the exact complete replay prefix')
    answer = response.get('answer')
    continuation = response.get('continuation', '')
    generated = response.get('n_new_tokens')
    if (not isinstance(answer, str) or answer not in set(LABELS)
            or not isinstance(continuation, str)
            or (continuation.strip() and continuation.strip() != answer)
            or response.get('reopened_thinking') or generated != 1):
        row.update(status='invalid_answer', continuation=continuation, n_new_tokens=generated,
                   reopened_thinking=bool(response.get('reopened_thinking')))
        return
    score = response.get('correct', answer == request['trace']['gold'])
    if type(score) is not bool or score != (answer == request['trace']['gold']):
        raise ValueError('backend score disagrees with the shared item gold')
    probs = response.get('candidate_probabilities')
    original = row['original_answer']
    row.update(status='ok', answer=answer, pred=answer, correct=score,
               outcome='correct' if score else 'incorrect', continuation=continuation,
               n_new_tokens=generated, token_preservation='exact',
               candidate_probabilities=probs, realized_count=len(request['reasoning_ids']),
               full_matches_original=(answer == original) if (
                   row['intervention'] == 'full' and not row['sensitivity'] and isinstance(original, str)
                   and original in set(LABELS)
               ) else None)


def make_row(args, trace, method, param, seed, config_id):
    source = trace.get('trace_id') or stable_id(trace)
    return {
        'evaluation_id': stable_id(config_id, source, trace, method, param, seed),
        'trace_id': source, 'config_id': config_id,
        'run_id': args.run_id, 'source_run_id': trace.get('run_id'),
        'item_id': trace['item_id'], 'id': trace['item_id'], 'bench': trace.get('bench'),
        'split': trace.get('split'),
        'hop_count': trace['hop_count'], 'k': trace['hop_count'], 'model': trace.get('model'),
        'model_revision': trace.get('model_revision'), 'loop_count': trace['loop_count'],
        'passes': trace['loop_count'], 'intervention': method, 'param': param,
        'seed': seed, 'trace_seed': trace.get('seed'), 'source': 'mock' if args.mock else 'model',
        'route': args.mode, 'original_answer': trace.get('original_answer', trace.get('pred')),
        'sensitivity': 'strip_terminal_answer' if args.strip_terminal_answer else None,
        'status': 'pending', 'answer': None, 'pred': None, 'correct': None,
        'outcome': None, 'n_new_tokens': None, 'selected_indices': [], 'edited_indices': [],
        'cot_edited': None, 'continuation': None,
    }


def flush_batch(backend, batch, write):
    if not batch:
        return
    start = time.monotonic()
    try:
        responses = list(backend.answer_batch([request for _, request in batch]))
        if len(responses) != len(batch):
            raise ValueError('backend returned the wrong batch size')
    except Exception as error:
        responses = [{'status': 'error', 'error': str(error)}] * len(batch)
    elapsed = time.monotonic() - start
    for (row, request), response in zip(batch, responses):
        row['batch_latency_s'] = elapsed
        try:
            record_response(row, request, response)
        except UnsupportedEdit as error:
            row.update(status='unsupported', error=str(error))
        except Exception as error:
            row.update(status='inference_error', error=str(error))
        write(row)
    batch.clear()


def run(args, *, backend=None):
    traces = load_inputs(args)
    manifest = json.loads(args.manifest.read_text(encoding='utf-8-sig')) if args.manifest else {}
    variants = conditions(args)
    planned = len(traces) * len(variants) * len(args.seed)
    print(f'Planned {planned} evaluations across {len(traces)} traces', flush=True)
    if args.dry_run:
        return 0
    if not args.mock and (not args.manifest or (not args.backend and not args.prepare_only)):
        raise ValueError('model replay requires --manifest and --backend (or --prepare-only)')
    if backend is not None and (args.mock or not args.backend):
        raise ValueError('a warm scorer requires a stable --backend identifier and real mode')
    tokenizer_sha = None
    local_tokenizer = None
    if args.tokenizer_json:
        from src.ablate.tokenizer_check import JsonTokenizer

        tokenizer_sha = hashlib.sha256(args.tokenizer_json.read_bytes()).hexdigest()
        if manifest.get('tokenizer_sha256', tokenizer_sha) != tokenizer_sha:
            raise ValueError('local tokenizer does not match the manifest digest')
        local_tokenizer = JsonTokenizer(args.tokenizer_json)
    settings = [args.run_id, args.mode, args.backend, args.mock, manifest]
    if args.strip_terminal_answer:
        settings.append('strip_terminal_answer')
    config_id = stable_id(*settings, tokenizer_sha) if tokenizer_sha else stable_id(*settings)
    path = args.output_dir / ('edits.jsonl' if args.prepare_only else 'interventions.jsonl')
    args.output_dir.mkdir(parents=True, exist_ok=True)
    previously = {}
    if args.resume and path.exists():
        with path.open('rb+') as saved:
            while line := saved.readline():
                try:
                    row = json.loads(line)
                except (ValueError, UnicodeError):
                    if line.endswith(b'\n'):
                        raise ValueError(f'malformed completed JSONL line in {path}') from None
                    saved.truncate(saved.tell() - len(line))
                    print(f'Removed an incomplete final row from {path}', file=sys.stderr)
                    break
                if row.get('config_id') != config_id:
                    raise ValueError('resume requires the same run ID, backend, mode, and manifest')
                previously[row['evaluation_id']] = row['status']
                if not line.endswith(b'\n'):
                    saved.write(b'\n')
    stream = path.open('a' if args.resume else 'x', encoding='utf-8', newline='\n')
    submitted = written = 0
    try:
        if backend is None and args.backend:
            module, name = args.backend.split(':')
            backend = getattr(importlib.import_module(module), name)(manifest=manifest)
        elif args.mock:
            backend = MockBackend()
        def write(row):
            nonlocal written
            print(json.dumps(row, ensure_ascii=False, allow_nan=False), file=stream, flush=True)
            written += 1
            if written == 1 or written % 25 == 0:
                print(f'{written} new rows written to {path}', flush=True)

        batch = []
        seen = set()
        for trace in traces:
            tokenizer = local_tokenizer
            tokenizer_error = None
            if tokenizer is None and backend and hasattr(backend, 'tokenizer') and not trace.get('_invalid'):
                try:
                    tokenizer = backend.tokenizer(trace)
                except Exception as error:
                    tokenizer_error = str(error)
            body = trace.get('reasoning_ids', trace.get('cot_token_ids'))
            source = trace.get('trace_id') or stable_id(trace)
            for seed in args.seed:
                order = mask_order(len(body), source, seed) if isinstance(body, list) else []
                for method, param in variants:
                    row = make_row(args, trace, method, param, seed, config_id)
                    key = row['evaluation_id']
                    if key in seen or (key in previously and not (
                            args.retry_errors and previously[key] in {
                                'inference_error', 'invalid_answer',
                            })):
                        continue
                    seen.add(key)
                    try:
                        if tokenizer_error:
                            raise UnsupportedEdit(f'source tokenizer unavailable: {tokenizer_error}')
                        request = prepare(trace, row, order, manifest, tokenizer, args.mode, args.mock)
                    except UnsupportedEdit as error:
                        write(dict(row, status='unsupported', error=str(error)))
                        continue
                    except ValueError as error:
                        write(dict(row, status='invalid_trace', error=str(error)))
                        continue
                    if args.max_requests is not None and submitted >= args.max_requests:
                        continue
                    submitted += 1
                    if args.prepare_only:
                        write(dict(row, status='prepared', input_token_ids=request['input_token_ids'],
                                   reasoning_ids=request['reasoning_ids']))
                        continue
                    batch.append((row, request))
                    if len(batch) >= args.batch_size:
                        flush_batch(backend, batch, write)
        flush_batch(backend, batch, write)
    finally:
        stream.close()
    print(f'{written} new rows, {submitted} submitted or prepared, {len(previously)} existing')
    return written


def main(argv=None, *, backend=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--traces', type=Path, required=True)
    parser.add_argument('--items', type=Path)
    parser.add_argument('--manifest', type=Path)
    parser.add_argument('--tokenizer-json', type=Path, help='optional local pinned tokenizer asset')
    parser.add_argument('--output-dir', type=Path, default=Path('.runs/ablation'))
    parser.add_argument('--run-id', default='ablation')
    parser.add_argument('--interventions', nargs='+', choices=METHODS)
    parser.add_argument('--percentages', type=int, nargs='+', default=PERCENTAGES,
                        choices=range(101), metavar='0..100')
    parser.add_argument('--seed', type=int, nargs='+', default=[42])
    parser.add_argument('--models', nargs='+')
    parser.add_argument('--passes', type=int, nargs='+')
    parser.add_argument('--hops', type=int, nargs='+')
    parser.add_argument('--benchmarks', nargs='+')
    parser.add_argument('--splits', nargs='+', help='select frozen item splits, e.g. pilot')
    parser.add_argument('--limit', type=int)
    parser.add_argument('--max-requests', type=int)
    parser.add_argument('--batch-size', type=int, default=8)
    parser.add_argument('--mode', choices=['token', 'text'], default='token')
    execution = parser.add_mutually_exclusive_group()
    execution.add_argument('--dry-run', action='store_true')
    execution.add_argument('--mock', action='store_true')
    execution.add_argument('--prepare-only', action='store_true')
    parser.add_argument('--backend', help='module:factory accepting manifest= and returning a backend')
    parser.add_argument('--resume', action='store_true')
    parser.add_argument('--retry-errors', action='store_true')
    parser.add_argument('--strip-terminal-answer', action='store_true',
                        help='separate sensitivity run that removes recognizable answer suffixes')
    args = parser.parse_args(argv)
    if (args.batch_size < 1 or (args.limit is not None and args.limit < 1)
            or (args.max_requests is not None and args.max_requests < 0)
            or (args.mock and (args.backend or args.tokenizer_json))
            or (args.retry_errors and not args.resume)):
        parser.error('invalid limit, batch size, retry or backend configuration')
    args.seed = list(dict.fromkeys(args.seed))
    try:
        return run(args, backend=backend)
    except (ImportError, ValueError, OSError) as error:
        parser.exit(2, f'{error}\n')


if __name__ == '__main__':
    main(sys.argv[1:])
