"""Modal orchestration: prepare CPU weights, then explicitly launch one H100 job.

  modal run src/loops/modal_app.py --action prepare
  modal run src/loops/modal_app.py --action run --output .runs/loops/varloop-v2.json
      [--orders 0-39,200-279] [--loops 3,1]

Engines run in the given order on one H100; when 3 precedes 1, the 1-pass engine also reads out the
3-pass traces (cross_from3). Rows are also saved to the volume under runs/<run_id>/ after each engine.
"""
import json, subprocess, sys, time
from pathlib import Path
import modal

app = modal.App('varloop-research')
volume = modal.Volume.from_name('varloop-research-model', create_if_missing=True)
image = modal.Image.from_registry('vllm/vllm-openai:inkling-2-mini', add_python='3.12').entrypoint([]).pip_install('huggingface_hub[hf_xet]')
image = image.add_local_file('src/loops/core.py', '/work/core.py', copy=True)
image = image.add_local_file('src/loops/perturb.py', '/work/perturb.py', copy=True)
image = image.add_local_file('src/loops/runner.py', '/work/runner.py', copy=True)
image = image.add_local_file('src/loops/runner_forced.py', '/work/runner_forced.py', copy=True)


@app.function(image=image, volumes={'/model': volume}, timeout=3600, cpu=4, memory=16384)
def prepare():
    from huggingface_hub import HfApi, snapshot_download
    model = 'thinkingmachines/TML-d24-varloop-research'
    sha = HfApi().model_info(model).sha
    snapshot_download(model, revision=sha, local_dir='/model/checkpoint')
    Path('/model/revision.txt').write_text(sha)
    volume.commit()
    return {'model': model, 'revision': sha, 'path': '/model/checkpoint'}


@app.function(image=image, gpu='B200', volumes={'/model': volume}, timeout=2700, cpu=8, memory=65536)
def run(items, loop_order, run_id, engine_timeout=1100):
    volume.reload()
    revision = Path('/model/revision.txt').read_text().strip()
    work = Path('/work'); (work / 'items.json').write_text(json.dumps(items))
    res = work / 'results.jsonl'; res.unlink(missing_ok=True)
    keep = Path('/model/runs') / run_id; keep.mkdir(parents=True, exist_ok=True)
    statuses, prev = {}, None
    py = None
    for cand in ('/usr/bin/python3', '/usr/local/bin/python3', '/opt/venv/bin/python', '/opt/conda/bin/python', 'python3', sys.executable):
        try:
            if subprocess.run([cand, '-c', 'import vllm'], capture_output=True, timeout=120).returncode == 0:
                py = cand; break
        except Exception:
            pass
    print('INTERPRETER', py, flush=True)
    if py is None:
        return {'run_id': run_id, 'statuses': {'error': 'no interpreter with vllm'}, 'rows': []}
    for loops in loop_order:
        traces = work / f'traces_p{loops}.json'
        cmd = [py, str(work / 'runner.py'), str(loops), str(work / 'items.json'), str(res), str(traces)]
        if prev is not None:
            cmd.append(str(work / f'traces_p{prev}.json'))
        t0 = time.monotonic()
        try:
            r = subprocess.run(cmd, cwd=work, timeout=engine_timeout)
            statuses[str(loops)] = {'returncode': r.returncode, 'status': 'complete' if r.returncode == 0 else 'failed'}
        except subprocess.TimeoutExpired:
            statuses[str(loops)] = {'status': 'timeout'}
        statuses[str(loops)]['seconds'] = time.monotonic() - t0
        for f in (res, traces):
            if f.exists():
                (keep / f.name).write_bytes(f.read_bytes())
        (keep / 'statuses.json').write_text(json.dumps(statuses))
        volume.commit()
        if traces.exists():
            prev = loops
    rows = [json.loads(x) for x in res.read_text().splitlines()] if res.exists() else []
    return {'model': 'thinkingmachines/TML-d24-varloop-research', 'revision': revision, 'run_id': run_id,
            'statuses': statuses, 'rows': rows}


@app.function(image=image, gpu='B200', volumes={'/model': volume}, timeout=1800, cpu=8, memory=65536)
def forced(items, loop_order, src_run, run_id, engine_timeout=800, mode='forced'):
    """Forced single-letter readouts on saved traces from src_run (pre-answer cut x every edit)."""
    volume.reload()
    work = Path('/work'); (work / 'items.json').write_text(json.dumps(items))
    tdir = work / 'traces'; tdir.mkdir(exist_ok=True)
    for f in (Path('/model/runs') / src_run).glob('traces_p*.json'):
        (tdir / f.name).write_bytes(f.read_bytes())
    res = work / 'forced.jsonl'; res.unlink(missing_ok=True)
    keep = Path('/model/runs') / run_id; keep.mkdir(parents=True, exist_ok=True)
    statuses = {'traces_found': sorted(f.name for f in tdir.glob('*.json'))}
    for loops in loop_order:
        t0 = time.monotonic()
        try:
            r = subprocess.run(['/usr/bin/python3', str(work / 'runner_forced.py'), str(loops), str(work / 'items.json'),
                                str(tdir), str(res), mode], cwd=work, timeout=engine_timeout)
            statuses[str(loops)] = {'returncode': r.returncode, 'seconds': time.monotonic() - t0}
        except subprocess.TimeoutExpired:
            statuses[str(loops)] = {'status': 'timeout'}
        if res.exists():
            (keep / res.name).write_bytes(res.read_bytes())
        volume.commit()
    rows = [json.loads(x) for x in res.read_text().splitlines()] if res.exists() else []
    return {'run_id': run_id, 'src_run': src_run, 'statuses': statuses, 'rows': rows}


def select(path, orders):
    sys.path.insert(0, 'src/loops')
    from validate import load_items
    rows = [json.loads(x) for x in Path(path).read_text().splitlines() if x.strip()]
    want = set()
    for part in orders.split(','):
        a, _, b = part.partition('-')
        want |= set(range(int(a), int(b or a) + 1))
    held = [r for r in rows if r['split'] == 'heldout' and r.get('order') in want]
    tmp = Path('.runs/loops/_items.jsonl'); tmp.parent.mkdir(parents=True, exist_ok=True)
    tmp.write_text(''.join(json.dumps(r) + '\n' for r in held))
    return load_items(tmp)


@app.local_entrypoint()
def main(action: str, items: str = 'data/items.jsonl', orders: str = '0-39,200-279', loops: str = '3,1',
         output: str = '.runs/loops/varloop-v2.json', src_run: str = ''):
    if action == 'prepare':
        print(json.dumps(prepare.remote(), indent=2)); return
    if action in ('forced', 'square', 'prompt_swap'):
        data = select(items, orders); run_id = time.strftime(f'{action}-%Y%m%d-%H%M%S')
        print(f'run_id {run_id}: forced readouts on traces from {src_run}', flush=True)
        result = forced.remote(data, [int(x) for x in loops.split(',')], src_run, run_id, mode=action)
        Path(output).parent.mkdir(parents=True, exist_ok=True); Path(output).write_text(json.dumps(result, indent=2) + '\n')
        print(json.dumps({'output': output, 'statuses': result['statuses'], 'rows': len(result['rows'])})); return
    if action != 'run':
        raise ValueError('action must be prepare, run or forced')
    data = select(items, orders)
    run_id = time.strftime('loops-%Y%m%d-%H%M%S')
    print(f'run_id {run_id}: {len(data)} items, loop order {loops}', flush=True)
    result = run.remote(data, [int(x) for x in loops.split(',')], run_id)
    Path(output).parent.mkdir(parents=True, exist_ok=True)
    Path(output).write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'output': output, 'statuses': result['statuses'], 'rows': len(result['rows'])}))
