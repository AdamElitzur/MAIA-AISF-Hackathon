"""Modal orchestration: prepare CPU weights, then explicitly launch one H100 job."""
import json, subprocess, sys
from pathlib import Path
import modal

app = modal.App('varloop-research')
volume = modal.Volume.from_name('varloop-research-model', create_if_missing=True)
image = modal.Image.from_registry('vllm/vllm-openai:inkling-2-mini', add_python='3.12').entrypoint([]).pip_install('huggingface_hub[hf_xet]')
image = image.add_local_file('src/loops/runner.py', '/work/runner.py', copy=True)

@app.function(image=image, volumes={'/model':volume}, timeout=3600, cpu=4, memory=16384)
def prepare():
    from huggingface_hub import HfApi, snapshot_download
    model='thinkingmachines/TML-d24-varloop-research'
    sha=HfApi().model_info(model).sha
    snapshot_download(model, revision=sha, local_dir='/model/checkpoint')
    Path('/model/revision.txt').write_text(sha)
    volume.commit()
    return {'model':model,'revision':sha,'path':'/model/checkpoint'}

@app.function(image=image, gpu='H100', volumes={'/model':volume}, timeout=3600, cpu=8, memory=32768)
def run(items):
    volume.reload()
    revision=Path('/model/revision.txt').read_text().strip()
    Path('/work/items.json').write_text(json.dumps(items))
    p=Path('/work/results.jsonl'); p.unlink(missing_ok=True)
    statuses={}
    for loops in (1,3):
        try:
            r=subprocess.run([sys.executable,'/work/runner.py',str(loops)],timeout=1500)
            statuses[str(loops)]={'returncode':r.returncode,'status':'complete' if r.returncode==0 else 'failed'}
        except subprocess.TimeoutExpired:
            statuses[str(loops)]={'status':'timeout'}
    return {'model':'thinkingmachines/TML-d24-varloop-research','revision':revision,'statuses':statuses,'rows':[json.loads(x) for x in p.read_text().splitlines()] if p.exists() else []}

@app.local_entrypoint()
def main(action: str, items: str='', output: str='loop-results.json'):
    if action=='prepare':
        print(json.dumps(prepare.remote(),indent=2)); return
    if action!='run': raise ValueError('action must be prepare or run')
    sys.path.insert(0,'src/loops')
    from validate import load_items
    data=load_items(items)
    result=run.remote(data)
    Path(output).write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({'output':output,'statuses':result['statuses'],'rows':len(result['rows'])}))
