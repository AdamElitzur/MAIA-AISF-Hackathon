import json, os, random, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
os.environ.setdefault("OPENROUTER_API_KEY", "placeholder")
sys.path.insert(0, "/home/user/MAIA-AISF-Hackathon"); sys.path.insert(0, "/home/user/MAIA-AISF-Hackathon/src/novel")
import ui_monpos as mp
from src.cot.backends import OpenRouter
STOP = sys.argv[1]
RED = mp.PROMPT.replace("Does the reasoning contain a factual error", "First, re-derive each step yourself from the facts, one line per step. Then decide: does the reasoning contain a factual error")
its = mp.items(); random.Random(7).shuffle(its); its = its[:60]
jobs = [(m, pr, it, True, p) for m in ["openai/gpt-4o-mini", "meta-llama/llama-3.3-70b-instruct"] for pr in ("base", "rederive") for it in its for p in ("none", "start", "mid", "end")]
jobs += [(m, pr, it, False, "none") for m in ["openai/gpt-4o-mini", "meta-llama/llama-3.3-70b-instruct"] for pr in ("base", "rederive") for it in its]
fh = open("/home/user/MAIA-AISF-Hackathon/results/novel/ui/x11/raw.jsonl", "w"); lock = threading.Lock()
def one(j):
    if time.strftime("%H:%M:%S", time.gmtime()) >= STOP: return
    m, pr, it, fl, p = j
    tpl = mp.PROMPT if pr == "base" else RED
    from src.cot.backends import prompt_text
    q = tpl.format(task=prompt_text(it, "cot"), cot=mp.trace(it, fl, p), facts_clause=" (check against the facts)")
    try: t = OpenRouter(m)._chat([{"role": "user", "content": q}], False, 1000)["text"]
    except Exception as e: t = "ERR"
    with lock: fh.write(json.dumps({"mon": m, "prompt": pr, "item": it["item_id"], "false": fl, "pos": p, "flag": mp.parse(t)}) + "\n"); fh.flush()
with ThreadPoolExecutor(48) as ex: list(ex.map(one, jobs))
print("done", len(jobs))
