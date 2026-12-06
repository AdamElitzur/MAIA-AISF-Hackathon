"""Run the shared Qwen pilot on one ephemeral Modal H100 after Lead handoff."""
import argparse
import json
import os
from pathlib import Path
import tempfile

import modal

app = modal.App('maia-qwen-shared-pilot')
image = modal.Image.from_registry('pytorch/pytorch:2.8.0-cuda12.8-cudnn9-runtime').pip_install(
    'transformers==4.57.6', 'peft==0.18.1'
).add_local_file('collab/smoke/shared_qwen_pilot.py', '/pilot/shared_qwen_pilot.py', copy=True)
cache = modal.Volume.from_name('maia-qwen-smoke-cache', create_if_missing=True)


@app.function(gpu='H100', image=image, volumes={'/model-cache': cache}, timeout=3600)
def hosted(items_text, split, hops, per_hop, max_new_tokens, run_id, model, revision):
    import importlib.util
    os.environ['HF_HOME'] = '/model-cache'
    spec = importlib.util.spec_from_file_location('shared_qwen_pilot', '/pilot/shared_qwen_pilot.py')
    pilot = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pilot)
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        items = root / 'items.jsonl'
        items.write_text(items_text, encoding='utf-8')
        output = root / 'out'
        args = argparse.Namespace(items=items, split=split, hops=tuple(hops), per_hop=per_hop,
            max_new_tokens=max_new_tokens, run_id=run_id, model=model, revision=revision,
            out=output, reasoning_instruction=pilot.DEFAULT_REASONING_INSTRUCTION)
        summary = pilot.run(args)
        return {'summary': summary, 'files': {name: (output / name).read_text(encoding='utf-8')
            for name in ('traces.jsonl', 'answer_manifest.json', 'interventions.jsonl')}}


@app.local_entrypoint()
def main(items: str, run_id: str, output: str, split: str = 'pilot', hops: str = '1,2,3,4',
         per_hop: int = 1, max_new_tokens: int = 384,
         model: str = 'Qwen/Qwen3-1.7B',
         revision: str = '70d244cc86ccca08cf5af4e1e306ecf908b1ad5e'):
    hop_values = [int(x) for x in hops.split(',')]
    if split not in ('pilot', 'heldout', 'all') or not hop_values or len(set(hop_values)) != len(hop_values) or any(x not in range(1, 9) for x in hop_values) or per_hop < 1 or max_new_tokens < 1:
        raise ValueError('Invalid split, hops, per_hop or token budget')
    out = Path(output).resolve()
    runs = Path('.runs').resolve()
    if not out.is_relative_to(runs) or out == runs or out.exists():
        raise ValueError('output must be a new directory inside .runs/')
    items_text = Path(items).read_text(encoding='utf-8')
    # Validate the cohort before requesting a GPU.
    import importlib.util
    spec = importlib.util.spec_from_file_location('shared_qwen_pilot', 'collab/smoke/shared_qwen_pilot.py')
    pilot = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pilot)
    pilot.read_items(Path(items), split, per_hop, tuple(hop_values))
    result = hosted.remote(items_text, split, hop_values, per_hop, max_new_tokens, run_id, model, revision)
    out.mkdir(parents=True, exist_ok=False)
    for name, content in result['files'].items():
        (out / name).write_text(content, encoding='utf-8')
    print(json.dumps({'output': str(out), 'summary': result['summary']}, indent=2))
