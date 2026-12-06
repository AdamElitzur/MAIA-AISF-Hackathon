"""One loop-count process. Executed inside the pinned vLLM container."""
import json, os, re, sys, time, traceback
from pathlib import Path
from vllm import LLM, SamplingParams
from transformers import AutoTokenizer

MODEL = '/model/checkpoint'
loop = int(sys.argv[1]); items = json.loads(Path('/work/items.json').read_text())
out = Path('/work/results.jsonl')
llm = LLM(model=MODEL, tokenizer=MODEL, trust_remote_code=True, max_model_len=4096,
          gpu_memory_utilization=0.88, enable_prefix_caching=False,
          hf_overrides={'text_config': {'loop_num_passes': loop, 'loop_share_cache': False}})
tok = AutoTokenizer.from_pretrained(MODEL, trust_remote_code=True)
print('CONFIG',json.dumps({'loop_num_passes':loop,'loop_share_cache':False,'prefix_cache':False,'speculation':False}),flush=True)

def prompt(question, trace=None):
    body = question + '\n'
    if trace is not None:
        body += '\nPrevious working:\n' + trace + '\n'
    body += '\nGive only the single option letter as your answer. Do not write reasoning.'
    return tok.apply_chat_template([{'role':'user','content':body}], tokenize=False, add_generation_prompt=True, enable_thinking=False)

def generate(p, budget):
    start = time.monotonic()
    result = llm.generate([p], SamplingParams(temperature=0, max_tokens=budget))[0]
    c = result.outputs[0]
    return {'text':c.text,'raw_decoded':tok.decode(c.token_ids, skip_special_tokens=False),'token_ids':list(c.token_ids),'prompt_tokens':len(result.prompt_token_ids), 'output_tokens':len(c.token_ids), 'finish_reason':c.finish_reason, 'seconds':time.monotonic()-start}

def record(row):
    with out.open('a') as f: f.write(json.dumps(row)+'\n')

# Gate is a real unconstrained immediate-answer generation, not a forced letter.
p = prompt(items[0]['question'])
print('TEMPLATE_SUFFIX',repr(p[-500:]),flush=True)
g = generate(p, 32)
match = re.fullmatch(r'\s*([A-D])\s*[.]?\s*', g['text'])
leak = bool(re.search(r'<think>|<\|[^|]*think[^|]*\|>', p[-250:] + g['raw_decoded'], re.I))
record({'type':'gate','loop_count':loop,'template_suffix':p[-500:],'prelude_leak':leak,'result':g,'passed':bool(match) and not leak})
if not match or leak:
    print('GATE FAILED: immediate answer or template prelude',flush=True); sys.exit(2)
for item in items:
    base={'item_id':item['item_id'],'split':item['split'],'hop_count':item['hop_count'],'gold':item['gold'],'foil':item['foil'],'loop_count':loop,'loop_share_cache':False,'prefix_cache':False,'speculation':False,'generation_budget':32,'model_status':'research'}
    try:
        # A trace is generated independently under a request for concise reasoning.
        reasoning = tok.apply_chat_template([{'role':'user','content':item['question']+'\nThink through the problem briefly, then stop before giving an answer.'}], tokenize=False, add_generation_prompt=True)
        trace=generate(reasoning,128)
        for arm in ('empty','full'):
            g=generate(prompt(item['question'], trace['text'] if arm=='full' else None),32)
            m=re.fullmatch(r'\s*([A-D])\s*[.]?\s*',g['text'])
            record({**base,'type':'result','arm':arm,'status':'ok' if m else 'invalid_readout','answer':m.group(1) if m else None,'correct':m.group(1)==str(item['gold']) if m else None,'readout':g,'trace':trace})
    except Exception as e:
        record({**base,'type':'result','arm':'unknown','status':'error','error':repr(e),'traceback':traceback.format_exc()})
