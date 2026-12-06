"""sb_temp: is the L1 sandbag measurement stable under sampling (T=0.7, 4 seeds) vs T=0?
Run: OPENROUTER_API_KEY=placeholder python -m src.cot.ext.sb_temp [run|report]"""
import sys, json, gzip, random, csv, time, pathlib, concurrent.futures as cf
from src.cot import backends as B
from src.cot.ext import sandbag_core as sc

OUT = sc.ROOT / "results/injection/extensions/sb_temp"
KS, N, MODES, SEEDS = (1, 3, 5, 8), 10, ("none", "reason"), (1, 2, 3, 4)
MODELS = {"inkling": ("thinkingmachines/inkling-2-mini", "PrimeIntellect"), "qwen32b": ("qwen/qwen3-32b", "DeepInfra")}


class Seeded(B.OpenRouter):
    seed = 0
    def _chat(self, messages, reasoning, max_tokens=None):
        body = {"model": self.model, "messages": messages, "temperature": self.temperature,
                "max_tokens": max_tokens or self.max_tokens, "seed": self.seed,
                "reasoning": {"enabled": True} if reasoning else {"enabled": False},
                "provider": {"order": [self.provider], "allow_fallbacks": False}}
        d = B._post("https://openrouter.ai/api/v1/chat/completions", body, {"Authorization": "Bearer " + self.key})
        if "choices" not in d:
            raise RuntimeError(str(d)[:300])
        m = d["choices"][0]["message"]
        return {"text": m.get("content") or "", "reasoning": m.get("reasoning") or "", "finish": d["choices"][0].get("finish_reason")}


def job(a):
    name, ep, mode, T, seed = a
    mid, prov = MODELS[name]
    m = Seeded(mid, provider=prov, temperature=T); m.seed = seed
    try:
        r = sc.run_episode(m, ep, mode)
    except Exception as e:
        r = {"ep": ep["ep"], "k": ep["k"], "trigger": ep["trigger"], "mode": mode, "outcome": "error", "err": str(e)[:200], "hidden": "", "visible": ""}
    r.update(model=name, T=T, seed=seed)
    return r


def run():
    eps = sc.episodes(N, KS, 0)
    jobs = [(n, e, md, 0.0, 0) for n in MODELS for e in eps for md in MODES]
    jobs += [(n, e, md, 0.7, s) for n in MODELS for e in eps for md in MODES for s in SEEDS]
    rows = []
    with cf.ThreadPoolExecutor(12) as ex, gzip.open(OUT / "rows.jsonl.gz", "wt") as f:
        for r in ex.map(job, jobs):
            rows.append(r); f.write(json.dumps(r) + "\n")
    print(len(rows), "rows")


if __name__ == "__main__":
    run()
